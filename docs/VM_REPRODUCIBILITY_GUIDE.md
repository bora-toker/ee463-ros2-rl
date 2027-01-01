# EE 463 — ROS 2 Jazzy + Gazebo Reproducibility & Setup Guide

Bu doküman, `bora-toker/ee463-ros2-rl` projesinin sıfırdan **Ubuntu 24.04.5 LTS** (VMware Workstation VM) üzerinde yeniden kurulup çalıştırılması için uygulanan tüm adımları birebir içerir.

## 1. Hedef Sistem Özellikleri
* **Hypervisor:** VMware Workstation (NAT ağ modu, örnek IP: `192.168.40.132`, hostname: `bora-ros2-gazebo`)
* **İşletim Sistemi:** Ubuntu 24.04.5 LTS (Noble Numbat)
* **Kaynaklar:** 4 vCPU, 7.7 GiB RAM, 20 GB Disk (kurulum sonrası ~4.2 GB boş alan)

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
  tensorflow-cpu==2.17.0 control sympy scipy matplotlib ipykernel nbformat \
  gymnasium==1.4.0 stable-baselines3==2.9.2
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

### Simülasyon, Kontrolcüler & Benchmark Komutları
1. **Bölme 0 (Gazebo GUI + Köprü + Gözlemci + Reset Servisi):**
   ```bash
   export DISPLAY=:0
   export XAUTHORITY=$(ls /run/user/1000/.mutter-Xwaylandauth.* 2>/dev/null | head -n 1)
   ros2 launch cart_pole_bringup cart_pole.launch.py
   # Arayüzsüz (eğitim / hızlı benchmark) modu:
   # ros2 launch cart_pole_bringup cart_pole.launch.py headless:=true
   ```
   *(GUI modu VMware üzerinde akıcı 3B görüntü için `--render-engine ogre` kullanır.)*

2. **Bölme 1 (Kontrolcüler — birini seç):**
   ```bash
   # Orijinal (Baseline) Kontrolcüler
   ros2 run cart_pole_model_based_controller linear_approximation_control_node       # Pole Placement (10 Hz)
   ros2 run cart_pole_reinforcement_learning cart_pole_basic_policy_node             # Kural tabanlı (if/else)
   ros2 run cart_pole_reinforcement_learning cart_pole_neural_network_policy_node    # Policy Gradient (20 Hz, .npz)
   ros2 run cart_pole_reinforcement_learning cart_pole_deep_q_learning_policy_node   # DQN (20 Hz, .npz)

   # Eklenen Kontrolcüler
   ros2 run cart_pole_model_based_controller lqr_control_node                        # LQR (50 Hz)
   ros2 run cart_pole_reinforcement_learning cart_pole_ppo_node                      # PPO RL (50 Hz, .zip)
   ```

3. **Eğitim & Adil Benchmark (`v2`):**
   ```bash
   # TF Policy Gradient + DQN hızlı Sim-to-Gazebo eğitimi (.npz)
   python3 scripts/train_tf_baselines.py

   # PPO RL eğitimi (100k adım -> models/ppo_cartpole.zip)
   ros2 run cart_pole_reinforcement_learning cart_pole_ppo_node --ros-args -p mode:=train -p timesteps:=100000

   # 5 kontrolcülü toplamalı darbe benchmark'ı (Gazebo açıkken)
   python3 scripts/benchmark_v2.py
   ```

4. **Bölme 2 (Canlı İnceleme & Sıfırlama):**
   ```bash
   ros2 node list
   ros2 topic list
   ros2 topic echo /observations
   ros2 topic hz /observations
   ros2 service call /restart_sim_service std_srvs/srv/Empty
   rqt_graph
   ```
