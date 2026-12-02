#!/usr/bin/env python3
"""Nodo ROS2 que representa de forma simplificada el estado de los actuadores.

Copia las posiciones deseadas al estado publicado; no comunica con motores
o sensores reales ni simula la dinámica del mecanismo.
"""
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState

class NodoHardware(Node):
  """Recibe consignas articulares y publica el estado a una frecuencia nominal de 100 Hz."""
  def __init__(self):
    """Configura las comunicaciones y los ángulos iniciales de 0.1 rad."""
    super().__init__("nodo_hardware")
    # Publicador para mandar el estado de las juntas
    self.js_pub = self.create_publisher(
      JointState,"/joint_states",10
    )
    # Suscriptor para valores deseados
    self.j_goal_sub = self.create_subscription(
      JointState, "/joint_states_goals",
      self.goal_callback, 10
    )
    # Estado publicado: los nombres identifican las tres posiciones en radianes.
    self.js_state = JointState()
    self.js_state.name = ["shoulder_joint",
                          "arm_joint",
                          "forearm_joint"]
    self.js_state.position = [0.1, 0.1, 0.1]
    # Consigna inicial igual al estado inicial, antes de recibir una trayectoria.
    self.js_goal = JointState()
    self.js_goal.name = ["shoulder_joint",
                          "arm_joint",
                          "forearm_joint"]
    self.js_goal.position = [0.1, 0.1, 0.1]
    # Periodo de actualización de 0.01 s: frecuencia nominal 1/0.01 = 100 Hz.
    self.create_timer(0.01, self.hw_callback)

  # Callback posiciones deseadas
  def goal_callback(self, msg:JointState):
    """Almacena la última consigna recibida para la siguiente actualización."""
    # La consigna sólo se guarda; no se envía a dispositivos físicos.
    self.js_goal = msg
  # Actualización periódica del estado simplificado.
  def hw_callback(self):
    """Copia la consigna y publica posiciones articulares con tiempo actualizado.

    Supone posiciones en el orden declarado; no valida nombres ni límites.
    Los campos velocity y effort permanecen vacíos.
    """
    # Seguimiento ideal de la consigna: no hay lectura de sensores,
    # cálculo de fuerzas ni una ley de control para aproximarse al objetivo.
    self.js_state.position = self.js_goal.position
    # Actualizar mensaje
    self.js_state.header.stamp = self.get_clock().now().to_msg()
    # Publicación de estado actual
    self.js_pub.publish(self.js_state)


# setup.py registra main como punto de entrada del ejecutable robot_hardware.
def main():
  """Inicializa ROS2 y atiende suscripciones y temporizador con rclpy.spin()."""
  try:
    rclpy.init()
    nodo_hardware = NodoHardware()
    rclpy.spin(nodo_hardware)
    rclpy.shutdown()
  except KeyboardInterrupt as e:
    print(e)
