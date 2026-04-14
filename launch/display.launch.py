import os
import xacro

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import ExecuteProcess, TimerAction, DeclareLaunchArgument
from launch.substitutions import Command, LaunchConfiguration
from launch.conditions import IfCondition, UnlessCondition
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():

    pkg_path = get_package_share_directory("brick_wall")

    # ✅ ARG (THIS WAS MISSING BEFORE)
    use_sim = LaunchConfiguration("use_sim")

    # ================= XACRO =================
    wall_xacro = os.path.join(pkg_path, "urdf", "wall.xacro")
    wall_description = xacro.process_file(wall_xacro).toxml()

    robot_xacro = os.path.join(pkg_path, "urdf", "four_wheel_robot.xacro")
    robot_description = ParameterValue(Command(["xacro ", robot_xacro]), value_type=str)

    # ================= GAZEBO =================
    gazebo = ExecuteProcess(
        cmd=[
            "gazebo",
            "--verbose",
            "-s",
            "libgazebo_ros_init.so",
            "-s",
            "libgazebo_ros_factory.so",
        ],
        condition=IfCondition(use_sim),
        output="screen",
    )

    # ================= STATE PUBLISHERS =================
    wall_state_publisher = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        name="wall_state_publisher",
        output="screen",
        parameters=[{"robot_description": wall_description, "use_sim_time": use_sim}],
        remappings=[("/robot_description", "/wall_description")],
    )

    robot_state_publisher = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        name="robot_state_publisher",
        output="screen",
        parameters=[
            {
                "robot_description": robot_description,
                "use_sim_time": use_sim,
            }
        ],
    )

    # ================= STATIC TF =================
    static_tf = Node(
        package="tf2_ros",
        executable="static_transform_publisher",
        arguments=["0", "0", "0", "0", "0", "0", "world", "odom"],
        parameters=[{"use_sim_time": use_sim}],
        output="screen",
    )

    # ================= SPAWN =================
    spawn_wall = Node(
        package="gazebo_ros",
        executable="spawn_entity.py",
        arguments=[
            "-entity",
            "brick_wall",
            "-topic",
            "/wall_description",
            "-z",
            "0.0",
        ],
        condition=IfCondition(use_sim),
        output="screen",
    )

    spawn_robot = Node(
        package="gazebo_ros",
        executable="spawn_entity.py",
        arguments=[
            "-topic",
            "robot_description",
            "-entity",
            "my_robot",
            "-x",
            "-40.0",
            "-y",
            "3.0",
            "-z",
            "0.00",
        ],
        condition=IfCondition(use_sim),
        output="screen",
    )

    # ================= CONTROLLERS =================
    joint_state_broadcaster = Node(
        package="controller_manager",
        executable="spawner",
        arguments=[
            "joint_state_broadcaster",
            "--controller-manager",
            "/controller_manager",
        ],
        parameters=[{"use_sim_time": True}],
        condition=IfCondition(use_sim),
        output="screen",
    )

    arm_controller = Node(
        package="controller_manager",
        executable="spawner",
        arguments=[
            "arm_controller",
            "--controller-manager",
            "/controller_manager",
        ],
        parameters=[{"use_sim_time": True}],
        condition=IfCondition(use_sim),
        output="screen",
    )

    # ================= RVIZ MODE =================
    joint_state_gui = Node(
        package="joint_state_publisher_gui",
        executable="joint_state_publisher_gui",
        condition=UnlessCondition(use_sim),
        output="screen",
    )

    rviz = Node(
        package="rviz2",
        executable="rviz2",
        name="rviz2",
        condition=UnlessCondition(use_sim),
        output="screen",
    )

    # ================= FINAL =================
    return LaunchDescription(
        [
            # ✅ ARGUMENT (VERY IMPORTANT)
            DeclareLaunchArgument(
                "use_sim",
                default_value="true",
                description="true = Gazebo, false = RViz",
            ),
            # CORE
            gazebo,
            wall_state_publisher,
            robot_state_publisher,
            static_tf,
            # RVIZ MODE
            joint_state_gui,
            TimerAction(period=3.0, actions=[rviz]),
            # GAZEBO MODE
            TimerAction(period=5.0, actions=[spawn_wall]),
            TimerAction(period=7.0, actions=[spawn_robot]),
            TimerAction(period=10.0, actions=[joint_state_broadcaster]),
            TimerAction(period=12.0, actions=[arm_controller]),
        ]
    )
