import os
import random
from collections import deque
import numpy as np
import tensorflow as tf

from cart_pole_reinforcement_learning.cart_pole_ppo_env import CartPoleNonlinearEnv


REPO_MODELS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "models"))
MODEL_DIR = os.path.expanduser(os.environ.get("CART_POLE_MODEL_DIR", REPO_MODELS_DIR))
PG_PATH = os.path.join(MODEL_DIR, "pg_cartpole.npz")
DQN_PATH = os.path.join(MODEL_DIR, "dqn_cartpole.npz")
MAX_FORCE = 10.0
DT = 0.05


def save_weights_npz(model, path):
    np.savez(path, *[w.numpy() for w in model.weights])


def make_discrete_step(env, action: int):
    # action 0 -> +MAX_FORCE, action 1 -> -MAX_FORCE (matches ReinforcementLearningNode.create_command)
    act = np.array([1.0 if action == 0 else -1.0], dtype=np.float32)
    return env.step(act)


def train_policy_gradient():
    print("\n=== Training TensorFlow Policy Gradient (REINFORCE) ===")
    env = CartPoleNonlinearEnv(max_force=MAX_FORCE, dt=DT, max_steps=200)
    model = tf.keras.Sequential(
        [
            tf.keras.layers.Input(shape=(4,)),
            tf.keras.layers.Dense(256, activation="elu"),
            tf.keras.layers.Dense(256, activation="elu"),
            tf.keras.layers.Dense(256, activation="elu"),
            tf.keras.layers.Dense(256, activation="elu"),
            tf.keras.layers.Dense(1, activation="sigmoid"),
        ]
    )
    optimizer = tf.keras.optimizers.Nadam(learning_rate=3e-3)
    loss_fn = tf.keras.losses.binary_crossentropy
    gamma = 0.95

    best_mean = -1e9
    for it in range(45):
        ep_rewards, ep_grads = [], []
        for _ in range(15):
            obs, _ = env.reset()
            rewards, grads = [], []
            for _ in range(200):
                with tf.GradientTape() as tape:
                    p_left = model(obs[np.newaxis], training=True)
                    action = int((tf.random.uniform([1, 1]) > p_left).numpy()[0, 0])
                    y_target = tf.constant([[1.0 - action]], dtype=tf.float32)
                    loss = tf.reduce_mean(loss_fn(y_target, p_left))
                grads.append(tape.gradient(loss, model.trainable_variables))
                obs, _, term, trunc, _ = make_discrete_step(env, action)
                rewards.append(1.0)
                if term or trunc:
                    break
            ep_rewards.append(rewards)
            ep_grads.append(grads)

        # Discount & normalize
        all_disc = []
        for r in ep_rewards:
            d = np.array(r, dtype=np.float32)
            for i in range(len(d) - 2, -1, -1):
                d[i] += d[i + 1] * gamma
            all_disc.append(d)
        flat = np.concatenate(all_disc)
        mean_r, std_r = flat.mean(), flat.std() + 1e-8
        norm_r = [(d - mean_r) / std_r for d in all_disc]

        mean_grads = []
        for v_idx in range(len(model.trainable_variables)):
            g = tf.reduce_mean(
                [r * ep_grads[e][s][v_idx] for e, rs in enumerate(norm_r) for s, r in enumerate(rs)],
                axis=0,
            )
            mean_grads.append(g)
        optimizer.apply_gradients(zip(mean_grads, model.trainable_variables))

        mean_len = float(np.mean([len(r) for r in ep_rewards]))
        if mean_len >= best_mean:
            best_mean = mean_len
            save_weights_npz(model, PG_PATH)
        if (it + 1) % 10 == 0 or it == 0:
            print(f"  [PG] Iter {it+1:02d}/45 | Mean Episode Steps: {mean_len:.1f} (best {best_mean:.1f})")

    print(f"Saved Policy Gradient -> {PG_PATH}")


def train_dqn():
    print("\n=== Training TensorFlow DQN ===")
    env = CartPoleNonlinearEnv(max_force=MAX_FORCE, dt=DT, max_steps=200)
    model = tf.keras.Sequential(
        [
            tf.keras.layers.Input(shape=(4,)),
            tf.keras.layers.Dense(32, activation="elu"),
            tf.keras.layers.Dense(32, activation="elu"),
            tf.keras.layers.Dense(32, activation="elu"),
            tf.keras.layers.Dense(32, activation="elu"),
            tf.keras.layers.Dense(2),
        ]
    )
    target_model = tf.keras.models.clone_model(model)
    target_model.set_weights(model.get_weights())
    optimizer = tf.keras.optimizers.Nadam(learning_rate=1e-3)
    loss_fn = tf.keras.losses.Huber()
    replay = deque(maxlen=10000)
    gamma = 0.95
    batch_size = 64
    best_score = 0

    for ep in range(180):
        obs, _ = env.reset()
        eps = max(1.0 - ep / 130.0, 0.05)
        steps = 0
        for _ in range(200):
            if np.random.rand() < eps:
                action = np.random.randint(2)
            else:
                action = int(np.argmax(model(obs[np.newaxis], training=False).numpy()[0]))
            next_obs, r, term, trunc, _ = make_discrete_step(env, action)
            replay.append((obs, action, r, next_obs, float(term)))
            obs = next_obs
            steps += 1

            if len(replay) >= 256:
                batch = random.sample(replay, batch_size)
                s_b = np.array([b[0] for b in batch], dtype=np.float32)
                a_b = np.array([b[1] for b in batch], dtype=np.int32)
                r_b = np.array([b[2] for b in batch], dtype=np.float32)
                ns_b = np.array([b[3] for b in batch], dtype=np.float32)
                d_b = np.array([b[4] for b in batch], dtype=np.float32)

                next_q = np.max(target_model(ns_b, training=False).numpy(), axis=1)
                targets = r_b + (1.0 - d_b) * gamma * next_q
                mask = tf.one_hot(a_b, 2)
                with tf.GradientTape() as tape:
                    q_vals = tf.reduce_sum(model(s_b, training=True) * mask, axis=1)
                    loss = loss_fn(targets, q_vals)
                grads = tape.gradient(loss, model.trainable_variables)
                optimizer.apply_gradients(zip(grads, model.trainable_variables))

            if term or trunc:
                break

        if (ep + 1) % 10 == 0:
            target_model.set_weights(model.get_weights())
        if steps >= best_score:
            best_score = steps
            save_weights_npz(model, DQN_PATH)
        if (ep + 1) % 30 == 0 or ep == 0:
            print(f"  [DQN] Ep {ep+1:03d}/180 | Steps: {steps:3d} (best {best_score:3d}) | eps={eps:.2f}")

    print(f"Saved DQN -> {DQN_PATH}")


if __name__ == "__main__":
    os.makedirs(MODEL_DIR, exist_ok=True)
    train_policy_gradient()
    train_dqn()
