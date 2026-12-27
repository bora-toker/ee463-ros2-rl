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

COLORS = {
    "Pole Placement (10 Hz)": "#6f6f6f",
    "LQR (50 Hz)": "#0f62fe",
    "Policy Gradient (20 Hz)": "#8a3ffc",
    "DQN (20 Hz)": "#ff832b",
    "PPO RL (50 Hz)": "#da1e28",
}

FAIL_THETA_RAD = 1.35  # ~77.3 deg (just before ±1.4 rad joint stop / reset)
SETTLE_THETA_RAD = 0.02  # ~1.15 deg


class FairBenchmarkNode(Node):
    """Additive disturbance injector & synchronized state logger (zero /effort_cmd race)."""

    def __init__(self):
        super().__init__("fair_benchmark_node")
        self.ctrl_u = 0.0
        self.dist_u = 0.0
        self.last_total_u = 0.0
        self.ctrl_u_received = False
        self.obs_received = False
        self.latest_obs = None
        self.recording = False
        self.t0 = 0.0
        self.records = []

        self.obs_sub = self.create_subscription(CartPoleObservation, "observations", self._on_obs, 50)
        self.ctrl_u_sub = self.create_subscription(Float64, "effort_cmd_ctrl", self._on_ctrl_u, 50)
        self.cmd_pub = self.create_publisher(Float64, "effort_cmd", 50)
        self.reset_cli = self.create_client(Empty, "restart_sim_service")

    def _on_ctrl_u(self, msg: Float64):
        self.ctrl_u = float(msg.data)
        self.ctrl_u_received = True
        if self.recording:
            self._publish_total()

    def _publish_total(self):
        total = self.ctrl_u + self.dist_u
        self.last_total_u = total
        self.cmd_pub.publish(Float64(data=total))

    def _on_obs(self, msg: CartPoleObservation):
        self.obs_received = True
        self.latest_obs = msg
        if not self.recording:
            return
        t = time.monotonic() - self.t0
        self.records.append(
            (
                t,
                float(msg.cart_position),
                float(msg.pole_angle),
                float(msg.cart_velocity),
                float(msg.pole_angular_velocity),
                self.ctrl_u,
                self.dist_u,
                self.last_total_u,
            )
        )

    def reset_sim_clean(self):
        self.dist_u = 0.0
        self.ctrl_u = 0.0
        self.cmd_pub.publish(Float64(data=0.0))
        self.reset_cli.wait_for_service(timeout_sec=10.0)
        fut = self.reset_cli.call_async(Empty.Request())
        rclpy.spin_until_future_complete(self, fut, timeout_sec=10.0)
        # Wait for first fresh upright observation after spawn
        self.obs_received = False
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline:
            rclpy.spin_once(self, timeout_sec=0.01)
            if self.obs_received and self.latest_obs is not None:
                if abs(self.latest_obs.pole_angle) < 0.05 and abs(self.latest_obs.cart_position) < 0.05:
                    break


def start_controller(pkg: str, exe: str):
    return subprocess.Popen(
        ["ros2", "run", pkg, exe, "--ros-args", "-r", "effort_cmd:=effort_cmd_ctrl"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        preexec_fn=os.setsid,
    )


def stop_controller(proc):
    if proc is None:
        return
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGINT)
        proc.wait(timeout=5)
    except Exception:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except Exception:
            pass
    time.sleep(0.3)


def run_trial(node: FairBenchmarkNode, dist_force: float, duration: float = 5.0, dist_start: float = 1.0, dist_dur: float = 0.15):
    """Run one clean synchronized trial starting at x=0, theta=0 right after reset."""
    node.reset_sim_clean()
    node.records = []
    node.t0 = time.monotonic()
    node.recording = True
    node.dist_u = 0.0

    last_inj = 0.0
    while True:
        now = time.monotonic()
        elapsed = now - node.t0
        if elapsed >= duration:
            break

        if dist_start <= elapsed < (dist_start + dist_dur):
            node.dist_u = dist_force
        else:
            node.dist_u = 0.0

        # Ensure additive disturbance is pushed promptly at 100 Hz during disturbance window
        if now - last_inj >= 0.01:
            node._publish_total()
            last_inj = now

        rclpy.spin_once(node, timeout_sec=0.005)

        # Early failure detection if pole hits near ±1.4 rad limit
        if node.latest_obs is not None and abs(node.latest_obs.pole_angle) >= FAIL_THETA_RAD:
            # Record one final moment and continue briefly or break cleanly
            break

    node.recording = False
    node.dist_u = 0.0
    node.ctrl_u = 0.0
    node.cmd_pub.publish(Float64(data=0.0))

    arr = np.array(node.records, dtype=np.float64)
    return arr, analyze_trial(arr, dist_end=dist_start + dist_dur)


def analyze_trial(arr: np.ndarray, dist_end: float = 1.15):
    if len(arr) < 5:
        return {"passed": False, "peak_theta_deg": float("nan"), "peak_x_m": float("nan"),
                "settling_time_s": float("nan"), "energy_n2s": float("nan"), "rmse_theta_deg": float("nan")}

    t = arr[:, 0]
    x = arr[:, 1]
    theta = arr[:, 2]
    u_ctrl = arr[:, 5]

    passed = bool(np.max(np.abs(theta)) < FAIL_THETA_RAD)
    peak_theta_deg = float(np.degrees(np.max(np.abs(theta))))
    peak_x_m = float(np.max(np.abs(x)))
    rmse_theta_deg = float(np.degrees(np.sqrt(np.mean(theta ** 2))))
    trapz = np.trapezoid if hasattr(np, "trapezoid") else np.trapz
    energy = float(trapz(u_ctrl ** 2, t))

    settling_time = float("nan")
    if passed:
        post = t >= dist_end
        if np.any(post):
            t_post = t[post]
            th_post = np.abs(theta[post])
            unsettled = np.where(th_post >= SETTLE_THETA_RAD)[0]
            if len(unsettled) == 0:
                settling_time = 0.0
            elif unsettled[-1] < len(t_post) - 1:
                settling_time = float(t_post[unsettled[-1] + 1] - dist_end)

    return {
        "passed": passed,
        "peak_theta_deg": peak_theta_deg,
        "peak_x_m": peak_x_m,
        "settling_time_s": settling_time,
        "energy_n2s": energy,
        "rmse_theta_deg": rmse_theta_deg,
    }


def main():
    out_dir = os.path.expanduser("~/ros2_ws/results")
    os.makedirs(out_dir, exist_ok=True)

    rclpy.init()
    node = FairBenchmarkNode()

    test_a_series = {}
    test_b_series = {}
    summary_rows = []
    test_c_max_force = {}

    try:
        for label, pkg, exe in CONTROLLERS:
            print(f"\n==========================================")
            print(f"Testing: {label}")
            print(f"==========================================")
            node.ctrl_u_received = False
            proc = start_controller(pkg, exe)
            try:
                # Warmup: wait for controller imports & first published command
                warm_end = time.monotonic() + 15.0
                while time.monotonic() < warm_end and not node.ctrl_u_received:
                    rclpy.spin_once(node, timeout_sec=0.05)
                if not node.ctrl_u_received:
                    print(f"  [WARN] Controller {label} did not publish within 15s; skipping.")
                    continue

                # --- TEST A: Zero-disturbance upright stability (4.0 s) ---
                arr_a, ma = run_trial(node, dist_force=0.0, duration=4.0, dist_start=10.0)
                test_a_series[label] = arr_a
                print(f"  [Test A - 0 N] {'PASS' if ma['passed'] else 'FAIL'} | "
                      f"Peak |theta|={ma['peak_theta_deg']:.2f} deg | Peak |x|={ma['peak_x_m']:.3f} m")

                # --- TEST B: Standardized additive 12 N x 0.15 s (N = 3 trials) ---
                trials_b = []
                series_b = []
                for k in range(3):
                    arr_b, mb = run_trial(node, dist_force=12.0, duration=5.0, dist_start=1.0, dist_dur=0.15)
                    trials_b.append(mb)
                    series_b.append(arr_b)
                    status = "PASS" if mb["passed"] else "FAIL"
                    print(f"  [Test B - 12 N #{k+1}] {status} | Peak |theta|={mb['peak_theta_deg']:.2f} deg | "
                          f"Peak |x|={mb['peak_x_m']:.3f} m | t_s={mb['settling_time_s']:.2f} s | E={mb['energy_n2s']:.1f}")
                test_b_series[label] = series_b

                pass_list = [m for m in trials_b if m["passed"]]
                pass_rate = f"{len(pass_list)}/3"
                def fmt(key):
                    vals = [m[key] for m in pass_list if not np.isnan(m[key])]
                    if not vals:
                        return ("nan", "nan")
                    return (f"{np.mean(vals):.3f}", f"{np.std(vals):.3f}")

                pt_m, pt_s = fmt("peak_theta_deg")
                px_m, px_s = fmt("peak_x_m")
                ts_m, ts_s = fmt("settling_time_s")
                en_m, en_s = fmt("energy_n2s")
                rm_m, rm_s = fmt("rmse_theta_deg")
                summary_rows.append({
                    "controller": label,
                    "testA_0N_pass": "PASS" if ma["passed"] else "FAIL",
                    "testB_12N_pass_rate": pass_rate,
                    "peak_theta_deg_mean": pt_m,
                    "peak_theta_deg_std": pt_s,
                    "peak_x_m_mean": px_m,
                    "peak_x_m_std": px_s,
                    "settling_time_s_mean": ts_m,
                    "settling_time_s_std": ts_s,
                    "energy_n2s_mean": en_m,
                    "energy_n2s_std": en_s,
                    "rmse_theta_deg_mean": rm_m,
                    "rmse_theta_deg_std": rm_s,
                })

                # --- TEST C: Max Disturbance Sweep (only if passed Test A) ---
                max_f = 0
                if ma["passed"]:
                    for f_test in [5.0, 10.0, 15.0, 20.0, 25.0, 30.0]:
                        _, mc = run_trial(node, dist_force=f_test, duration=4.5, dist_start=1.0, dist_dur=0.15)
                        tag = "PASS" if mc["passed"] else "FAIL"
                        print(f"  [Test C - {int(f_test):2d} N] {tag} | Peak |theta|={mc['peak_theta_deg']:.2f} deg")
                        if mc["passed"]:
                            max_f = int(f_test)
                        else:
                            break
                test_c_max_force[label] = max_f
            finally:
                stop_controller(proc)

    finally:
        node.destroy_node()
        rclpy.shutdown()

    # Save CSV summary
    csv_path = os.path.join(out_dir, "benchmark_v2_summary.csv")
    fieldnames = [
        "controller", "testA_0N_pass", "testB_12N_pass_rate",
        "peak_theta_deg_mean", "peak_theta_deg_std",
        "peak_x_m_mean", "peak_x_m_std",
        "settling_time_s_mean", "settling_time_s_std",
        "energy_n2s_mean", "energy_n2s_std",
        "rmse_theta_deg_mean", "rmse_theta_deg_std",
    ]
    with open(csv_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in summary_rows:
            r["max_dist_force_N"] = test_c_max_force.get(r["controller"], 0)
        # Re-open with max_dist_force_N included
    fieldnames.append("max_dist_force_N")
    with open(csv_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(summary_rows)

    # Plot Test A (Zero-disturbance stability)
    fig, axes = plt.subplots(2, 1, figsize=(10, 6), sharex=True)
    for label, arr in test_a_series.items():
        if len(arr) < 2:
            continue
        axes[0].plot(arr[:, 0], np.degrees(arr[:, 2]), label=label, color=COLORS[label], linewidth=1.7)
        axes[1].plot(arr[:, 0], arr[:, 1], label=label, color=COLORS[label], linewidth=1.7)
    axes[0].set_ylabel("Pole Angle (deg)")
    axes[0].set_title("Test A: Zero-Disturbance Upright Stability (All start at x=0, theta=0)")
    axes[0].legend(loc="best", frameon=True)
    axes[1].set_ylabel("Cart Position (m)")
    axes[1].set_xlabel("Time (s)")
    for ax in axes:
        ax.grid(True, linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "testA_stability.png"), dpi=180)
    plt.close(fig)

    # Plot Test B (Additive 12 N x 0.15 s, trial #1 clean overlay from t=0)
    fig, axes = plt.subplots(3, 1, figsize=(10, 8), sharex=True)
    for label, slist in test_b_series.items():
        if not slist or len(slist[0]) < 2:
            continue
        arr = slist[0]
        c = COLORS[label]
        axes[0].plot(arr[:, 0], np.degrees(arr[:, 2]), label=label, color=c, linewidth=1.8)
        axes[1].plot(arr[:, 0], arr[:, 1], label=label, color=c, linewidth=1.8)
        axes[2].plot(arr[:, 0], arr[:, 5], label=label, color=c, linewidth=1.5, alpha=0.9)
    for ax in axes:
        ax.axvspan(1.0, 1.15, color="#f1c21b", alpha=0.25, label="Additive 12 N (0.15 s)" if ax is axes[0] else None)
        ax.grid(True, linestyle="--", alpha=0.35)
    axes[0].set_ylabel("Pole Angle (deg)")
    axes[0].set_title("Test B: Fair Additive Disturbance (12 N x 0.15 s = 1.8 N·s, Synchronized t=0)")
    axes[0].legend(loc="upper right", frameon=True, fontsize=9)
    axes[1].set_ylabel("Cart Position (m)")
    axes[2].set_ylabel("Controller Effort (N)")
    axes[2].set_xlabel("Time (s)")
    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "testB_disturbance_12N.png"), dpi=180)
    plt.close(fig)

    # Plot Test C (Max survived disturbance force)
    fig, ax = plt.subplots(figsize=(9, 4.5))
    labels = list(test_c_max_force.keys())
    vals = [test_c_max_force[k] for k in labels]
    bar_colors = [COLORS[k] for k in labels]
    bars = ax.bar(labels, vals, color=bar_colors, width=0.55)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.6, f"{v} N", ha="center", va="bottom", fontweight="bold")
    ax.set_ylabel("Max Survived Disturbance Force (N, 0.15 s)")
    ax.set_title("Test C: Maximum Additive Disturbance Survived Without Falling")
    ax.set_ylim(0, max(vals + [30]) + 5)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    plt.xticks(rotation=15, ha="right")
    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "testC_max_disturbance.png"), dpi=180)
    plt.close(fig)

    print(f"\nSaved summary -> {csv_path}")
    print(f"Saved plots   -> testA_stability.png, testB_disturbance_12N.png, testC_max_disturbance.png")


if __name__ == "__main__":
    main()
