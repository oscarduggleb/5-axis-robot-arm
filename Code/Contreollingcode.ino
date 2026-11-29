#include <Adafruit_PWMServoDriver.h>
#include <Wire.h>
#include <Servo.h>
Adafruit_PWMServoDriver pwm = Adafruit_PWMServoDriver();
#define SERVOMIN 150
#define SERVOMAX 600
#define SERVOFREQ 50

void setup() {
  Serial.begin(115200);          // Baud rate matching Python
  pwm.begin();
  pwm.setOscillatorFrequency(27000000);
  pwm.setPWMFreq(SERVOFREQ);
  delay(10);
  setServoAngle(0, 90);
      setServoAngle(1, 90);
      setServoAngle(2, 90);
      setServoAngle(3, wristAngle);
      setServoAngle(4, 90);
}
void setServoAngle(uint8_t channel, int angle) { // takes any chnnel
  int pulse = map(angle, 20, 160, SERVOMIN, SERVOMAX);
  pwm.setPWM(channel, 0, pulse);
}

void loop() {
  if (Serial.available() > 0) {
    // Read incoming packet: "Base,Wrist,Claw\n"
    String input = Serial.readStringUntil('\n');

    // Find the positions of BOTH commas
    int firstComma = input.indexOf(',');
    int secondComma = input.indexOf(',', firstComma + 1);
    int thirdComma = input.indexOf(',', secondComma + 1);
    int fourthComma = input.indexOf(',', thirdComma + 1);

    // Make sure all four commas exist before parsing
    if (firstComma != -1 && secondComma != -1 && thirdComma != -1 && fourthComma != -1) {
      String baseStr     = input.substring(0, firstComma);
      String shoulderStr = input.substring(firstComma + 1, secondComma);
      String elbowStr    = input.substring(secondComma + 1, thirdComma);
      String wristStr    = input.substring(thirdComma + 1, fourthComma);
      String clawStr     = input.substring(fourthComma + 1);

      // Convert text strings to integers
      int baseAngle     = baseStr.toInt();
      int shoulderAngle = shoulderStr.toInt();
      int elbowAngle    = elbowStr.toInt();
      int wristAngle    = wristStr.toInt();
      int grabAngle     = clawStr.toInt();

      setServoAngle(0, baseAngle);
      setServoAngle(1, shoulderAngle);
      setServoAngle(2, elbowAngle);
      setServoAngle(3, wristAngle);
      setServoAngle(4, grabAngle);
     
  
    }
  }
}
