import csv
import os
import signal
import subprocess
import time
import matplotlib.pyplot as plt
import numpy as np
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float64
from std_srvs.srv import Empty

from cart_pole_observation_interface.msg import CartPoleObservation


CONTROLLERS = [
    ("Pole Placement (10 Hz)", "cart_pole_model_based_controller", "linear_approximation_control_node"),
    ("LQR (50 Hz)", "cart_pole_model_based_controller", "lqr_control_node"),
    ("Policy Gradient (20 Hz)", "cart_pole_reinforcement_learning", "cart_pole_neural_network_policy_node"),
    ("DQN (20 Hz)", "cart_pole_reinforcement_learning", "cart_pole_deep_q_learning_policy_node"),
    ("PPO RL (50 Hz)", "cart_pole_reinforcement_learning", "cart_pole_ppo_node"),
]


class BenchmarkLogger(Node):
    def __init__(self):
        super().__init__("benchmark_logger")
        self.records = []
        self.latest_u = 0.0
        self.latest_theta = 0.0
        self.u_received = False
        self.recording = False
        self.t0 = 0.0
        self.obs_sub = self.create_subscription(CartPoleObservation, "observations", self._on_obs, 50)
        self.u_sub = self.create_subscription(Float64, "effort_cmd", self._on_u, 50)
        self.u_pub = self.create_publisher(Float64, "effort_cmd", 10)
        self.reset_cli = self.create_client(Empty, "restart_sim_service")

    def _on_u(self, msg: Float64):
        self.latest_u = float(msg.data)
        self.u_received = True

    def _on_obs(self, msg: CartPoleObservation):
        self.latest_theta = float(msg.pole_angle)
        if not self.recording:
            return
        t = time.monotonic() - self.t0
        self.records.append(
            (t, float(msg.cart_position), float(msg.pole_angle), float(msg.cart_velocity), float(msg.pole_angular_velocity), self.latest_u)
        )

    def reset_sim(self):
        self.reset_cli.wait_for_service(timeout_sec=5.0)
        fut = self.reset_cli.call_async(Empty.Request())
        rclpy.spin_until_future_complete(self, fut, timeout_sec=5.0)
        time.sleep(1.5)


def spin_for(node: Node, duration: float):
    end = time.monotonic() + duration
    while time.monotonic() < end:
        rclpy.spin_once(node, timeout_sec=0.01)


def compute_metrics(arr: np.ndarray, dist_end: float = 1.2):
    t = arr[:, 0]
    x = arr[:, 1]
    theta = arr[:, 2]
    u = arr[:, 5]

    peak_theta_deg = float(np.degrees(np.max(np.abs(theta))))
    peak_x = float(np.max(np.abs(x)))
    rmse_theta_deg = float(np.degrees(np.sqrt(np.mean(theta ** 2))))
    energy = float(np.trapezoid(u ** 2, t)) if hasattr(np, "trapezoid") else float(np.trapz(u ** 2, t))

    # Settling time after disturbance ends (|theta| < 0.02 rad ~ 1.15 deg)
    post = t >= dist_end
    t_post = t[post]
    th_post = np.abs(theta[post])
    unsettled = np.where(th_post >= 0.02)[0]
    if len(unsettled) == 0:
        settling_time = 0.0
    elif unsettled[-1] == len(t_post) - 1:
        settling_time = float("nan")
    else:
        settling_time = float(t_post[unsettled[-1] + 1] - dist_end)

    return {
        "peak_theta_deg": peak_theta_deg,
        "peak_x_m": peak_x,
        "settling_time_s": settling_time,
        "control_energy_n2s": energy,
        "rmse_theta_deg": rmse_theta_deg,
    }


def main():
    os.makedirs(os.path.expanduser("~/ros2_ws/results"), exist_ok=True)
    rclpy.init()
    node = BenchmarkLogger()

    all_series = {}
    metrics_rows = []

    try:
        for label, pkg, exe in CONTROLLERS:
            print(f"\n=== Benchmarking: {label} ===")
            node.reset_sim()
            node.u_received = False
            proc = subprocess.Popen(
                ["ros2", "run", pkg, exe],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                preexec_fn=os.setsid,
            )
            try:
                # Wait until controller starts publishing and pole is upright
                wait_end = time.monotonic() + 10.0
                while time.monotonic() < wait_end:
                    rclpy.spin_once(node, timeout_sec=0.02)
                    if node.u_received and abs(node.latest_theta) < 0.05:
                        break
                spin_for(node, 1.5)

                node.records = []
                node.t0 = time.monotonic()
                node.recording = True

                # 1.0s baseline
                spin_for(node, 1.0)

                # 0.15s standardized 12 N disturbance pulse
                dist_end = time.monotonic() + 0.15
                while time.monotonic() < dist_end:
                    node.u_pub.publish(Float64(data=12.0))
                    rclpy.spin_once(node, timeout_sec=0.005)
                    time.sleep(0.005)

                # 3.85s recovery
                spin_for(node, 3.85)
                node.recording = False
            finally:
                os.killpg(os.getpgid(proc.pid), signal.SIGINT)
                proc.wait(timeout=5)
                time.sleep(0.5)

            arr = np.array(node.records, dtype=np.float64)
            all_series[label] = arr
            m = compute_metrics(arr, dist_end=1.15)
            m["controller"] = label
            metrics_rows.append(m)
            print(
                f"  Peak |theta|={m['peak_theta_deg']:.2f} deg | Peak |x|={m['peak_x_m']:.3f} m | "
                f"t_s={m['settling_time_s']:.2f} s | Energy={m['control_energy_n2s']:.1f} N^2s"
            )
    finally:
        node.destroy_node()
        rclpy.shutdown()

    # Save metrics CSV
    metrics_path = os.path.expanduser("~/ros2_ws/results/benchmark_metrics.csv")
    with open(metrics_path, "w", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["controller", "peak_theta_deg", "peak_x_m", "settling_time_s", "control_energy_n2s", "rmse_theta_deg"],
        )
        writer.writeheader()
        writer.writerows(metrics_rows)

    # Plot comparison
    fig, axes = plt.subplots(3, 1, figsize=(10, 8), sharex=True)
    colors = {
        "Pole Placement (10 Hz)": "#6f6f6f",
        "LQR (50 Hz)": "#0f62fe",
        "Policy Gradient (20 Hz)": "#8a3ffc",
        "DQN (20 Hz)": "#ff832b",
        "PPO RL (50 Hz)": "#da1e28",
    }

    for label, arr in all_series.items():
        c = colors[label]
        axes[0].plot(arr[:, 0], np.degrees(arr[:, 2]), label=label, color=c, linewidth=1.8)
        axes[1].plot(arr[:, 0], arr[:, 1], label=label, color=c, linewidth=1.8)
        axes[2].plot(arr[:, 0], arr[:, 5], label=label, color=c, linewidth=1.4, alpha=0.9)

    for ax in axes:
        ax.axvspan(1.0, 1.15, color="#f1c21b", alpha=0.25, label="12 N Disturbance (0.15s)" if ax is axes[0] else None)
        ax.grid(True, linestyle="--", alpha=0.35)

    axes[0].set_ylabel("Pole Angle (deg)")
    axes[0].set_title("Gazebo Cart-Pole Disturbance Rejection: Pole Placement vs. LQR vs. PPO")
    axes[0].legend(loc="upper right", frameon=True)
    axes[1].set_ylabel("Cart Position (m)")
    axes[2].set_ylabel("Control Effort (N)")
    axes[2].set_xlabel("Time (s)")

    fig.tight_layout()
    plot_path = os.path.expanduser("~/ros2_ws/results/benchmark_comparison.png")
    fig.savefig(plot_path, dpi=180)
    print(f"\nSaved metrics -> {metrics_path}")
    print(f"Saved plot    -> {plot_path}")


if __name__ == "__main__":
    main()
