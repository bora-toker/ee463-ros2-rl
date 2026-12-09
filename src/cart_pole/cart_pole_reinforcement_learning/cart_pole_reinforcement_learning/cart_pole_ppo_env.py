import gymnasium as gym
from gymnasium import spaces
import numpy as np


class CartPoleNonlinearEnv(gym.Env):
    """Nonlinear Euler-Lagrange cart-pole environment matching cart_pole.urdf.xacro."""

    metadata = {"render_modes": []}

    def __init__(self, max_force: float = 50.0, dt: float = 0.02, max_steps: int = 500):
        super().__init__()
        self.m_c = 1.006
        self.m_p = 0.455
        self.l = 0.435057
        self.i_p = 0.044096
        self.g = 9.81
        self.damping = 0.05
        self.max_force = max_force
        self.dt = dt
        self.max_steps = max_steps

        self.x_limit = 0.50
        self.theta_limit = 0.80

        high = np.array([1.0, 1.5, 5.0, 10.0], dtype=np.float32)
        self.observation_space = spaces.Box(-high, high, dtype=np.float32)
        self.action_space = spaces.Box(low=-1.0, high=1.0, shape=(1,), dtype=np.float32)

        self.state = np.zeros(4, dtype=np.float64)
        self.steps = 0

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        self.state = self.np_random.uniform(
            low=[-0.25, -0.35, -0.50, -0.80],
            high=[0.25, 0.35, 0.50, 0.80],
        ).astype(np.float64)
        self.steps = 0
        self.dist_steps_left = 0
        self.dist_force = 0.0
        return self.state.astype(np.float32), {}

    def _dynamics(self, state: np.ndarray, force: float) -> np.ndarray:
        _, theta, x_dot, theta_dot = state
        cos_t = np.cos(theta)
        sin_t = np.sin(theta)

        m_total = self.m_c + self.m_p
        ml = self.m_p * self.l
        inertia_eff = self.i_p + self.m_p * (self.l ** 2)

        det = m_total * inertia_eff - (ml * cos_t) ** 2
        rhs_1 = force - self.damping * x_dot + ml * sin_t * (theta_dot ** 2)
        rhs_2 = self.m_p * self.g * self.l * sin_t

        x_ddot = (inertia_eff * rhs_1 - ml * cos_t * rhs_2) / det
        theta_ddot = (-ml * cos_t * rhs_1 + m_total * rhs_2) / det
        return np.array([x_dot, theta_dot, x_ddot, theta_ddot], dtype=np.float64)

    def step(self, action):
        if getattr(self, "dist_steps_left", 0) <= 0 and self.np_random.random() < 0.015:
            self.dist_force = float(self.np_random.choice([-1.0, 1.0]) * self.np_random.uniform(8.0, 18.0))
            self.dist_steps_left = int(self.np_random.integers(5, 10))

        ext_force = 0.0
        if getattr(self, "dist_steps_left", 0) > 0:
            ext_force = self.dist_force
            self.dist_steps_left -= 1

        force = float(np.clip(action[0], -1.0, 1.0)) * self.max_force + ext_force
        # 4th-order Runge-Kutta integration for numerical accuracy
        substeps = 4
        h = self.dt / substeps
        s = self.state
        for _ in range(substeps):
            k1 = self._dynamics(s, force)
            k2 = self._dynamics(s + 0.5 * h * k1, force)
            k3 = self._dynamics(s + 0.5 * h * k2, force)
            k4 = self._dynamics(s + h * k3, force)
            s = s + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
        self.state = s
        self.steps += 1

        x, theta, x_dot, theta_dot = self.state
        terminated = bool(abs(x) > self.x_limit or abs(theta) > self.theta_limit)
        truncated = bool(self.steps >= self.max_steps)

        if terminated:
            reward = -10.0
        else:
            reward = (
                1.0
                - 2.0 * (theta ** 2)
                - 0.5 * (x ** 2)
                - 0.05 * (x_dot ** 2)
                - 0.05 * (theta_dot ** 2)
                - 0.01 * (float(action[0]) ** 2)
            )

        return self.state.astype(np.float32), float(reward), terminated, truncated, {}
