import os
import xacro

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    IncludeLaunchDescription,
    TimerAction,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node


def generate_launch_description():

    pkg_path = get_package_share_directory("brick_wall")

    # Wall xacro
    xacro_file = os.path.join(pkg_path, "urdf", "wall.xacro")
    robot_description_raw = xacro.process_file(xacro_file).toxml()

    # Gazebo model path
    husky_ws = os.path.expanduser("~/husky_ws/install")
    os.environ["GAZEBO_MODEL_PATH"] = (
        os.path.join(pkg_path, "..")
        + ":"
        + os.path.join(husky_ws, "husky_description", "share", "husky_description")
        + ":"
        + os.environ.get("GAZEBO_MODEL_PATH", "")
    )

    # Include Husky's OWN launch file — gets everything automatically!
    husky_gazebo_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory("husky_gazebo"),
                "launch",
                "gazebo.launch.py",
            )
        )
    )

    # Wall State Publisher (separate from Husky's robot_state_publisher)
    wall_state_publisher = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        name="wall_state_publisher",
        output="screen",
        parameters=[{"robot_description": robot_description_raw, "use_sim_time": True}],
        remappings=[("/robot_description", "/wall_description")],
    )

    # Spawn wall into Gazebo
    spawn_wall = Node(
        package="gazebo_ros",
        executable="spawn_entity.py",
        arguments=["-entity", "brick_wall", "-topic", "/wall_description"],
        output="screen",
    )

    return LaunchDescription(
        [
            husky_gazebo_launch,  # Launches Gazebo + Husky with ALL topics/controllers
            wall_state_publisher,  # Publishes wall URDF
            TimerAction(
                period=8.0, actions=[spawn_wall]
            ),  # Spawns wall after Gazebo is ready
        ]
    )
