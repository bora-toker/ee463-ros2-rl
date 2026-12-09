#include <gz/msgs/boolean.pb.h>
#include <gz/msgs/entity.pb.h>
#include <gz/msgs/entity_factory.pb.h>
#include <chrono>
#include <gz/transport/Node.hh>
#include <rclcpp/rclcpp.hpp>
#include <std_msgs/msg/string.hpp>
#include <std_srvs/srv/empty.hpp>
#include <thread>

class SimulationControlNode : public rclcpp::Node
{
public:
  SimulationControlNode(const rclcpp::NodeOptions& options) : rclcpp::Node("simulation_control_node", options)
  {
    description_sub_ = create_subscription<std_msgs::msg::String>(
      "robot_description", rclcpp::QoS(1).transient_local(),
      [this](const std_msgs::msg::String::SharedPtr msg)
      {
        robot_description_ = msg->data;
        RCLCPP_INFO_ONCE(this->get_logger(), "Acquired robot_description (%zu bytes).", robot_description_.size());
      });

    server_ = create_service<std_srvs::srv::Empty>(
      "restart_sim_service",
      [&](std_srvs::srv::Empty::Request::SharedPtr, std_srvs::srv::Empty::Response::SharedPtr)
      {
        if (robot_description_.empty())
        {
          RCLCPP_WARN(this->get_logger(), "robot_description not received yet; skipping restart.");
          return;
        }
        execute_gazebo_request(build_remove_request(), service_remove_);
        robot_name_ = std::string("cart_pole") + std::to_string(++counter_);
        execute_gazebo_request(build_create_request(), service_create_);
        std::this_thread::sleep_for(std::chrono::milliseconds(500));
      });
  }

  gz::msgs::Entity build_remove_request() const
  {
    gz::msgs::Entity robot_remove_request;
    robot_remove_request.set_name(robot_name_);
    robot_remove_request.set_type(gz::msgs::Entity_Type_MODEL);

    return robot_remove_request;
  }

  gz::msgs::EntityFactory build_create_request() const
  {
    gz::msgs::EntityFactory robot_spawn_request;
    robot_spawn_request.set_sdf(robot_description_);
    robot_spawn_request.set_name(robot_name_);

    return robot_spawn_request;
  }

  template <typename T>
  void execute_gazebo_request(T request, const std::string& service_name)
  {
    gz::msgs::Boolean response;
    bool result;
    const unsigned int timeout{5000};
    while (rclcpp::ok() and not node_.Request(service_name, request, timeout, response, result))
    {
      RCLCPP_WARN(this->get_logger(), "Waiting for service [%s] to become available ...", service_name.c_str());
    }
  }

  gz::transport::Node node_{};
  int counter_{};
  std::string robot_name_{"cart_pole"};
  std::string robot_description_{};
  const std::string service_create_{"/world/empty/create"};
  const std::string service_remove_{"/world/empty/remove"};
  rclcpp::Subscription<std_msgs::msg::String>::SharedPtr description_sub_;
  rclcpp::Service<std_srvs::srv::Empty>::SharedPtr server_;
};

#include "rclcpp_components/register_node_macro.hpp"
RCLCPP_COMPONENTS_REGISTER_NODE(SimulationControlNode)
