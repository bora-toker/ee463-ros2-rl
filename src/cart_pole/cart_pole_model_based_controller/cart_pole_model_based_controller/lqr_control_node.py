import control
import numpy as np
import rclpy

from cart_pole_model_based_controller.linear_approximation_control_node import LinearApproximationControlNode


class LqrControlNode(LinearApproximationControlNode):
    """LQR state-feedback controller for the inverted pendulum on a cart."""

    def __init__(self):
        super().__init__(node_name="lqr_control_node")
        state_matrix = self.get_state_matrix()
        input_matrix = self.get_input_matrix()

        q_matrix = np.diag([10.0, 100.0, 1.0, 10.0])
        r_matrix = np.array([[0.1]])
        k_lqr, _, _ = control.lqr(state_matrix, input_matrix, q_matrix, r_matrix)
        self.controller = np.asarray(k_lqr).reshape(1, -1)

        self.destroy_timer(self.timer)
        self.timer = self.create_timer(timer_period_sec=0.02, callback=self.run)
        self.get_logger().info(f"LQR controller ready at 50 Hz. Gain K={np.round(self.controller, 3)}")


def main(args=None):
    rclpy.init(args=args)
    rclpy.spin(LqrControlNode())
    rclpy.shutdown()


if __name__ == "__main__":
    main()
