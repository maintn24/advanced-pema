# Checklist triển khai PEMA cho hotel reservation

### Tạo môi trường ảo python và cài đặt các thư viện

### Hướng dẫn Cài đặt (Các Lệnh)

Đây là các bước bạn nên thực hiện trong terminal, tại thư mục gốc của repository `advanced-pema`:

### Bước 1: Tạo Môi trường Ảo

Chạy lệnh này (chỉ một lần) để tạo một thư mục tên là `.venv` chứa môi trường ảo:

`python3 -m venv .venv`

### Bước 2: Kích hoạt Môi trường Ảo (chạy mỗi lần tạo terminal mới)

Bạn phải chạy lệnh này **mỗi khi** bạn mở một terminal mới để làm việc với dự án:

`cd ~/advanced-pema`

`source .venv/bin/activate`

*(Sau khi chạy, bạn sẽ thấy `(.venv)` xuất hiện ở đầu dòng lệnh của mình).*

### Bước 3: Cài đặt các Thư viện

Bây giờ, khi môi trường đã được kích hoạt, hãy cài đặt các thư viện cần thiết:

`pip install requests numpy scikit-learn paramiko pandas matplotlib`

Sau khi hoàn tất, môi trường của bạn đã sẵn sàng.

### Bước 4: Set PYTHONPATH (chạy mỗi lần tạo terminal mới)

`export PYTHONPATH=$HOME/advanced-pema:$HOME/advanced-pema/algorithm:$HOME/advanced-pema/workload_module`

### QUICKSTART (cho những ai đã chạy được pema và cần chạy lại)

Khi bạn thực hiện **Giai đoạn 3: Chạy Thử nghiệm**, hãy đảm bảo bạn đã kích hoạt môi trường ảo trong **cả hai** terminal trước khi chạy script:

!!!`Nếu đang chạy pema giữa chừng mà file main_algorithm dừng thì chạy lại file không cần rm file db`

**Terminal 1 (Chạy Tải):**

Bash

```bash
cd advanced-pema
source .venv/bin/activate
export PYTHONPATH=$HOME/advanced-pema:$HOME/advanced-pema/algorithm:$HOME/advanced-pema/workload_module
cd workload_module
#xóa csv nếu cần
rm log_data/hr1.csv 
python3 hotel_reservation/load_generator.py 20 1200 log_data/hr1.csv
python3 hotel_reservation/load_generator.py 40 2400 log_data/hr_opt.csv

```

**Terminal 2 (Chạy PEMA):**

Bash

```bash
cd advanced-pema
source .venv/bin/activate
export PYTHONPATH=$HOME/advanced-pema:$HOME/advanced-pema/algorithm:$HOME/advanced-pema/workload_module
cd algorithm
#xóa db nếu cần
rm databases/*.db
python3 main_algorithm.py
```

## Quick Prometheus queries

get_cpu_utilization:

[http://192.168.56.10:30004/api/v1/query?query=container_cpu_usage_seconds_total](http://192.168.56.10:30004/api/v1/query?query=container_cpu_usage_seconds_total) => ok

container_replica_and_core

[http://192.168.56.10:30004/api/v1/query?query=container_spec_cpu_quota](http://192.168.56.10:30004/api/v1/query?query=container_spec_cpu_quota) => oke

#[http://192.168.56.10:30004/api/v1/query?query=container_spec_cpu_period](http://192.168.56.10:30004/api/v1/query?query=container_spec_cpu_period) => oke

get_request_per_seconds

[http://192.168.56.10:30004/api/v1/query?query=request_total](http://192.168.56.10:30004/api/v1/query?query=request_total) => none (ok with linkerd)

get_response_latency

[http://192.168.56.10:30004/api/v1/query?query=response_latency_ms_bucket](http://192.168.56.10:30004/api/v1/query?query=response_latency_ms_bucket) => none (ok with linkerd)

[http://192.168.56.10:30004/api/v1/query?query=histogram_quantile(0.95,sum(rate(response_latency_ms_bucket{kubernetes_name=%22frontend%22,direction=%22inbound%22}[1m]))by(le,deployment))](http://192.168.56.10:30004/api/v1/query?query=histogram_quantile(0.95,sum(rate(response_latency_ms_bucket%7Bkubernetes_name=%22frontend%22,direction=%22inbound%22%7D[1m]))by(le,deployment)))

retreive_container_metadata

[http://192.168.56.10:30004/api/v1/query?query=container_spec_cpu_period](http://192.168.56.10:30004/api/v1/query?query=container_spec_cpu_period) => ok

# Giai đoạn 0: Dọn dẹp (BẮT BUỘC)

**Mục tiêu:** Reset "bộ nhớ" của PEMA để nó học lại từ đầu trên hệ thống của bạn.

1. **Xóa Database cũ:**Bash
    
    `rm algorithm/databases/experiment_history.db
    rm algorithm/databases/q_value_table.db`
    
    *(Các tệp này sẽ được tự động tạo lại khi trống ở Giai đoạn 3).*
    
2. Xóa log data của microservice để làm mới lại load (nếu có)
- Tùy vị trí lưu file này nằm ở đâu khi load generator
    
    VD
    
    ```bash
    ls workload_module/log_data
    #remove
    rm workload_module/log_data/hr1.csv
    rm workload_module/log_data/hr2.csv
    ```
    

# Giai đoạn 1: Setup Hạ tầng (Single-Node K8s)

**Mục tiêu:** Chuẩn bị môi trường Kubernetes, Workload, và Hệ thống Giám sát.

## **1. Chạy K8s (không chuẩn lắm**

*********[Xóa K3s và dịch vụ](https://chatgpt.com/g/g-p-691966c4b6b081918388c04c9d0e706f/c/691966fb-5bfc-8320-b1f3-40046d81af55)**

### **1. Remove any old Kubernetes repo**

```bash
sudo rm -f /etc/apt/sources.list.d/kubernetes.list

sudo rm -f /etc/apt/keyrings/kubernetes-archive-keyring.gpg
```

### **2. Add the new official Kubernetes APT repo**

```bash
sudo mkdir -p /etc/apt/keyrings
curl -fsSL https://pkgs.k8s.io/core:/stable:/v1.30/deb/Release.key | sudo gpg --dearmor -o /etc/apt/keyrings/kubernetes-apt-keyring.gpg

echo "deb [signed-by=/etc/apt/keyrings/kubernetes-apt-keyring.gpg] https://pkgs.k8s.io/core:/stable:/v1.30/deb/ /" | sudo tee /etc/apt/sources.list.d/kubernetes.list
```

### **3. Update your package index**

`sudo apt update`

You should now see:

`Get:1 https://pkgs.k8s.io/core:/stable:/v1.30/deb  InRelease`

### **4. Install Kubernetes components**

```bash
sudo apt install -y kubelet kubeadm kubectl
sudo apt-mark hold kubelet kubeadm kubectl
```

---

### **5. Verify installation**

```bash
kubeadm version
kubectl version --client
kubelet --version
```

### **7. Tạo k8s cluster**

```bash
sudo kubeadm init \
--pod-network-cidr=10.96.0.0/16 \
--service-cidr=10.97.0.0/16 \
--apiserver-advertise-address={ip_address} #thay ip adress vào

mkdir -p $HOME/.kube
sudo cp -i /etc/kubernetes/admin.conf $HOME/.kube/config
sudo chown $(id -u):$(id -g) $HOME/.kube/config

#tạo single node: prompt để tạo single node cho k8s. Ví dụ:
kubectl taint nodes --all node-role.kubernetes.io/control-plane-  #(master)
```

### **6. Cài calico CNI**

```bash
curl https://docs.projectcalico.org/manifests/calico.yaml -O
kubectl apply -f calico.yaml
```

## **2. Triển khai Monitoring**

- Triển khai Prometheus và Grafana từ `metric_deployments/prometheus_deployment/`.
- **Ghi lại Địa chỉ Prometheus:** (ví dụ: `http://127.0.0.1:30004`).

```bash
Grafana: http://192.168.56.10:31000
Prometheus: http://192.168.56.10:30004
Kube-state-metrics: http://192.168.56.10:30006
Node-exporter: http://192.168.56.10:31672
```

[UPDATE: Cài linkerd (real rps and latency data)](https://www.notion.so/UPDATE-C-i-linkerd-real-rps-and-latency-data-2ba31382947980cda86dccfcdab3a17f?pvs=21) 

## **3. Triển khai Workload**

- Triển khai Hotel Reservation từ `workload_module/hotel_reservation/kubernetes/`.

```bash
kubectl create namespace hr

#trien khai yaml hotel reservation
kubectl apply -Rf ~/advanced-pema/workload_module/hotel_reservation/kubernetes/ -n hr

##DEBUG
#xóa hết các pod
kubectl delete -Rf ~/advanced-pema/workload_module/hotel_reservation/kubernetes/ -n hr

```

- **Ghi lại Địa chỉ Frontend:** Lấy `NodePort` của service `frontend-development` (hoặc tên tương đương). (ví dụ: `http://127.0.0.1:30500`).
- *Không phải port forward frontend ra vì nó đã được port forward rồi nhưng là ở cổng khác (30500)*

### FIX CODE!!!

- Lỗi consul
    - `consul => hashicorp/consul:latest`
- Giảm resources
    
    ```bash
    #sửa code resource
    mongodb-user-development:
      resources:
        requests:
          cpu: 1000m
        limits:
          cpu: 1000m
          memory: '3000Mi'
    ```
    
    **Bảng resource đã giảm:**
    
    | **Service** | **Requests CPU** | **Requests Mem** | **Limits CPU** | **Limits Mem** |
    | --- | --- | --- | --- | --- |
    | mongodb-user-development | 100m |  | 500m | 512Mi |
    | user-development | 200m |  | 500m | 512Mi |
    | search-development | 100m |  | 500m | 512Mi |
    | memcached-reservation-deployment | 50m |  | 100m |  |
    | mongodb-reservation-deployment |  |  | 500m | 512Mi |
    | reservation-development | 100m |  | 500m | 512Mi |
    | mongodb-recommendation-deployment | 100m |  | 500m | 512Mi |
    | recommendation-deployment | 100m |  | 500m | 512Mi |
    | rate-deployement | 200m |  | 500m | 512Mi |
    | memcached-rate-deployment | 50m |  | 100m |  |
    | mongodb-rate-deployment |  |  | 100m | 256Mi |
    | memcached-profile-deployment | 50m |  | 100m |  |
    | mongodb-profile-deployment |  |  | 500m | 512Mi |
    | jaeger-deployment | 50m |  | 100m |  |
    | geo-development |  |  | 300m | 256Mi |
    | mongodb-geo-development |  |  | 500m | 512Mi |
    | frontend-development |  |  | 500m | 512Mi |
    | consul-deployment | 50m |  | 200m |  |

# Giai đoạn 2: Sửa lỗi Mã nguồn thuật toán

**Mục tiêu:** Sửa tất cả các giá trị hard-code và lỗi logic trước khi chạy bất cứ thứ gì.

1. **Sửa lỗi 1 (Prometheus IP):**
    - **Tệp:** `system_metrics/collector_backend.py`
    - **Sửa:** Thay đổi `BASE_URL = "http://192.168.2.62:30004"` thành **Địa chỉ Prometheus** của bạn (đã lấy ở Giai đoạn 1).
2. **Sửa lỗi 2 (Frontend IP):**
    - **Tệp:** `workload_module/hotel_reservation/api_calls.py`
    - **Sửa:** Thay đổi `self.host = "http://192.168.2.62:30500"` thành **Địa chỉ Frontend** của bạn (đã lấy ở Giai đoạn 1).
3. **Sửa lỗi 3 (Tên & 51-Core):** 
    - **Tệp:** `algorithm/algorithm_data_hr.py`
    - Cập nhật ở đoạn UPDATE
4. **Sửa lỗi 4 (Logic Thuật toán):**
    - **Tệp:** `algorithm/main_algorithm.py`
    - **Sửa (Import):** Đảm bảo bạn đang import `algorithm_data_hr` (Hotel Reservation).
    - **Sửa (Chạy):** Ở cuối tệp (`if __name__ == '__main__':`), **xóa/comment** dòng `apply_configurations(temp3)` và **bỏ comment** dòng `algorithm_loop(...)`.
    - Kiểm tra SLO theo đúng microservice: VD: hotel reservation là 50
    
    ![image.png](image.png)
    
5. **Sửa lỗi 5 (SSH -> Local):**
    - **Tệp:** `action_executor/agent.py`
    - **Sửa:** Thay thế hàm `apply_cpu_resource` để dùng `subprocess` cục bộ (code ở dưới)
    - agent.py
        
        ```python
        # from action_executor.action_manager import SshClient  <-- Xóa hoặc comment dòng này
        import subprocess
        import os
        
        def apply_cpu_resource(pod_id, node, cpu):
            """
            Applies CPU resource limits directly on the local node using subprocess.
            This replaces the SSH mechanism for Single-Node deployments.
            """
            
            # 1. CẬP NHẬT ĐƯỜNG DẪN CHÍNH XÁC TỚI FILE cpu_action.py
            # Dựa trên terminal của bạn (vagrant@pema-vm:~/advanced-pema), đường dẫn là:
            script_path = "/home/vagrant/advanced-pema/action_executor/cpu_action.py"
            
            # Kiểm tra file có tồn tại không để tránh lỗi khó hiểu
            if not os.path.exists(script_path):
                print(f"CRITICAL ERROR: Script not found at {script_path}")
                print("Please check the path in agent.py")
                return
        
            # 2. Chuẩn bị lệnh sudo
            # Lệnh tương đương: sudo python3 /path/to/cpu_action.py [pod_id] [cpu_value]
            cpu_value = str(round(cpu, 2))
            command = ["sudo", "python3", script_path, pod_id, cpu_value]
        
            # 3. Thực thi lệnh
            try:
                # print(f"Executing local scaling: {' '.join(command)}") # Uncomment để debug
                subprocess.run(command, check=True, capture_output=True, text=True)
                
            except subprocess.CalledProcessError as e:
                print(f"Error executing cpu_action.py: {e}")
                print(f"STDERR: {e.stderr}")
            except Exception as e:
                print(f"Unexpected error in apply_cpu_resource: {e}")
        
        # Code test cũ - có thể comment hoặc xóa
        # id = "/kubepods.slice/..."
        # node = "localhost"
        # cpu = 200000
        # apply_cpu_resource(id, node, cpu)
        
        ```
        
6. **Sửa lỗi 6 (Quyền `sudo`):**
    - **Đây là bước OS.**
    - **Sửa:** Chạy `sudo visudo` và thêm một dòng cho phép người dùng chạy PEMA thực thi `cpu_action.py` mà không cần mật khẩu.Bash
    - Thay 'your_user' và '/path/to/...'
    your_user ALL=(ALL) NOPASSWD: /home/user/advanced-pema/action_executor/cpu_action.py
        - vd: `vagrant ALL=(ALL) NOPASSWD: /usr/bin/python3 /home/vagrant/advanced-pema/action_executor/cpu_action.py`

# Giai đoạn 3: Chạy Thử nghiệm

**Mục tiêu:** Kích hoạt tải **trước**, sau đó kích hoạt PEMA. ⇒ Chạy song song 2 terminal

- Nhớ export môi trường khi tạo mới terminal:

`export PYTHONPATH=$HOME/advanced-pema:$HOME/advanced-pema/algorithm:$HOME/advanced-pema/workload_module`

[Tạo môi trường ảo python và cài đặt các thư viện ](https://www.notion.so/T-o-m-i-tr-ng-o-python-v-c-i-t-c-c-th-vi-n-2a931382947980e3ac88d391312c03a9?pvs=21) 

## **1. Khởi động Tải (Load Generation) (Terminal 1):**Bash

- Mở Terminal 1.
- `cd` đến thư mục `workload_module/hotel_reservation/`.
- Chạy `load_generator.py` với các tham số bạn muốn.
- Ví dụ: Tải ~50 RPS (lambda=20ms) trong 10 phút (600s), ghi log vào 'workload_module/log_data/hr1.csv'
`python load_generator.py 20 1200 log_data/hr1.csv`   ⇒ tăng số giây lên nếu muốn chạy lâu hơn
- **Quan trọng:** Để script này chạy trong ~15-30 giây để Prometheus bắt đầu ghi nhận metric (RPS, Latency) một cách ổn định.
- Nhớ tạo folder `log_data`

### #FIX UPDATE

- Output after wait 600s:
    
    ![image.png](image%201.png)
    
- Giữ file này luôn chạy trong khi chạy file main_algorithm.py ⇒ tăng thời gian lên 600 → 1xxx
- `python load_generator.py 20 1200 hr1.csv`
- nhớ xóa file csv mỗi lần chạy lại code hoặc tại file csv mới

## **2. Khởi động PEMA (Terminal 2):**Bash

- Mở Terminal 2 (trong khi Terminal 1 vẫn đang chạy).
- `cd advanced-pema/algorithm`   đến thư mục algorithm.
- Chạy `main_algorithm.py`:

`python main_algorithm.py`

- **Quan sát:** PEMA sẽ khởi động, truy vấn Prometheus (đang có dữ liệu), thấy `RPS > 400` (giả sử tải của bạn đủ lớn), và bắt đầu Giai đoạn Học.

### ERROR UPDATE:

- AttributeError: 'NoneType' object has no attribute 'cursor'
    
    ![image.png](image%202.png)
    
    - `cd advanced-pema/algorithm`   đến thư mục algorithm.
    - Chạy `main_algorithm.py`:`python main_algorithm.py`
- IndexError: list index out of range
    
    ![image.png](image%203.png)
    
    ⇒ Không nối được phần request vào prom, cpu thì vẫn được
    
    - collector_[backend.py](http://backend.py/) metrics
        - get_cpu_utilization:
            
            [http://192.168.56.10:30004/api/v1/query?query=container_cpu_usage_seconds_total](http://192.168.56.10:30004/api/v1/query?query=container_cpu_usage_seconds_total) => ok
            
        - container_replica_and_core
            
            [http://192.168.56.10:30004/api/v1/query?query=container_spec_cpu_quota](http://192.168.56.10:30004/api/v1/query?query=container_spec_cpu_quota) => oke
            
            #[http://192.168.56.10:30004/api/v1/query?query=container_spec_cpu_period](http://192.168.56.10:30004/api/v1/query?query=container_spec_cpu_period) => oke
            
        - get_request_per_seconds
        
        [http://192.168.56.10:30004/api/v1/query?query=request_total](http://192.168.56.10:30004/api/v1/query?query=request_total) => none
        
        get_response_latency
        
        [http://192.168.56.10:30004/api/v1/query?query=response_latency_ms_bucket](http://192.168.56.10:30004/api/v1/query?query=response_latency_ms_bucket) => none
        
        retreive_container_metadata
        
        [http://192.168.56.10:30004/api/v1/query?query=container_spec_cpu_period](http://192.168.56.10:30004/api/v1/query?query=container_spec_cpu_period) => ok
        
    - ⇒ FAKE data rps trong collector_backend.py (ĐỪNG XÓA CODE HÃY COMMENT)
        
        ```c
        def get_request_per_seconds(container_name, duration=60):
            """
            Giả lập RPS cao (>400) để PEMA kích hoạt thuật toán.
            """
            # Random từ 450 đến 550 request/s
            fake_rps = random.uniform(450, 550)
            # print(f"  [MOCK] RPS cho {container_name}: {fake_rps:.2f}")
            return fake_rps
        
        def get_response_latency(container_name, duration=60, percentile=0.95):
            """
            Giả lập Latency thấp (< SLO 50ms) để PEMA thấy hệ thống đang ngon 
            và thử giảm CPU (Exploration).
            """
            # Random từ 30ms đến 45ms
            fake_latency = random.uniform(30, 45)
            # print(f"  [MOCK] Latency cho {container_name}: {fake_latency:.2f} ms")
            return fake_latency
        ```
        

- ZeroDivisionError: float division by zero
    
    ![image.png](image%204.png)
    
    Giữ nguyên file gốc `algorithm_data_hr.py` không thay đổi tên container nữa
    
- Error executing cpu_action.py
    
    ![image.png](image%205.png)
    
    - Sai đường dẫn cgroup ⇒ sửa lại file cpu_action.py
        
        ```c
        import os
        import sys
        
        def cpu(pod_id, value, period=100000):
            # Xử lý giá trị CPU (tránh số âm hoặc 0)
            try:
                val_int = int(float(value))
                if val_int <= 0: val_int = 10000 # Fallback an toàn
            except:
                val_int = 20000 # Default 0.2 core
        
            # 1. Xử lý pod_id (Nếu Prometheus trả về ID bắt đầu bằng / thì bỏ đi để join path)
            clean_id = pod_id.lstrip('/')
        
            # 2. DANH SÁCH CÁC ĐƯỜNG DẪN CÓ THỂ XẢY RA (Ưu tiên Cgroup v2)
            # Bạn có thể thêm đường dẫn mới tìm được ở Bước 1 vào list này
            possible_paths = [
                # Pattern Cgroup v2 (Ubuntu 22.04+, K8s mới) -> File là cpu.max
                f"/sys/fs/cgroup/{clean_id}/cpu.max",
                
                # Pattern Cgroup v1 (Truyền thống) -> File là cpu.cfs_quota_us
                f"/sys/fs/cgroup/cpu/{clean_id}/cpu.cfs_quota_us",
                
                # Pattern Systemd (Nếu dùng systemd driver)
                f"/sys/fs/cgroup/system.slice/{clean_id}/cpu.max",
                
                # Pattern đặc biệt (đôi khi ID bị dư 'kubepods.slice' ở đầu)
                f"/sys/fs/cgroup/kubepods.slice/{clean_id}/cpu.max"
            ]
        
            target_file = None
            
            # 3. Vòng lặp tìm kiếm file tồn tại
            for path in possible_paths:
                if os.path.exists(path):
                    target_file = path
                    break
                    
            if not target_file:
                print(f"[ERROR] Không tìm thấy file cgroup nào!")
                print(f"Đã thử tìm tại: {possible_paths}")
                return # Thoát êm, không gây crash chương trình chính
        
            # 4. Ghi giá trị vào file tìm thấy
            try:
                print(f"Writing to: {target_file}")
                with open(target_file, 'w') as f:
                    # Cgroup v2 dùng format: "MAX PERIOD" (ví dụ: "20000 100000")
                    if target_file.endswith("cpu.max"):
                        f.write(f"{val_int} {period}")
                    # Cgroup v1 chỉ ghi số Quota
                    else:
                        f.write(str(val_int))
                print(f"  -> Success: Limit set to {val_int}")
                
            except Exception as e:
                print(f"[ERROR] Write failed: {e}")
        
        if __name__ == "__main__":
            if len(sys.argv) < 3:
                print("Usage: python3 cpu_action.py <pod_id> <cpu_value>")
                sys.exit(1)
            
            cpu(sys.argv[1], sys.argv[2])
        ```
        

### OUTPUT WITH FAKE RPS AND LATENCY, REAL CPU LOG

- OUTPUT  bước vào Giai đoạn Học (Learning Phase)
    
    ```c
    (.venv) vagrant@pema-vm:~/advanced-pema/algorithm$ python3 main_algorithm.py
      [MOCK] RPS cho frontend: 469.93
    Got configurations.json from DB
    hotel-reserv-frontend pema-vm 0.5
    hotel-reserv-frontend pema-vm 0.5p
    hotel-reserv-geo pema-vm 0.3
    hotel-reserv-geo-mongo pema-vm 0.1
    hotel-reserv-profile pema-vm 2.0
    hotel-reserv-profile-mmc pema-vm 0.1
    hotel-reserv-profile-mongo pema-vm 0.5
    hotel-reserv-rate pema-vm 0.5
    hotel-reserv-rate-mmc pema-vm 0.1
    hotel-reserv-rate-mongo pema-vm 0.5
    hotel-reserv-recommendation pema-vm 0.5
    hotel-reserv-recommendation-mongo pema-vm 0.5
    hotel-reserv-reservation pema-vm 0.5
    hotel-reserv-reservation pema-vm 0.5
    hotel-reserv-reservation-mmc pema-vm 0.1
    hotel-reserv-reservation-mongo pema-vm 0.5
    hotel-reserv-search pema-vm 0.5
    hotel-reserv-user pema-vm 0.5
    hotel-reserv-user-mongo pema-vm 0.5
      [MOCK] Latency cho frontend: 41.21 ms
    The current latency (ms) and early detection window(s):  41.212669829707565 10
      [MOCK] Latency cho frontend: 37.65 ms
    The current latency (ms) and early detection window(s):  37.64653423844055 20
      [MOCK] Latency cho frontend: 41.73 ms
    The current latency (ms) and early detection window(s):  41.72508769323913 30
      [MOCK] Latency cho frontend: 44.96 ms
    The current latency (ms) and early detection window(s):  44.963297308629826 40
      [MOCK] Latency cho frontend: 33.74 ms
    The current latency (ms) and early detection window(s):  33.73505060080395 50
      [MOCK] Latency cho frontend: 30.47 ms
    The current latency (ms) and early detection window(s):  30.47378224359623 60
      [MOCK] Latency cho frontend: 32.97 ms
    The current latency (ms) and early detection window(s):  32.96934938813627 70
      [MOCK] Latency cho frontend: 33.61 ms
    The current latency (ms) and early detection window(s):  33.606128182136764 80
      [MOCK] Latency cho frontend: 40.89 ms
    The current latency (ms) and early detection window(s):  40.88521958596062 90
      [MOCK] Latency cho frontend: 35.04 ms
    The current latency (ms) and early detection window(s):  35.03875156917508 100
      [MOCK] Latency cho frontend: 42.72 ms
    The current latency (ms) and early detection window(s):  42.71559006239791 110
      [MOCK] Latency cho frontend: 32.36 ms
    The current latency (ms) and early detection window(s):  32.36487824551349 120
      [MOCK] RPS cho frontend: 519.07
      [MOCK] Latency cho frontend: 32.22 ms
    The RPS and Latency:  519.0704852323829 32.21709525406906
    Q Table for this configs:  0
    Length of responses from db:  4
    Q value is  -1
    {'experiment_id': 1, 'metrics': {'hotel-reserv-frontend': {'cpu_utilization': 16.173122580473056, 'throttles': 0.0007372395766607268, 'processes': 1, 'load_average': 0.0, 'threads': 12.0, 'memory_utilization': 12620049.066666666, 'io_time': 0, 'read_seconds': 0, 'write_seconds': 0}, 'hotel-reserv-geo': {'cpu_utilization': 20.79151121698676, 'throttles': 0.0, 'processes': 1, 'load_average': 0.0, 'threads': 11.0, 'memory_utilization': 8306688.0, 'io_time': 0, 'read_seconds': 0, 'write_seconds': 0}, 'hotel-reserv-geo-mongo': {'cpu_utilization': 6.252042337020989, 'throttles': 0.0002823700899607225, 'processes': 1, 'load_average': 0.0, 'threads': 34.0, 'memory_utilization': 166955008.0, 'io_time': 0, 'read_seconds': 0, 'write_seconds': 0}, 'hotel-reserv-profile': {'cpu_utilization': 6.648616408550241, 'throttles': 0.0, 'processes': 1, 'load_average': 0.0, 'threads': 12.0, 'memory_utilization': 17886646.85714286, 'io_time': 0, 'read_seconds': 0, 'write_seconds': 0}, 'hotel-reserv-profile-mmc': {'cpu_utilization': 18.54506495762793, 'throttles': 0.0, 'processes': 1, 'load_average': 0.0, 'threads': 10.0, 'memory_utilization': 12141056.0, 'io_time': 0, 'read_seconds': 0, 'write_seconds': 0}, 'hotel-reserv-profile-mongo': {'cpu_utilization': 1.2510875031430826, 'throttles': 0.0, 'processes': 1, 'load_average': 0.0, 'threads': 38.0, 'memory_utilization': 167237632.0, 'io_time': 0, 'read_seconds': 0, 'write_seconds': 0}, 'hotel-reserv-rate': {'cpu_utilization': 14.303514473737339, 'throttles': 0.0, 'processes': 1, 'load_average': 0.0, 'threads': 11.0, 'memory_utilization': 17244160.0, 'io_time': 0, 'read_seconds': 0, 'write_seconds': 0}, 'hotel-reserv-rate-mmc': {'cpu_utilization': 15.599777558319033, 'throttles': 8.145008964783266e-05, 'processes': 1, 'load_average': 0.0, 'threads': 10.0, 'memory_utilization': 4394496.0, 'io_time': 0, 'read_seconds': 0, 'write_seconds': 0}, 'hotel-reserv-rate-mongo': {'cpu_utilization': 1.0963051284663032, 'throttles': 0.0, 'processes': 1, 'load_average': 0.0, 'threads': 38.0, 'memory_utilization': 228127232.0, 'io_time': 0, 'read_seconds': 0, 'write_seconds': 0}, 'hotel-reserv-recommendation': {'cpu_utilization': 9.30142820344028, 'throttles': 0.0, 'processes': 1, 'load_average': 0.0, 'threads': 11.0, 'memory_utilization': 8008135.111111111, 'io_time': 0, 'read_seconds': 0, 'write_seconds': 0}, 'hotel-reserv-recommendation-mongo': {'cpu_utilization': 1.1637558009189113, 'throttles': 0.0, 'processes': 1, 'load_average': 0.0, 'threads': 34.0, 'memory_utilization': 167038390.85714287, 'io_time': 0, 'read_seconds': 0, 'write_seconds': 0}, 'hotel-reserv-reservation': {'cpu_utilization': 5.3196129944019965, 'throttles': 0.0, 'processes': 1, 'load_average': 0.0, 'threads': 11.0, 'memory_utilization': 7704029.866666666, 'io_time': 0, 'read_seconds': 0, 'write_seconds': 0}, 'hotel-reserv-reservation-mmc': {'cpu_utilization': 25.498056842270557, 'throttles': 0.013648072544555225, 'processes': 1, 'load_average': 0.0, 'threads': 10.0, 'memory_utilization': 3653120.0, 'io_time': 0, 'read_seconds': 0, 'write_seconds': 0}, 'hotel-reserv-reservation-mongo': {'cpu_utilization': 1.3126882164618487, 'throttles': 0.0, 'processes': 1, 'load_average': 0.0, 'threads': 38.0, 'memory_utilization': 167787520.0, 'io_time': 0, 'read_seconds': 0, 'write_seconds': 0}, 'hotel-reserv-search': {'cpu_utilization': 23.463381306666538, 'throttles': 0.0, 'processes': 1, 'load_average': 0.0, 'threads': 12.0, 'memory_utilization': 7742976.0, 'io_time': 0, 'read_seconds': 0, 'write_seconds': 0}, 'hotel-reserv-user': {'cpu_utilization': 10.15786780540779, 'throttles': 0.0, 'processes': 1, 'load_average': 0.0, 'threads': 12.0, 'memory_utilization': 7830016.0, 'io_time': 0, 'read_seconds': 0, 'write_seconds': 0}, 'hotel-reserv-user-mongo': {'cpu_utilization': 1.175615380601591, 'throttles': 0.0, 'processes': 1, 'load_average': 0.0, 'threads': 34.0, 'memory_utilization': 166981176.8888889, 'io_time': 0, 'read_seconds': 0, 'write_seconds': 0}}, 'response': 32.21709525406906, 'time': datetime.datetime(2025, 11, 20, 19, 39, 9, 513879), 'rps': 519.0704852323829, 'delta_response': -1, 'slo': 50, 'range_id': 4, 'rps_range': {'min': 401, 'max': 500}, 'cost': 9.2, 'delta_si': -1, 'n_s': -1, 'threshold': -1, 'current_configs': {'hotel-reserv-frontend': 1.0, 'hotel-reserv-geo': 0.3, 'hotel-reserv-geo-mongo': 0.1, 'hotel-reserv-profile': 2.0, 'hotel-reserv-profile-mmc': 0.1, 'hotel-reserv-profile-mongo': 0.5, 'hotel-reserv-rate': 0.5, 'hotel-reserv-rate-mmc': 0.1, 'hotel-reserv-rate-mongo': 0.5, 'hotel-reserv-recommendation': 0.5, 'hotel-reserv-recommendation-mongo': 0.5, 'hotel-reserv-reservation': 1.0, 'hotel-reserv-reservation-mmc': 0.1, 'hotel-reserv-reservation-mongo': 0.5, 'hotel-reserv-search': 0.5, 'hotel-reserv-user': 0.5, 'hotel-reserv-user-mongo': 0.5}, 'next_configs': {'hotel-reserv-frontend': 1.0, 'hotel-reserv-geo': 0.3, 'hotel-reserv-geo-mongo': 0.1, 'hotel-reserv-profile': 2.0, 'hotel-reserv-profile-mmc': 0.1, 'hotel-reserv-profile-mongo': 0.5, 'hotel-reserv-rate': 0.5, 'hotel-reserv-rate-mmc': 0.1, 'hotel-reserv-rate-mongo': 0.5, 'hotel-reserv-recommendation': 0.5, 'hotel-reserv-recommendation-mongo': 0.5, 'hotel-reserv-reservation': 1.0, 'hotel-reserv-reservation-mmc': 0.1, 'hotel-reserv-reservation-mongo': 0.5, 'hotel-reserv-search': 0.5, 'hotel-reserv-user': 0.5, 'hotel-reserv-user-mongo': 0.5}, 'container_stats': 'None', 'early_slo_violation': 0, 'detection_time': 120, 'responses': [41.212669829707565, 37.64653423844055, 41.72508769323913, 44.963297308629826, 33.73505060080395, 30.47378224359623, 32.96934938813627, 33.606128182136764, 40.88521958596062, 35.03875156917508, 42.71559006239791, 32.36487824551349, '32.21709525406906']}
    No changes in configs. Conducting same experiments...
    ######################
    
    ```
    
    - Giải thích log từ Gemini :v ⇒ đợi vài chục phút được thuật toán thu thập đủ mẫu thì nó sẽ scale
        
        Dựa trên log output bạn cung cấp, chúng ta có thể thấy toàn bộ chu trình của PEMA đã vận hành trơn tru từ đầu đến cuối. Dưới đây là phân tích chi tiết những gì vừa xảy ra để bạn có thể đưa vào báo cáo hoặc slide thuyết trình:
        
        ### 1. PEMA "nhìn thấy" Tải và Độ trễ (Giai đoạn Cảm biến)
        
        - **RPS (Giả lập):** PEMA nhận được `RPS: 519.07` (dòng `[MOCK] RPS cho frontend`).
            - Số liệu này > 400, đủ để kích hoạt thuật toán (Range ID: 4, từ 401-500 RPS).
        - **Latency (Giả lập):** PEMA liên tục theo dõi độ trễ trong vòng 120 giây (Evaluation Period).
            - Các giá trị đo được: `41.21ms`, `37.65ms`, `33.74ms`... `32.22ms`.
            - Tất cả đều **nhỏ hơn SLO (50ms)**, nghĩa là hệ thống đang hoạt động rất tốt.
        
        ### 2. PEMA Thực thi Hành động (Giai đoạn Cơ bắp)
        
        - Log `Got configurations.json from DB` cho thấy PEMA đã tìm thấy cấu hình từ lịch sử (hoặc áp dụng Default Configs thành công).
        - Hàng loạt dòng log như `hotel-reserv-frontend pema-vm 0.5` chứng tỏ **Agent đã gửi lệnh scale CPU thành công** mà không gặp lỗi `FileNotFoundError` hay `SshClient` nào nữa.
        - Các số liệu `metrics` trong dictionary (như `cpu_utilization: 16.17%` cho frontend) là **số liệu THẬT** lấy từ Prometheus/cAdvisor. Điều này chứng tỏ việc kết hợp Mock Data (RPS/Latency) và Real Data (CPU) của chúng ta đã hoạt động mỹ mãn.
        
        ### 3. PEMA Học hỏi (Giai đoạn Bộ não)
        
        - **`Q value is -1`**: Đây là điểm thú vị nhất.
            - Hệ thống báo `Length of responses from db: 4`. Nghĩa là PEMA mới chỉ chạy được 4 vòng lặp (profile).
            - Thuật toán `dynamic_thresholds.py` yêu cầu **tối thiểu 10 mẫu dữ liệu** để bắt đầu chạy Hồi quy Tuyến tính (Linear Regression).
            - Vì chưa đủ 10 mẫu, nó trả về `Q value = -1` (chưa học xong).
        - **Quyết định:** Do `Q value = -1`, PEMA quyết định **"No changes in configs. Conducting same experiments..."**.
            - Nó tạm thời chưa giảm CPU thêm (chưa Exploration) mà tiếp tục giữ nguyên cấu hình hiện tại để thu thập thêm dữ liệu cho đủ 10 mẫu.
            - Đây là hành vi **đúng thiết kế** (Learning Phase).
        
        ### 👉 Bước Tiếp Theo Bạn Cần Làm
        
        Bạn chỉ cần **để yên cho terminal chạy tiếp** khoảng 10-15 phút nữa.
        
        1. Khi `Length of responses from db` đạt đến con số **10**.
        2. `Q value` sẽ được tính toán ra một con số cụ thể (ví dụ: 35.5).
        3. Lúc đó, PEMA sẽ bắt đầu in ra: `Attempting Resource Reduction...` và bạn sẽ thấy CPU của các pod giảm xuống (ví dụ: từ 0.5 xuống 0.45).
    - Đợi quá lâu: VD: sau vài lần lặp thì Length of responses from db:  8 xong lần lặp sau lại xuống 4 ⇒ vì rps ngẫu nhiên nên lúc thì 4xx lúc thì 5xx mà pema chia 4xx và 5xx thành 2 dải nên rơi vào dải nào thì cộng vào dải đấy ⇒ đợi tiếp
        - Đoạn trong báo: Workload-Aware Resource Allocation
        - AI giải thích:
        
        Hiện tượng **"số lượng mẫu dữ liệu (Length of responses) đang tăng tự nhiên tụt xuống"** (ví dụ từ 8 xuống 4) là hoàn toàn bình thường và **ĐÚNG với logic của PEMA**.
        
        Đây không phải là lỗi, mà là do cơ chế **Phân loại Tải (Workload Classification)** của thuật toán.
        
        ### 1. Nguyên nhân: Sự dao động của RPS (Tải giả lập)
        
        Trong file `collector_backend.py` (phần giả lập Mock), chúng ta đã cài đặt RPS ngẫu nhiên:
        
        Python
        
        `fake_rps = random.uniform(450, 550)`
        
        Nghĩa là RPS sẽ nhảy múa ngẫu nhiên từ 450 đến 550.
        
        Trong khi đó, PEMA chia tải thành các "Dải" (Ranges) cố định (thường là mỗi 100 RPS):
        
        - **Range 4:** Từ 401 - 500 RPS.
        - **Range 5:** Từ 501 - 600 RPS.
        
        ### 2. Chuyện gì đã xảy ra?
        
        Hãy tưởng tượng kịch bản sau:
        
        - **Vòng lặp 1:** RPS giả lập là **480**.
            - PEMA xếp vào **Range 4**.
            - PEMA đếm trong DB: "Có bao nhiêu mẫu lịch sử cho Range 4?". Giả sử có **8 mẫu**.
            - Log: `Length...: 8`.
        - **Vòng lặp 2:** RPS giả lập nhảy lên **520** (do random).
            - PEMA xếp vào **Range 5**.
            - PEMA đếm trong DB: "Có bao nhiêu mẫu lịch sử cho **Range 5**?".
            - Vì Range 5 mới xuất hiện ít lần hơn, nên nó mới chỉ tích lũy được **4 mẫu**.
            - Log: `Length...: 4`.
        - **Vòng lặp 3:** RPS giả lập tụt về **490**.
            - PEMA quay lại **Range 4**.
            - Nó lại thấy 8 mẫu cũ + 1 mẫu mới = **9 mẫu**.
            - Log: `Length...: 9`.
        
        ### 3. Kết luận
        
        PEMA học và lưu trữ kiến thức **riêng biệt cho từng mức tải**. Điều này giúp nó thông minh hơn: Cấu hình tốt cho 400 RPS (Range 4) có thể sẽ không đủ cho 600 RPS (Range 6), nên nó phải tách riêng ra để học.
        
        **Bạn không cần lo lắng.** Chỉ cần để nó chạy đủ lâu, cả Range 4 và Range 5 đều sẽ tích lũy đủ 10 mẫu, và PEMA sẽ bắt đầu tính toán `Q-value` cho cả hai dải này.
        
        ### Mẹo nhỏ (Nếu bạn muốn nó học nhanh hơn)
        
        Nếu bạn muốn RPS ổn định ở một dải để PEMA học xong nhanh (không nhảy qua lại), bạn có thể sửa `collector_backend.py` để dải random hẹp lại, nằm trọn trong Range 4:
        
        Python
        
        `# Sửa trong collector_backend.py
        # fake_rps = random.uniform(450, 550)  <-- Cũ (Nhảy qua lại giữa Range 4 và 5)
        fake_rps = random.uniform(410, 490)    # <-- Mới (Chỉ nằm trong Range 4)`
        
        Lúc này `Length of responses` sẽ tăng đều đặn (1, 2, 3... 10) mà không bị tụt nữa.
        
- OUTPUT Giai đoạn Tối ưu hóa (Exploitation & Exploration)
    
    ![image.png](image%206.png)
    
    **Giai đoạn Tốt nghiệp (Regression & Modeling)**
    
    • **`Length of responses from db: 10`**:
        ◦ PEMA đã thu thập đủ 10 mẫu dữ liệu lịch sử. Điều kiện `if len >= 10` trong `dynamic_thresholds.py` đã được thỏa mãn.
    • **`**********BEGIN REGRESSION***********`**:
        ◦ Thuật toán Hồi quy Tuyến tính (`LinearRegression`) đã chạy.
        ◦ Nó lấy danh sách RPS (dòng `[508.69, 532.86...]`) và Latency tương ứng để tìm mối tương quan.
    • **`Score: 0.019...`**:
        ◦ Điểm số này rất thấp (gần 0). **Đừng lo lắng**, điều này hoàn toàn bình thường vì chúng ta đang dùng **Dữ liệu Giả (Mock Data)** ngẫu nhiên. RPS và Latency không có mối liên hệ thực tế (RPS tăng chưa chắc Latency đã tăng), nên mô hình không tìm ra đường thẳng đẹp. Trong thực tế với Linkerd, điểm số này sẽ cao hơn nhiều.
    • **`Q value is 52.68`**:
        ◦ PEMA đã tính toán ra được `Q-value` (Độ trễ mục tiêu tại mức tải thấp nhất). Đây là con số "ma thuật" giúp PEMA tạo ra ngưỡng động.
    
    **2. Giai đoạn Ra Quyết Định (Decision Making)**
    
    • **`Threshold for RPS: 538 is 48`**:
        ◦ Với RPS hiện tại là **538**, PEMA tính toán ngưỡng an toàn là **48ms**.
        ◦ Độ trễ hiện tại của bạn là **43.69ms**.
        ◦ **Quyết định:** `43.69 < 48` $\rightarrow$ Hệ thống đang chạy rất tốt, còn dư tài nguyên $\rightarrow$ **Kích hoạt chế độ Tiết kiệm (Exploration)**.
    • **`ARTIFICIAL UTILS: ...`**:
        ◦ PEMA tính toán mức độ sử dụng của từng container để tìm ra những "ứng cử viên" có thể giảm bớt CPU mà không gây sập.
        ◦ Ví dụ: `hotel-reserv-search: 1.0` (đang dùng nhiều), `hotel-reserv-user-mongo: 0.12` (đang rảnh).
    • **`N_s: 3`**:
        ◦ PEMA quyết định sẽ giảm CPU của **3 container**.
    
    **3. Giai đoạn Hành động (Action Execution)**
    
    • **`New configs: {'hotel-reserv-rate-mongo': 0.5, ...}`**:
        ◦ Đây là kế hoạch mới. PEMA đã chọn ra 3 service (`rate-mongo`, `profile-mongo`, `recommendation`) để giảm CPU hoặc giữ nguyên ở mức tối ưu hóa.
        ◦ Các service khác (như `search`, `frontend`) có thể được giữ nguyên hoặc tăng nhẹ nếu cần.
    • **`Got configurations.json from DB`**:
        ◦ Ở vòng lặp tiếp theo, PEMA đã lấy cấu hình mới này từ database.
    • **`hotel-reserv-rate-mongo pema-vm 0.5`**:
        ◦ **Agent đã thực thi lệnh!** CPU của các pod thực tế trên máy bạn đã được điều chỉnh theo kế hoạch mới.
    
    ![image.png](image%207.png)
    
- Kết quả cuối:
    
    Bảng Thống Kê Hoạt Động PEMA (Vòng lặp gần nhất)
    
    | **Thông số** | **Giá trị** | **Giải thích** |
    | --- | --- | --- |
    | **Workload (RPS)** | **469.23** | Mức tải hiện tại (Range 400-500). |
    | **Latency Thực tế** | **43.09 ms** | Độ trễ P99 hiện tại của hệ thống. |
    | **Q-Value (Học được)** | **52.90 ms** | Độ trễ mục tiêu cơ sở mà PEMA học được từ lịch sử. |
    | **Threshold (Ngưỡng)** | **53.83 ms** | Ngưỡng an toàn động tính toán cho RPS 469. |
    | **Quyết định** | **GIẢM TÀI NGUYÊN** | Vì Latency (43.09) < Threshold (53.83), hệ thống còn dư sức. |
    | **Số Pod bị giảm** | **5 Pods** | PEMA chọn 5 dịch vụ đang "rảnh" nhất để giảm CPU. |
    
    ### Chi Tiết Các Pod Bị Giảm CPU (Scale Down)
    
    Dưới đây là danh sách các Pod cụ thể đã bị PEMA cắt giảm tài nguyên trong lần chạy này:
    
    | **Tên Pod Service** | **CPU Cũ (Ước tính)** | **CPU Mới (PEMA áp dụng)** | **Ghi chú** |
    | --- | --- | --- | --- |
    | `hotel-reserv-profile` | 2.0 cores | **1.8 cores** | Giảm 10% |
    | `hotel-reserv-reservation` | 1.0 cores | **0.9 cores** (Tổng) | Chia đều **0.45 core** cho mỗi Replica (2 replicas). |
    | `hotel-reserv-rate` | 1.0 cores | **0.5 cores** | Giảm mạnh về mức tối ưu. |
    | `hotel-reserv-user` | 1.0 cores | **0.5 cores** | Giảm mạnh về mức tối ưu. |
    | `hotel-reserv-profile-mongo` | 1.0 cores | **0.5 cores** | Database cũng bị giảm. |
    
    **Hệ thống hoạt động rất thông minh:** PEMA không cắt giảm đồng loạt. Nó chọn những service "nặng" như `profile` để giảm nhẹ (2.0 -> 1.8), trong khi những service "nhẹ" hơn hoặc ít tải hơn thì giảm mạnh về 0.5 để tiết kiệm tối đa.
    

# Giai đoạn 4: Giám sát và Trực quan hóa

**Mục tiêu:** Trực quan hóa kết quả của bạn.

## **1. Theo dõi Thời gian Thực (Grafana): (mở trong Prometheus cũng được)**

- Mở Dashboard Grafana của bạn (đã kết nối với Prometheus).
- **Biểu đồ Quan trọng 1: Đầu vào (Input) ⇒ Hiện không chạy được**
    - RPS: `sum(irate(request_total{...}[5m]))`
    - Latency (P95): `histogram_quantile(0.95, sum(rate(response_latency_ms_bucket{...}[5m])) by (le))`
- **Biểu đồ Quan trọng 2: Quyết định của PEMA (Output)**
    - Đây là biểu đồ quan trọng nhất. Nó cho thấy CPU Limit mà PEMA đang áp đặt.
    - `container_spec_cpu_quota` (Bạn sẽ thấy biểu đồ này *thay đổi* (tăng/giảm) theo thời gian khi PEMA chạy).
    - Biểu đồ Grafana (cần nối với prom) và prometheus
        
        `container_spec_cpu_quota{namespace="hr"}`
        
        - prometheus:
            
            ![image.png](image%208.png)
            
        - grafana:
            
            ![image.png](image%209.png)
            

## **2. Phân tích Sau Thử nghiệm (Python & SQLite):**

- Dừng PEMA.
- Mở tệp `databases/experiment_history.db` bằng một trình duyệt SQLite. Bạn sẽ thấy mọi quyết định, cấu hình, và độ trễ được ghi lại.
    - Code:
        
        ### Kích hoạt môi trường nếu chưa
        
        `source .venv/bin/activate`
        
        ### Chạy lệnh python trực tiếp để query DB
        
        ```c
        python3 -c "
        import sqlite3
        import pandas as pd
        
        ### Kết nối DB
        
        conn = sqlite3.connect('databases/experiment_history.db')
        
        ### Lấy 10 dòng cuối cùng để xem
        
        df = pd.read_sql_query('SELECT id, rps, response, cost, experiment_time FROM history ORDER BY id DESC LIMIT 10', conn)
        
        print('--- 10 DÒNG DỮ LIỆU MỚI NHẤT TRONG DB ---')
        print(df)
        conn.close()
        "
        ```
        
    - `experiment_history.db`: 9.2 → 8.2
        
        ![image.png](image%2010.png)
        
- Chạy các script trong `data_visualization/` để tạo các biểu đồ phân tích cuối cùng từ dữ liệu đã thu thập.
    - **`early_detection_time.py`: file này trash fix cứng không dùng được**
    - tạo file python mới để tạo biểu đồ: `visualize_db.py`
        
        ```c
        import sqlite3
        import pandas as pd
        import matplotlib.pyplot as plt
        import os
        
        # Đường dẫn DB
        DB_PATH = 'databases/experiment_history.db'
        IMG_NAME = 'pema_result_graph.png'
        
        def visualize():
            if not os.path.exists(DB_PATH):
                print(f"❌ Lỗi: Không tìm thấy file database tại {DB_PATH}")
                print("   Bạn đã chạy main_algorithm.py chưa?")
                return
        
            print(f"✅ Đang đọc dữ liệu từ {DB_PATH}...")
            
            # Kết nối và query dữ liệu
            conn = sqlite3.connect(DB_PATH)
            query = """
                SELECT id, rps, response, cost, slo, experiment_time 
                FROM history 
                ORDER BY id ASC
            """
            df = pd.read_sql_query(query, conn)
            conn.close()
        
            if df.empty:
                print("⚠️ Database rỗng! Chưa có dữ liệu vòng lặp nào.")
                return
        
            print(f"📊 Tìm thấy {len(df)} vòng lặp (iterations). Đang vẽ biểu đồ...")
        
            # Cấu hình biểu đồ
            plt.figure(figsize=(12, 10))
            plt.suptitle(f'Kết Quả Thử Nghiệm PEMA ({len(df)} Iterations)', fontsize=16)
        
            # --- Biểu đồ 1: Workload (RPS) ---
            plt.subplot(3, 1, 1)
            plt.plot(df['id'], df['rps'], marker='.', color='blue', label='RPS (Workload)')
            plt.title('Workload (Requests Per Second)')
            plt.ylabel('RPS')
            plt.grid(True, linestyle='--', alpha=0.5)
            plt.legend()
        
            # --- Biểu đồ 2: Latency vs SLO ---
            plt.subplot(3, 1, 2)
            plt.plot(df['id'], df['response'], marker='x', color='green', label='P99 Latency')
            # Vẽ đường SLO
            slo_value = df['slo'].iloc[0] if not df['slo'].empty else 50
            plt.axhline(y=slo_value, color='red', linestyle='--', linewidth=2, label=f'SLO ({slo_value}ms)')
            
            plt.title('Performance (Latency vs SLO)')
            plt.ylabel('Latency (ms)')
            plt.grid(True, linestyle='--', alpha=0.5)
            plt.legend()
        
            # --- Biểu đồ 3: Total CPU Cost (Kết quả PEMA) ---
            plt.subplot(3, 1, 3)
            plt.plot(df['id'], df['cost'], marker='s', color='orange', linewidth=2, label='Total CPU Allocation')
            plt.title('Efficiency (Total CPU Cores Used)')
            plt.xlabel('Iteration (Vòng lặp)')
            plt.ylabel('Total CPU Cores')
            plt.grid(True, linestyle='--', alpha=0.5)
            plt.legend()
        
            # Lưu file
            plt.tight_layout()
            plt.savefig(IMG_NAME)
            print(f"🎉 XONG! Biểu đồ đã được lưu thành công: {IMG_NAME}")
            print(f"   Hãy copy file '{IMG_NAME}' ra máy thật để xem.")
        
        if __name__ == "__main__":
            visualize()
        ```
        
    - copy ra máy thật qua folder chung vagrant: (vagrant) `cp pema_hr_result_graph.png /vagrant/` ⇒ tự động copy vào địa chỉ Vagrantfile
    
    ![pema_hr_result_graph.png](pema_hr_result_graph.png)
    

# UPDATE: Cài linkerd (real rps and latency data)

- Fix collector_backend:
    - uncomment phần code query ở `get_request_per_seconds` và `get_response_latency` comment phần fake data đi (nếu đã chạy fake data)
    - Đổi query chứa từ `deployment` thành `kubernetes_name` ở `get_request_per_seconds` và `get_response_latency`

```bash
export LINKERD2_VERSION=edge-25.10.7 #Linkerd 2.19
curl -sL https://run.linkerd.io/install-edge | sh
```

```bash
#FOLLOW THE INFO LOG, cài xong sẽ ra 1 log dài, dùng code đó là đc
Add the linkerd CLI to your path with:

  export PATH=$PATH:/home/vagrant/.linkerd2/bin

Now run:

  # install the GatewayAPI CRDs
  kubectl apply -f https://github.com/kubernetes-sigs/gateway-api/releases/download/v1.2.1/standard-install.yaml

  linkerd check --pre                         # validate that Linkerd can be installed
  linkerd install --crds | kubectl apply -f - # install the Linkerd CRDs
  linkerd install | kubectl apply -f -        # install the control plane into the 'linkerd' namespace
  linkerd check                               # validate everything worked!

You can also obtain observability features by installing the viz extension:

  linkerd viz install | kubectl apply -f -  # install the viz extension into the 'linkerd-viz' namespace
  linkerd viz check                         # validate the extension works!
  linkerd viz dashboard #ko cần chạy cx đc  # launch the dashboard

```

- Reapply prometheus:

```bash
kubectl delete -f metric_deployments/prometheus_deployment
kubectl apply -f metric_deployments/prometheus_deployment
```

- Reapply microservice (hotel)

```bash
kubectl delete -Rf ~/advanced-pema/workload_module/hotel_reservation/kubernetes/ -n hr
kubectl apply -Rf ~/advanced-pema/workload_module/hotel_reservation/kubernetes/ -n hr
```

### log: `waiting for real workloads`

Thử các cách sau

- Chỉnh các thông số trong `main_algorithm.py` sao cho hợp lý
    - tăng SLO
    - giảm rps (`float(rps) < 50`)
- chỉnh default_config gần giống với khi giảm resource các pod (trong file `algorithm_data_hr.py`)
- tăng arrive rate khi chạy tải microservice `python3 hotel_reservation/load_generator.py 20 1200 log_data/hr1.csv`

### Kết quả

- Config cho kết quả này
    - SLO = 100
    - float rps=50
    - `python3 hotel_reservation/load_generator.py 40 1200 log_data/hr1.csv`  #arrive rate = 40ms

![chạy đủ 10 vòng](image%2011.png)

chạy đủ 10 vòng

![bắt đầu utils](image%2012.png)

bắt đầu utils

![nếu vượt ngưỡng SLO thì sẽ back lại config trước đó ⇒ scale up](image%2013.png)

nếu vượt ngưỡng SLO thì sẽ back lại config trước đó ⇒ scale up

![image.png](image%2014.png)

![phần rps bị drop là bởi hết thời gian chạy load generator phải chạy lại](pema_hr_result_graph%201.png)

phần rps bị drop là bởi hết thời gian chạy load generator phải chạy lại

### Kết quả chuẩn [!!!]

![PEMA gốc](image%2015.png)

PEMA gốc

![PEMA tối ưu](image_(1).png)

PEMA tối ưu

![So sánh 2 PEMA](image_(2).png)

So sánh 2 PEMA

# Tối ưu hóa PEMA

## 1. Fast Rollback (đã sửa thành smart rollback) ⇒ bỏ

- Sửa ở file main_algorithm.py
- Bình thường thì kể cả khi latency vượt quá SLO thì hệ thống vẫn chạy hết đủ 120s rồi mới restart ⇒ rất lâu

![image.png](image%2016.png)

- Áp dung fast rollback vào thì chỉ cần latency vượt quá 1 phát là hệ thống restart vòng lặp luôn ⇒ rất nhanh

![image.png](image%2017.png)

![image.png](image%2018.png)

## 2. PBScaler (Bottleneck-aware)

Trước khi tối ưu thì cứ giảm random rất nhiều pod, kể cả các pod bottleneck như frontend

![image.png](image%2019.png)

Chọn ra top 3 bottlenecks

- Nếu scale up: thì ưu tiên 3 cái này (code chưa có, chưa kiểm chứng)
- Nếu scale down: thì tránh 3 cái này ra

![scale down](image%2020.png)

scale down

```bash
[PBScaler] Protected Bottlenecks (Do NOT Scale Down): ['hotel-reserv-profile', 'hotel-reserv-frontend']
ARTIFICIAL UTILS:  {'hotel-reserv-geo': 1.0, 'hotel-reserv-geo-mongo': 0.142082812191989, 'hotel-reserv-profile-mongo': 0.15778066996893153, 'hotel-reserv-rate': 0.6717419967301268, 'hotel-reserv-recommendation': 0.4794790652250799, 'hotel-reserv-recommendation-mongo': 0.15560894366621444, 'hotel-reserv-reservation': 0.5752024516406216, 'hotel-reserv-reservation-mongo': 0.16468230717422816, 'hotel-reserv-search': 1.0, 'hotel-reserv-user': 0.5659104500904645, 'hotel-reserv-user-mongo': 0.15045008418840886}
N_s:  8 Threshold:  67.15828360904092
New configs:  {'hotel-reserv-geo-mongo': 0.4, 'hotel-reserv-profile-mongo': 0.4, 'hotel-reserv-recommendation-mongo': 0.4, 'hotel-reserv-reservation-mongo': 0.4, 'hotel-reserv-user': 0.4, 'hotel-reserv-user-mongo': 0.4, 'hotel-reserv-frontend': 0.5, 'hotel-reserv-geo': 0.3, 'hotel-reserv-profile': 0.5, 'hotel-reserv-profile-mmc': 0.1, 'hotel-reserv-rate': 0.5, 'hotel-reserv-rate-mmc': 0.1, 'hotel-reserv-rate-mongo': 0.1, 'hotel-reserv-recommendation': 0.5, 'hotel-reserv-reservation': 0.5, 'hotel-reserv-reservation-mmc': 0.1, 'hotel-reserv-search': 0.5}
Current RPS: 54.00285028502851

```

![pema_opt_result_graph.png](pema_opt_result_graph.png)

## 3. Smart Rollback (kết hợp fast rollback + heuristic guided)

Nâng cấp cơ chế **Fast Rollback** thành **Smart Rollback** với logic điều kiện:
1. **Vi phạm Nhẹ (SLO < Latency ≤ Panic):** Hệ thống chỉ vừa mới "chệch hướng" do thử nghiệm cấu hình mới. -> **Quay về cấu hình Ngay Trước Đó (Previous Config)**. Đây thường là cấu hình an toàn gần nhất.
2. **Vi phạm Nặng / Panic (SLO > Latency > Panic):** Hệ thống đang gặp nguy hiểm thực sự. -> **Quay về cấu hình Tốt Nhất Lịch Sử (Best Efficient/Sweet Spot)** hoặc Cấu hình An toàn nhất để dập tắt lửa ngay lập tức.

![pema_opt_hr.png](pema_opt_hr.png)