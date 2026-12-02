#!/usr/bin/env python3
"""Arranque del modelo visual, el cálculo de trayectorias y el hardware simplificado."""
from launch import LaunchDescription
from launch_ros.actions import Node
from ament_index_python import get_package_share_directory
from launch.substitutions import Command
from launch_ros.parameter_descriptions import ParameterValue

def generate_launch_description():
  """Devuelve las acciones de lanzamiento del modo de trayectorias.

  Localiza los recursos instalados, procesa robot_rrr.urdf con Xacro y
  configura RViz, robot_state_publisher y los dos nodos del proyecto.
  ROS2 ejecuta las acciones al procesar la LaunchDescription devuelta.
  """
  # Busca el directorio share del paquete instalado, sin fijar una ruta del equipo.
  description_path = get_package_share_directory(
    "robot_description"
  )
  # Selecciona el modelo básico y la configuración visual de RViz.
  # Este launch no selecciona automáticamente las variantes robot_rrr_2 o _3.
  urdf_path = description_path + "/urdf/robot_rrr.urdf"
  rviz_path = description_path + "/rviz/rviz.conf.rviz"
  # Command ejecuta Xacro al evaluarse durante el lanzamiento y obtiene el XML.
  urdf_xacro  = Command(["xacro ", urdf_path])
  # Entrega el XML como texto en el parámetro robot_description.
  urdf_param = {"robot_description": 
                ParameterValue(urdf_xacro, value_type=str)}
  
  # Nodos
  
  # RViz: la opción -d carga la configuración de vistas y visualizaciones.
  rviz_node = Node(
    package="rviz2",
    executable="rviz2",
    arguments=["-d", rviz_path]
  )
  # Publica la descripción del robot y calcula TF a partir del URDF
  # y de los mensajes de estado articular recibidos en /joint_states.
  robot_description_node = Node(
    package="robot_state_publisher",
    executable="robot_state_publisher",
    parameters=[urdf_param]
  )
  # Ejecutable registrado en setup.py: recibe objetivos y publica
  # las muestras articulares deseadas en /joint_states_goals.
  kinematics_node = Node(
    package="robot_kinematics",
    executable="trajectory_publisher"
  )
  # Ejecutable registrado en setup.py: reproduce las consignas
  # y publica /joint_states para el publicador de trayectorias y el modelo.
  hardware_node = Node(
    package="robot_hardware",
    executable="robot_hardware"
  )
  # Reúne las acciones. El orden de la lista no garantiza que un nodo
  # haya terminado de inicializarse antes de que arranque el siguiente.
  launch_description = LaunchDescription([
    rviz_node, robot_description_node, 
    kinematics_node, hardware_node
  ])
  return launch_description
