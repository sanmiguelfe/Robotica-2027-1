#!/usr/bin/env python3
"""Nodo ROS2 que convierte objetivos de postura en muestras articulares.

Utiliza Robot para calcular la trayectoria y publica posiciones JointState.
El estado recibido se usa como condición inicial de cada nuevo recorrido.
"""
import rclpy
from rclpy.node import Node
from robot_kinematics.Kinematics import Robot
from geometry_msgs.msg import Twist, PointStamped
from sensor_msgs.msg import JointState

class PublicadorTrayectoria(Node):
  """Recibe objetivos y publica secuencialmente sus posiciones articulares."""
  def __init__(self):
    """Configura el modelo, las comunicaciones y el estado inicial del nodo."""
    super().__init__("nodo_publicador")
    # Instanciar robot
    self.robot = Robot()
    # Entradas de objetivos: Twist se reutiliza aquí para postura, no velocidad.
    # Los enteros 1 y 10 de las comunicaciones son profundidades de historial,
    # no frecuencias de publicación.
    self.sub_twist = self.create_subscription(Twist, 
                                              "/goals_twist",
                                              self.twist_callback,
                                              1)
    # Punto objetivo recibido desde RViz o desde la terminal.
    self.sub_ps = self.create_subscription(PointStamped, 
                                            "/clicked_point",
                                            self.ps_callback,
                                            1)
    # Publicador estado de las juntas deseado
    self.js_pub = self.create_publisher(JointState, 
                                        "/joint_states_goals",
                                        1)
    # Estado para iniciar la siguiente trayectoria. js_current se crea
    # al recibir el primer mensaje; debe estar disponible antes de un objetivo.
    self.js_sub = self.create_subscription(
      JointState,"/joint_states",
      self.js_callback, 10)

    # Variable de estado de movimiento
    self.is_moving = False
    # Mensaje de estado de las juntas
    self.joint_state_msg = JointState()
    self.joint_state_msg.name = ["shoulder_joint",
                                 "arm_joint",
                                 "forearm_joint"]
  # Callback de posición deseada como twist
  def twist_callback(self, msg:Twist):
    """Calcula una trayectoria usando linear.x, linear.z y angular.y como x, z, beta.

    En este proyecto esas entradas son postura (m, m, rad), aunque Twist
    representa velocidades por convención. Requiere un estado articular previo.
    Ignora el objetivo si is_moving está activo al procesar el mensaje.
    """
    if self.is_moving:
      return
    self.is_moving = True
    self.get_logger().info("Posición recibida: {}".format(str(msg.linear)))
    self.robot.def_tray(
      th_i=(self.js_current.position[0],
            self.js_current.position[1],
            self.js_current.position[2]), 
      xi_f=(msg.linear.x, 
            msg.linear.z, 
            msg.angular.y))
    self.get_logger().info("Posición final EF: {}".format
    (self.robot.xi_m[:, self.robot.muestras - 1]))

    self.get_logger().info("Posición final juntas: {}".format
    (self.robot.th_m[:, self.robot.muestras - 1]))
    # Las gráficas se abren antes de crear el temporizador.
    # plt.show() puede bloquear hasta que se cierren las ventanas.
    self.robot.imp_tray()
    self.robot.imp_junt()
    # Publicando trayectoria de las juntas
    self.current_pos = 0
    self.timer_pub = self.create_timer(self.robot.dt,self.timer_pub_callback)
  
  # Callback de posición deseada como PointStamped
  def ps_callback(self, msg:PointStamped):
    """Calcula una trayectoria hacia (point.x, point.z, 0), en m, m, rad.

    Usa orientación planar final cero; no utiliza point.y ni transforma
    el marco indicado en header. Requiere un estado articular previo.
    Ignora el objetivo si is_moving está activo al procesar el mensaje.
    """
    if self.is_moving:
      return
    self.is_moving = True
    self.get_logger().info("Posición recibida: {}".format(str(msg.point)))
    self.robot.def_tray(
      th_i=(self.js_current.position[0],
            self.js_current.position[1],
            self.js_current.position[2]), 
      xi_f=(msg.point.x, 
            msg.point.z, 
            0))
    self.get_logger().info("Posición final EF: {}".format
    (self.robot.xi_m[:, self.robot.muestras - 1]))

    self.get_logger().info("Posición final juntas: {}".format
    (self.robot.th_m[:, self.robot.muestras - 1]))
    # En esta entrada las gráficas están desactivadas.
    #self.robot.imp_tray()
    #self.robot.imp_junt()
    # Publicando trayectoria de las juntas
    self.current_pos = 0
    self.timer_pub = self.create_timer(self.robot.dt,self.timer_pub_callback)


  def timer_pub_callback(self):
    """Publica una muestra angular con marca de tiempo cada robot.dt segundos."""
    # Agregar marca de tiempo
    self.joint_state_msg.header.stamp = self.get_clock().now().to_msg()
    # Convierte las muestras de SymPy a float para el campo position de JointState.
    self.joint_state_msg.position = [
      float(self.robot.th_m[0, self.current_pos]),
      float(self.robot.th_m[1, self.current_pos]),
      float(self.robot.th_m[2, self.current_pos])]
    # Publicar
    self.js_pub.publish(self.joint_state_msg)
    # Incrementar posición actual
    self.current_pos += 1
    # Comportamiento original: el índice se incrementa antes de comprobarlo.
    # Se detiene tras publicar N-2; la muestra final N-1 no llega a enviarse.
    # Se conserva esta condición porque la tarea sólo agrega documentación.
    if self.current_pos == (self.robot.muestras - 1):
      self.is_moving = False
      self.timer_pub.destroy()
  
  def js_callback(self, msg:JointState):
    """Guarda el último estado recibido para iniciar la siguiente trayectoria.

    Los otros callbacks toman las tres primeras posiciones por índice:
    se presupone el orden shoulder_joint, arm_joint, forearm_joint.
    """
    # Guardar en una variable el estado actual de las juntas
    self.js_current = msg

def main():
  """Inicializa ROS2 y ejecuta los callbacks del nodo mediante rclpy.spin()."""
  try:
    rclpy.init()
    publicador = PublicadorTrayectoria()
    rclpy.spin(publicador)
    rclpy.shutdown()
  except KeyboardInterrupt as e:
    print(e) 
if __name__ == "__main__":
  main()
