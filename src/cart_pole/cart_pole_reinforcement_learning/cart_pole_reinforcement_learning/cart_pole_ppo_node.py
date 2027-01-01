import os
import numpy as np
import rclpy
from stable_baselines3 import PPO
from std_msgs.msg import Float64

from cart_pole_reinforcement_learning.cart_pole_learning_control_node import CartPoleReinforcementLearning
from cart_pole_reinforcement_learning.cart_pole_ppo_env import CartPoleNonlinearEnv


def resolve_model_path(filename: str) -> str:
    env_dir = os.environ.get("CART_POLE_MODEL_DIR")
    if env_dir:
        return os.path.join(os.path.expanduser(env_dir), filename)
    here = os.path.abspath(__file__)
    for parent in [os.path.dirname(here)] + [
        os.path.abspath(os.path.join(os.path.dirname(here), *([".."] * i))) for i in range(1, 7)
    ]:
        candidate = os.path.join(parent, "models", filename)
        if os.path.exists(candidate):
            return candidate
    return os.path.expanduser(f"~/ros2_ws/models/{filename}")


DEFAULT_MODEL_PATH = resolve_model_path("ppo_cartpole.zip")


class CartPolePpoNode(CartPoleReinforcementLearning):
    """Train or evaluate a continuous-action SB3 PPO policy on the Gazebo cart-pole."""

    def __init__(self):
        super().__init__(node_name="cart_pole_ppo_node")
        self.declare_parameter("mode", "eval")
        self.declare_parameter("model_path", DEFAULT_MODEL_PATH)
        self.declare_parameter("timesteps", 80000)
        self.declare_parameter("max_force", 50.0)

        self.mode = self.get_parameter("mode").get_parameter_value().string_value
        self.model_path = self.get_parameter("model_path").get_parameter_value().string_value
        self.timesteps = self.get_parameter("timesteps").get_parameter_value().integer_value
        self.max_force = self.get_parameter("max_force").get_parameter_value().double_value

        if self.mode == "train":
            self._train_and_save()
            raise SystemExit(0)

        if not os.path.exists(self.model_path):
            self.get_logger().warn(f"Model not found at {self.model_path}; training automatically first...")
            self._train_and_save()

        self.ppo_model = PPO.load(self.model_path, device="cpu")
        self.timer = self.create_timer(timer_period_sec=0.02, callback=self.run)
        self.get_logger().info(f"PPO eval ready at 50 Hz using {self.model_path}")

    def _train_and_save(self):
        os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
        env = CartPoleNonlinearEnv(max_force=self.max_force, dt=0.02, max_steps=500)
        model = PPO(
            "MlpPolicy",
            env,
            learning_rate=3e-4,
            n_steps=2048,
            batch_size=64,
            n_epochs=10,
            gamma=0.99,
            gae_lambda=0.95,
            verbose=1,
            device="cpu",
        )
        self.get_logger().info(f"Training PPO for {self.timesteps} timesteps...")
        model.learn(total_timesteps=self.timesteps)
        model.save(self.model_path)
        self.get_logger().info(f"Saved trained PPO model to {self.model_path}")

    def run(self):
        if not self.is_simulation_ready():
            return
        if self.is_simulation_stopped():
            self.restart_learning_loop()
            self.get_logger().info("Pole hit limit; restarting simulation...")
            return

        obs = np.array(self.get_cart_observations(), dtype=np.float32)
        action, _ = self.ppo_model.predict(obs, deterministic=True)
        force = float(np.clip(action[0], -1.0, 1.0)) * self.max_force
        self.take_action(Float64(data=force))


def main(args=None):
    rclpy.init(args=args)
    try:
        node = CartPolePpoNode()
        rclpy.spin(node)
    except SystemExit:
        pass
    finally:
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
