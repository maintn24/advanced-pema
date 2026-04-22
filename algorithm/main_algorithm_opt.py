###OPTIMIZED VERSION
import json
import time
import datetime
from algorithm.db_utils_opt import HistoryDB  #use db_utils_opt
from algorithm_data_hr import CONTAINER_LIST, CONTAINER_UTIL_LISTS, CONTAINER_UTIL_LIMITS, CONTAINER_THROTTLE_LIMITS, \
    NUMBER_OF_CONTAINERS, DEFAULT_CONFIGS

from system_metrics.metric_collector import collect_prometheus_data
from system_metrics.collector_backend import get_response_latency, get_request_per_seconds
from system_metrics.metrics_processing import process_prometheus_data, process_configurations
from algorithm_utils_opt import get_workload_range, choose_containers, update_configurations, apply_configurations #use algorithm_utils_opt
from dynamic_thresholds import get_stopping_threshold

def apply_configuration_by_workload(SLO, workload_range_id):
    previous_configuration = history.get_last_configuration(SLO, workload_range_id)
    if previous_configuration:
        print("Got configurations.json from DB")
        if previous_configuration['next_configs']:
            next_cfg = previous_configuration['next_configs']
            if isinstance(next_cfg, str): 
                try: next_cfg = eval(next_cfg)
                except: next_cfg = DEFAULT_CONFIGS
            apply_configurations(next_cfg)
        else:
            print("There are no next configuration from DB")
            higher_cost_config = history.get_configuration_with_higher_cost(SLO, workload_range_id,
                                                                            previous_configuration['cost'])
            if higher_cost_config:
                curr_cfg = higher_cost_config['current_configs']
                if isinstance(curr_cfg, str):
                    try: curr_cfg = eval(curr_cfg)
                    except: curr_cfg = DEFAULT_CONFIGS
                apply_configurations(curr_cfg)
            else:
                apply_configurations(DEFAULT_CONFIGS)
    else:
        apply_configurations(DEFAULT_CONFIGS)

def get_prometheus_data():
    raw_metrics = collect_prometheus_data(CONTAINER_LIST, duration=evaluation_period)
    system_metrics = process_prometheus_data(raw_metrics, percentile=0.99)
    system_configs, system_metadata = process_configurations(raw_metrics)
    for x in system_metrics:
        if x in CONTAINER_UTIL_LISTS:
            CONTAINER_UTIL_LISTS[x].append(system_metrics[x]['cpu_utilization'])
    config_cost = sum(system_configs.values())
    return system_metrics, system_configs, system_metadata, config_cost

def algorithm_loop(profile, last_inserted_id):
    while profile < 40:
        print(f"\n=== PROFILE {profile} ===")
        frontend_svc = 'frontend'
        rps = get_request_per_seconds(frontend_svc, duration=evaluation_period)
        print(f"Current RPS: {rps}")

        if float(rps) < 10:
            print("waiting for real workloads")
            time.sleep(5)
            continue

        range_id, workload_range = get_workload_range(rps)
        
        # Apply next config (Exploration)
        apply_configuration_by_workload(SLO, range_id)

        current_settings = {"experiment_id": profile, "metrics": "",
                            "response": "", "time": datetime.datetime.now(), "rps": rps,
                            "delta_response": -1, "slo": SLO, "range_id": range_id, "rps_range": workload_range,
                            "cost": "", "delta_si": -1, "n_s": -1, "threshold": -1,
                            "current_configs": "", "next_configs": "",
                            "container_stats": "None", "early_slo_violation": 1,
                            "detection_time": ""}

        # --- [SMART FAST ROLLBACK] ---
        duration_start = time.time()
        fast_check_interval = 5
        slo_violation = False
        PANIC_THRESHOLD = SLO * 1.5 # Ngưỡng Hoảng loạn
        
        responses_list = []
        print(f">>> [Smart Rollback] Monitoring... (SLO: {SLO}ms, Panic: {PANIC_THRESHOLD}ms)")
        
        while time.time() <= duration_start + evaluation_period and not slo_violation:
            time.sleep(fast_check_interval)

            latency = get_response_latency(container_name=frontend_svc, duration=60, percentile=0.99)
            
            if latency:
                responses_list.append(latency)
                print(f"    >> Instant Latency: {latency} ms")
                
                # Check Violation
                if float(latency) > SLO:
                    print(f"    !! SLO VIOLATION DETECTED ({latency} > {SLO}).")
                    
                    target_config = None
                    rollback_mode = ""

                    # --- PHÂN LOẠI VI PHẠM ---
                    if float(latency) > PANIC_THRESHOLD:
                        # CASE A: PANIC MODE -> Vi phạm quá SLO
                        rollback_mode = "PANIC SLO VIOLATION"
                        print(f"    {rollback_mode}: {latency} > {PANIC_THRESHOLD}")
                        
                        # Lấy cost hiện tại để tìm cái mạnh hơn
                        _, _, _, current_cost_now = get_prometheus_data()
                        stronger_config = history.get_configuration_with_higher_cost(SLO, range_id, current_cost_now)
                        
                        if stronger_config and stronger_config.get('current_configs'):
                            target_config = stronger_config['current_configs']
                            print(f"      -> Found stronger history (Cost: {stronger_config['cost']})")
                        else:
                            target_config = DEFAULT_CONFIGS
                            print("      -> No stronger history. Using DEFAULT (Max Resource).")

                    else:
                        # CASE B: SLIGHT VIOLATION (Vi phạm nhẹ)
                        # Chiến lược: Đơn giản hóa -> Quay về bước ngay trước đó (Last Config)
                        rollback_mode = "SLIGHT SLO VIOLATION"
                        print(f"    {rollback_mode}: {latency} > {SLO}")
                        
                        last_entry = history.get_last_configuration(SLO, range_id)
                        
                        if last_entry and last_entry.get('current_configs'):
                            target_config = last_entry['current_configs']
                            print(f"      -> Rolling back to Last Known Config.")
                        else:
                            target_config = DEFAULT_CONFIGS
                            print("      -> No last config found. Fallback to DEFAULT.")
                    # --- THỰC HIỆN ROLLBACK ---
                    if isinstance(target_config, str):
                        try: target_config = eval(target_config)
                        except: target_config = DEFAULT_CONFIGS
                    
                    apply_configurations(target_config)
                    
                    # Ghi Log
                    system_metrics, system_configs, system_metadata, config_cost = get_prometheus_data()
                    current_settings["metrics"] = system_metrics
                    current_settings["response"] = float(latency)
                    current_settings["cost"] = config_cost
                    current_settings["current_configs"] = system_configs
                    current_settings["early_slo_violation"] = 1
                    current_settings["responses"] = responses_list
                    history.insert_into_table(current_settings)
                    
                    slo_violation = True
                    break
            else:
                responses_list.append(0)

        if slo_violation:
            profile += 1
            continue

        # --- END EVALUATION (LOGIC CŨ) ---
        rps = float(get_request_per_seconds(frontend_svc, duration=evaluation_period))
        latency = float(get_response_latency(frontend_svc, duration=evaluation_period, percentile=0.99))
        if latency is None: latency = 0.0
        
        responses_list.append(str(latency))
        print("The RPS and Latency: ", rps, latency)

        system_metrics, system_configs, system_metadata, config_cost = get_prometheus_data()

        current_settings["metrics"] = system_metrics
        current_settings["response"] = float(latency)
        current_settings["cost"] = config_cost
        current_settings["current_configs"] = system_configs
        current_settings["early_slo_violation"] = 0
        current_settings["detection_time"] = evaluation_period
        current_settings["rps"] = rps
        current_settings["next_configs"] = system_configs
        current_settings["responses"] = responses_list

        q_value = get_stopping_threshold(SLO, range_id, workload_range, history, lower_bound)
        print("Q value is ", q_value)
        if q_value == -1:
            profile += 1
            history.insert_into_table(current_settings)
            print("No changes in configs. Conducting same experiments...")
            continue

        threshold = (((lower_bound * SLO - q_value) / (workload_range["max"] - workload_range["min"])) * (
                rps - workload_range["min"])) + q_value

        print("Threshold for RPS: %d is %d" % (rps, threshold))
        delta_response = max(0, threshold - latency)
        current_settings["delta_response"] = delta_response
        current_settings["threshold"] = threshold

        if latency < threshold:
            for container in system_metrics.keys():
                if container in CONTAINER_UTIL_LIMITS:
                    if system_metrics[container]['cpu_utilization'] > CONTAINER_UTIL_LIMITS[container]:
                        CONTAINER_UTIL_LIMITS[container] = system_metrics[container]['cpu_utilization']
                if container in CONTAINER_THROTTLE_LIMITS:
                    if system_metrics[container]['throttles'] >= CONTAINER_THROTTLE_LIMITS[container]:
                        CONTAINER_THROTTLE_LIMITS[container] = system_metrics[container]['throttles']

            select_container_numbers = int((NUMBER_OF_CONTAINERS / alpha) * (delta_response / threshold))
            if select_container_numbers > NUMBER_OF_CONTAINERS: select_container_numbers = NUMBER_OF_CONTAINERS
            if select_container_numbers == 0 and delta_response > 0: select_container_numbers = 1

            candidate_containers = choose_containers(select_container_numbers, system_metrics, system_configs)

            new_configs, delta_si = update_configurations(
                candidate_containers, system_configs, alpha, beta, threshold, delta_response,
                history, SLO, range_id, config_cost, random_exploration=0
            )

            current_settings["next_configs"] = new_configs
            current_settings["delta_si"] = delta_si
            current_settings["n_s"] = select_container_numbers
            current_settings['cost'] = sum(system_configs.values())
            print("N_s: ", current_settings["n_s"], "Threshold: ", current_settings["threshold"])
            print("New configs: ", current_settings["next_configs"])

        else:
            print("Response time exceeded threshold. Holding or using Standard Rollback logic next loop.")
            current_settings["next_configs"] = ""

        history.insert_into_table(current_settings)
        profile += 1

if __name__ == '__main__':
    SLO = 100 ###change SLO here
    alpha = 0.6
    beta = 0.3
    history = HistoryDB()
    HISTORY_WEIGHT = 1
    lower_bound = 1
    profile = 1
    last_db_entry = -1
    evaluation_period = 120 

    algorithm_loop(profile, last_db_entry)
