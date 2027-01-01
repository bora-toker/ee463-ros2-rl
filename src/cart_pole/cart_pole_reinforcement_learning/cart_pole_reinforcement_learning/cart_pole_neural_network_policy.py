import os
import rclpy
from cart_pole_reinforcement_learning.reinforcement_learning_node import ReinforcementLearningNode
import tensorflow as tf
import copy
import numpy as np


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


DEFAULT_PG_PATH = resolve_model_path("pg_cartpole.npz")


class CartPoleReinforcementNeuralNetworkPolicy(ReinforcementLearningNode):
    def __init__(self):
        super().__init__(
            name="cart_pole_neural_network_node",
            optimizer=tf.keras.optimizers.Nadam(learning_rate=1e-3),
            loss_function=tf.keras.losses.binary_crossentropy,
            model=self.create_model(),
        )
        self.declare_parameter("mode", "auto")
        self.declare_parameter("model_path", DEFAULT_PG_PATH)
        mode_param = self.get_parameter("mode").get_parameter_value().string_value
        self.model_path = self.get_parameter("model_path").get_parameter_value().string_value
        self.eval_mode = (mode_param == "eval") or (mode_param == "auto" and os.path.exists(self.model_path))
        if self.eval_mode and os.path.exists(self.model_path):
            self.model.build((None, 4))
            with np.load(self.model_path) as data:
                self.model.set_weights([data[k] for k in data.files])
            self.max_effort_command = 10.0
            self.get_logger().info(f"Loaded Policy Gradient weights from {self.model_path} (eval mode, ±10 N)")

        self.iteration = 0
        self.max_number_of_iterations = 100
        self.max_number_of_episodes_per_iteration = 20
        self.rewards = []
        self.gradients = []
        self.episode_rewards = []
        self.episode_gradients = []
        self.create_timer(0.05, self.run)

    def create_model(self):
        return tf.keras.Sequential(
            [
                tf.keras.layers.Dense(256, activation="elu"),
                tf.keras.layers.Dense(256, activation="elu"),
                tf.keras.layers.Dense(256, activation="elu"),
                tf.keras.layers.Dense(256, activation="elu"),
                tf.keras.layers.Dense(1, activation="sigmoid"),
            ]
        )

    def run_one_step(self):
        observations = np.array(copy.deepcopy(self.get_cart_observations()))
        with tf.GradientTape() as tape:
            left_proba = self.model(observations[np.newaxis])
            action = tf.random.uniform([1, 1]) > left_proba
            y_target = tf.constant([[1.0]]) - tf.cast(action, tf.float32)
            loss = tf.reduce_mean(self.loss_function(y_target, left_proba))

        self.gradients.append(tape.gradient(loss, self.model.trainable_variables))
        self.rewards.append(1.0)
        self.take_action(self.create_command(int(action)))
        self.step += self.reward

    def discount_rewards(self, rewards):
        discounted = np.array(rewards)
        for step in range(len(rewards) - 2, -1, -1):
            discounted[step] += discounted[step + 1] * self.discount_factor
        return discounted

    def discount_and_normalize_rewards(self):
        all_discounted_rewards = [self.discount_rewards(rewards) for rewards in self.episode_rewards]
        flat_rewards = np.concatenate(all_discounted_rewards)
        reward_mean = flat_rewards.mean()
        reward_std = flat_rewards.std()
        return [(discounted_rewards - reward_mean) / reward_std for discounted_rewards in all_discounted_rewards]

    def is_iteration_ended(self):
        return self.episode == self.max_number_of_episodes_per_iteration

    def clean_up_at_end_of_episode(self):
        self.episode_rewards.append(self.rewards)
        self.episode_gradients.append(self.gradients)
        self.rewards = []
        self.gradients = []

    def run(self):
        if not self.is_simulation_ready():
            return
        if self.eval_mode:
            if self.is_simulation_stopped():
                self.restart_learning_loop()
                return
            obs = np.array(copy.deepcopy(self.get_cart_observations()), dtype=np.float32)
            p_left = float(self.model(obs[np.newaxis], training=False)[0, 0])
            action = 0 if p_left > 0.5 else 1
            self.take_action(self.create_command(action))
            return
        elif self.iteration == self.max_number_of_iterations:
            os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
            np.savez(self.model_path, *[w.numpy() for w in self.model.weights])
            self.get_logger().info(f"Saved Policy Gradient weights to {self.model_path}")
            quit()

        self.advance_episode_when_finished(self.clean_up_at_end_of_episode)
        self.advance_iteration_when_finished()
        self.run_one_step()

    def advance_iteration_when_finished(self):
        if self.is_iteration_ended():
            self.get_logger().info(
                f"Ended {self.iteration} iteration with max final {max([sum(rewards) for rewards in self.episode_rewards])}"
            )
            self.apply_gradients()
            self.episode_gradients = []
            self.episode_rewards = []
            self.episode = 0
            self.iteration += 1

    def apply_gradients(self):
        all_final_rewards = self.discount_and_normalize_rewards()
        all_mean_grads = self.calculate_mean_grads(all_final_rewards)
        self.optimizer.apply_gradients(zip(all_mean_grads, self.model.trainable_variables))

    def calculate_mean_grads(self, all_final_rewards):
        all_mean_grads = []
        for var_index in range(len(self.model.trainable_variables)):
            mean_grads = tf.reduce_mean(
                [
                    final_reward * self.episode_gradients[episode_index][step][var_index]
                    for episode_index, final_rewards in enumerate(all_final_rewards)
                    for step, final_reward in enumerate(final_rewards)
                ],
                axis=0,
            )
            all_mean_grads.append(mean_grads)
        return all_mean_grads


def main(args=None):
    rclpy.init(args=args)
    rclpy.spin(CartPoleReinforcementNeuralNetworkPolicy())
    rclpy.shutdown()


if __name__ == "__main__":
    main()
