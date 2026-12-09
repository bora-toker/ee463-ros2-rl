# EE 463 — ROS 2 Jazzy + Gazebo Reproducibility & Setup Guide

Bu doküman, `bora-toker/ee463-ros2-rl` projesinin sıfırdan **Ubuntu 24.04.5 LTS** (VMware Workstation VM) üzerinde yeniden kurulup çalıştırılması için uygulanan tüm adımları birebir içerir.

## 1. Hedef Sistem Özellikleri
* **Hypervisor:** VMware Workstation (NAT ağ modu, örnek IP: `192.168.40.132`, hostname: `bora-ros2-gazebo`)
* **İşletim Sistemi:** Ubuntu 24.04.5 LTS (Noble Numbat)
* **Kaynaklar:** 2 vCPU, 3.8 GiB RAM, 20 GB Disk (kurulum sonrası ~4.6 GB boş alan)

---

## 2. SSH & Temel VM Araçları
VM içine kopyala-yapıştır (`open-vm-tools-desktop`) ve uzaktan yönetim (`openssh-server`) için:

```bash
sudo apt update && sudo apt install -y openssh-server
sudo apt-get update && sudo DEBIAN_FRONTEND=noninteractive apt-get install -y \
  open-vm-tools-desktop curl gnupg lsb-release git python3-pip python3-venv \
  build-essential cmake tmux
sudo apt-get clean
```

---

## 3. ROS 2 Jazzy & Gazebo Harmonic Kurulumu
Disk alanını verimli kullanmak için `desktop-full` yerine çekirdek + Gazebo + görselleştirme paketleri kurulmuştur:

```bash
sudo apt-get install -y software-properties-common
sudo add-apt-repository -y universe

# ROS 2 Jazzy deposu
sudo curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key \
  -o /usr/share/keyrings/ros-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] \
  http://packages.ros.org/ros2/ubuntu $(. /etc/os-release && echo $UBUNTU_CODENAME) main" | \
  sudo tee /etc/apt/sources.list.d/ros2.list > /dev/null

# OSRF Gazebo deposu
sudo curl -sSL https://packages.osrfoundation.org/gazebo.gpg \
  -o /usr/share/keyrings/pkgs-osrf-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/pkgs-osrf-archive-keyring.gpg] \
  http://packages.osrfoundation.org/gazebo/ubuntu-stable $(. /etc/os-release && echo $UBUNTU_CODENAME) main" | \
  sudo tee /etc/apt/sources.list.d/gazebo-stable.list > /dev/null

sudo apt-get update
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y \
  ros-jazzy-ros-base \
  ros-jazzy-ros-gz \
  ros-jazzy-rviz2 \
  ros-jazzy-rqt-graph \
  ros-jazzy-xacro \
  ros-jazzy-robot-state-publisher \
  ros-jazzy-joint-state-publisher \
  ros-jazzy-rmw-cyclonedds-cpp \
  ros-jazzy-generate-parameter-library-py \
  python3-colcon-common-extensions

sudo apt-get clean
sudo rm -rf /var/lib/apt/lists/*
```

---

## 4. Python RL & Kontrol Bağımlılıkları
VM'de GPU passthrough olmadığı için disk/RAM tasarrufu amacıyla CPU-only `torch` ve `tensorflow-cpu` kurulmuştur:

```bash
python3 -m pip install --no-cache-dir --break-system-packages \
  torch --index-url https://download.pytorch.org/whl/cpu

python3 -m pip install --no-cache-dir --break-system-packages \
  tensorflow-cpu==2.17.0 control sympy scipy matplotlib ipykernel nbformat
```

---

## 5. Ortam Değişkenleri & Workspace Derleme (`colcon`)

### `~/.bashrc` Kalıcı Ayarları
```bash
echo "source /opt/ros/jazzy/setup.bash" >> ~/.bashrc
echo "export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp" >> ~/.bashrc
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
echo "[ -f ~/ros2_ws/install/setup.bash ] && source ~/ros2_ws/install/setup.bash" >> ~/.bashrc
source ~/.bashrc
```

### Derleme
```bash
mkdir -p ~/ros2_ws
# Repo src/ klasörünü ~/ros2_ws/src altına kopyalayın veya klonlayın
cd ~/ros2_ws
colcon build --symlink-install --parallel-workers 2
```
*Doğrulanan çıktı:* 7 paket (`cart_pole_bringup`, `cart_pole_observation_interface`, `cart_pole_observation`, `simulation_control`, `cart_pole_model_based_controller`, `cart_pole_reinforcement_learning`, `genesis_simulations`) ~21.8 saniyede derlenir.

---

## 6. Çalıştırma & Canlı İzleme (`tmux`)

### Ortak `tmux` Oturumu
```bash
tmux new-session -d -s ros2 -n sim 'cd ~/ros2_ws && exec bash'
tmux split-window -h -t ros2:sim 'cd ~/ros2_ws && exec bash'
tmux split-window -v -t ros2:sim.1 'cd ~/ros2_ws && exec bash'
tmux attach -t ros2
```

### Simülasyon & Kontrolcü Komutları
1. **Bölme 0 (Gazebo + Köprü + Gözlemci):**
   ```bash
   export DISPLAY=:0
   ros2 launch cart_pole_bringup cart_pole.launch.py
   ```
2. **Bölme 1 (Model Tabanlı Kontrolcü):**
   ```bash
   ros2 run cart_pole_model_based_controller linear_approximation_control_node
   ```
   *(veya RL düğümleri: `cart_pole_basic_policy_node`, `cart_pole_neural_network_policy`, `cart_pole_deep_q_learning_policy_node`)*
3. **Bölme 2 (Canlı İnceleme):**
   ```bash
   ros2 node list
   ros2 topic list
   ros2 topic echo /observations
   ```
