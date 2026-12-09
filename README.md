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

## Gazebo Disturbance-Rejection Benchmark (`12 N` for `0.15 s`)

![Benchmark Comparison](results/benchmark_comparison.png)

| Controller | Peak Angle ($\max\|\theta\|$) | Peak Cart Drift ($\max\|x\|$) | Settling Time ($t_s$) | Angle RMSE | Control Energy ($\int u^2 dt$) | Outcome |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Pole Placement (10 Hz, Baseline)** | $80.21^\circ$ | $0.568\,\text{m}$ | $1.19\,\text{s}^*$ | $17.28^\circ$ | $10070.4\,\text{N}^2\text{s}$ | Hit rail/pole limit & reset |
| **LQR (50 Hz)** | $10.38^\circ$ | $0.309\,\text{m}$ | $1.51\,\text{s}$ | $2.45^\circ$ | **$88.8\,\text{N}^2\text{s}$** | Lowest control energy, smooth recovery |
| **PPO RL (50 Hz)** | **$7.00^\circ$** | **$0.094\,\text{m}$** | **$0.93\,\text{s}$** | **$1.19^\circ$** | $172.7\,\text{N}^2\text{s}$ | Tightest & fastest disturbance rejection |

Raw metrics: [results/benchmark_metrics.csv](results/benchmark_metrics.csv) | Benchmark runner: [scripts/benchmark_controllers.py](scripts/benchmark_controllers.py)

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

# Automated 3-controller benchmark
python3 scripts/benchmark_controllers.py
```
