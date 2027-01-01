# ROS 2 Jazzy + Gazebo Cart-Pole: Model-Based Control vs. Reinforcement Learning

**EE 463 Introduction to Robotics (IZTECH)** — Closed-loop control & reinforcement learning benchmark in **ROS 2 Jazzy** and **Gazebo Harmonic**.

> **Acknowledgement:** Built upon [Wiktor-99/reinforcement_learning_playground](https://github.com/Wiktor-99/reinforcement_learning_playground) (based on Arent & Szulc, 2018), extended with ROS 2 Jazzy/C++ deadlock fixes, a 50 Hz LQR controller, a disturbance-randomized continuous-action PPO agent, and an automated Gazebo disturbance-rejection benchmark.

---

## Key Improvements Over Baseline
1. **ROS 2 Service & Executor Bug Fixes:**
   - Fixed constructor deadlock in `simulation_control_node.cpp` (moved `/robot_description` subscription onto the main node and registered `/restart_sim_service` immediately; replaced `rclcpp::sleep_for` with wall-clock `std::this_thread::sleep_for`).
   - Replaced blocking `wait_for_service()` inside `SingleThreadedExecutor` timer callbacks with non-blocking `service_is_ready()` in `cart_pole_learning_control_node.py`.
   - Added `headless:=true` (`-s -r`) and `--render-engine ogre` support in `cart_pole.launch.py`.
2. **50 Hz Optimal LQR Controller (`lqr_control_node.py`):**
   - Replaced arbitrary 10 Hz pole placement with infinite-horizon LQR ($Q = \text{diag}(10, 100, 1, 10),\ R = 0.1$) at 50 Hz.
3. **Continuous-Action PPO Agent (`cart_pole_ppo_node.py` & `cart_pole_ppo_env.py`):**
   - Trained with Stable-Baselines3 PPO (100k timesteps) on an exact nonlinear Euler-Lagrange model matching `cart_pole.urdf.xacro` with random $\pm 8\text{--}18\,\text{N}$ disturbance injection, then deployed zero-shot to live Gazebo at 50 Hz.

---

## Gazebo Disturbance-Rejection Benchmark (Fair Additive Injection)

Evaluated with [scripts/benchmark_v2.py](scripts/benchmark_v2.py) using a single publisher (`fair_benchmark_node`) summing controller commands (`effort_cmd_ctrl`) and disturbances (`ctrl_u + dist_u` -> `/effort_cmd`) to eliminate `/effort_cmd` topic race conditions.

### Test A (0 N Stability), Test B (12 N × 0.15 s, 3 Trials), Test C (Max Force Sweep)

![Test A: Unperturbed Stability](results/testA_stability.png)
![Test B: 12 N Disturbance Rejection](results/testB_disturbance_12N.png)
![Test C: Maximum Disturbance Tolerance](results/testC_max_disturbance.png)

| Controller | Origin | Action Space | Test A (0 N) | Test B Pass (12 N) | Peak Angle ($\max\|\theta\|$) | Peak Cart Drift ($\max\|x\|$) | Settling Time ($t_s$) | Control Energy ($\int u^2 dt$) | Angle RMSE | Max Force (Test C) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Pole Placement (10 Hz)** | Baseline | Cont. (no clamp) | PASS | 3/3 | $11.56 \pm 0.23^\circ$ | $0.540 \pm 0.016\,\text{m}$ | $2.110 \pm 0.022\,\text{s}$ | $40.91 \pm 2.12\,\text{N}^2\text{s}$ | $3.01 \pm 0.08^\circ$ | $10\,\text{N}$ |
| **Policy Gradient (20 Hz)** | Baseline\* | Discrete $\pm 10\,\text{N}$ | PASS | 0/3 | — | — | — | — | — | $0\,\text{N}$ |
| **DQN (20 Hz)** | Baseline\* | Discrete $\pm 10\,\text{N}$ | FAIL | 0/3 | — | — | — | — | — | $0\,\text{N}$ |
| **LQR (50 Hz)** | **Added** | Cont. (no clamp) | PASS | 3/3 | $4.77 \pm 0.05^\circ$ | $0.139 \pm 0.001\,\text{m}$ | $1.253 \pm 0.023\,\text{s}$ | **$27.40 \pm 0.44\,\text{N}^2\text{s}$** | $1.14 \pm 0.01^\circ$ | **$30\,\text{N}^+$** |
| **PPO RL (50 Hz)** | **Added** | Cont. $\pm 50\,\text{N}$ | PASS | 3/3 | **$1.29 \pm 0.02^\circ$** | **$0.025 \pm 0.001\,\text{m}$** | **$0.026 \pm 0.003\,\text{s}$** | $29.26 \pm 1.44\,\text{N}^2\text{s}$ | **$0.23 \pm 0.01^\circ$** | **$30\,\text{N}^+$** |

*\*Weight persistence (`.npz`) and `mode:=auto/eval/train` parameter added over the original repository.*

Raw metrics: [results/benchmark_v2_summary.csv](results/benchmark_v2_summary.csv) | Benchmark runner: [scripts/benchmark_v2.py](scripts/benchmark_v2.py) | Presentations: [TR PDF](docs/sunum_ee463.pdf) · [EN PDF](docs/sunum_ee463_en.pdf)

---

## Quick Start (Ubuntu 24.04 + ROS 2 Jazzy)
Full VM setup and reproducibility steps are documented in [docs/VM_REPRODUCIBILITY_GUIDE.md](docs/VM_REPRODUCIBILITY_GUIDE.md).

```bash
cd ~/ros2_ws
colcon build --symlink-install
source install/setup.bash

# Terminal 1: Launch Gazebo + Bridge + Observer + Reset Service
ros2 launch cart_pole_bringup cart_pole.launch.py          # GUI (--render-engine ogre)
# or: ros2 launch cart_pole_bringup cart_pole.launch.py headless:=true

# Terminal 2: Run a controller
ros2 run cart_pole_model_based_controller lqr_control_node
# or: ros2 run cart_pole_reinforcement_learning cart_pole_ppo_node
# or: ros2 run cart_pole_model_based_controller linear_approximation_control_node

# Train / regenerate weights (optional; stored under models/ or $CART_POLE_MODEL_DIR)
python3 scripts/train_tf_baselines.py
ros2 run cart_pole_reinforcement_learning cart_pole_ppo_node --ros-args -p mode:=train -p timesteps:=100000

# Automated 5-controller benchmark (fair additive disturbance injection)
python3 scripts/benchmark_v2.py
```
