# Disaster-Management-Bot
This bot uses a couple of sensors to gather data of the surroundings. It is specifically useful in disaster situations where it is dangerous to send humans. This bot uses a Raspberry pi pico WiFi model and is controlled by a HTTP API.

## Components used 
* Ultra sonic sensor x2
* BO Motor with wheels x2
* Castor wheel
* Oxygen sensor
* Carbon Monoxide sensor
* L298N Motor driver
* Raspberry Pi Pico WiFi Module
* Lithium ion batteries x3
* A couple of jumper wiers

  **Note : Ensure the WiFi network you are using is 2.4Ghz**

  ## Connections

  ### Pico W --> Battery --> Motor Driver

  * Battery (+) --> Motor Driver (+12V)
  * (out 1,out 2,out 3,out 4) Motor driver --> (+ and -) of each of the motors
  * (GND) Battery --> (GND) Motor driver
  * (Pin 38 - GND) Pico --> (GND) Motor driver
  * (+5 V) Motor driver --> (vsys) Pico
  * (in 1,in 2,in 3,in 4) Motor driver --> (pin 14 to 17 GPIO 10 to 13) Pico

  ### Ultrasonic sensor (Front)

  * (VCC) Ultrasonic --> (3V3 Pin 36) Pico
  * (GND) Ultrasonic --> (Any GND Pin) Pico
  * (Trig) Ultrasonic --> (GPIO 17 - Pin 22) Pico
  * (Echo) Ultrasonic --> (GPIO 16 - Pin 21) Pico 

  ### Ultrasonic Sensor (Back)
  
  * (VCC) Ultrasonic --> (3V3 Pin 36) Pico
  * (GND) Ultrasonic --> (Any GND Pin) Pico
  * (Trig) Ultrasonic --> (GPIO 18 - Pin 24) Pico
  * (Echo) Ultrasonic --> (GPIO 19 - Pin 25) Pico 

  ### Carbon Monoxide (CO) Sensor:
  
  * (VCC) CO Sensor --> (VBUS Pin 40 ) Pico
  * (GND) CO Sensor --> (Any GND Pin) Pico
  * (D0) CO Sensor --> (GPIO 26 - Pin 31) Pico

  ### Oxygen Sensor :
  * (VCC) Oxygen Sensor --> (3V3 OUT - Pin 36) Pico
  * (GND) Oxygen Sensor --> (Any GND Pin) Pico
  * (SDA) Oxygen Sensor --> (GPIO 14 - Pin 19) Pico
  * (SCL) Oxygen Sensor --> (GPIO 15 - Pin 20) Pico

  ### Gyroscope :
  * (VCC) Gyroscope --> (3V3 OUT - Pin 36) Pico
  * (GND) Gyroscope --> (Any GND Pin) Pico
  * (SDA) Gyroscope --> (GPIO 0 - Pin 1) Pico
  * (SCL) Gyroscope --> (GPIO 1 - Pin 2) Pico


  # Images of the bot

  ![bot_1](https://github.com/user-attachments/assets/bbe6c6c0-8e4d-496f-9c98-6865f096dec7)
  <img width="729" height="510" alt="bot_2" src="https://github.com/user-attachments/assets/ff2836c0-a485-411d-af9b-b2e84662bf98" />




  

  





