/*
  Smart Waste Segregation & Monitoring System
  Hardware Controller (Arduino)

  This script handles:
  1. Serial communication with the Python backend.
  2. Controlling a servo motor to sort waste into 4 categories 
     (Plastic, Paper, Metal, Organic) based on incoming signals ('1', '2', '3', '4').
  3. Reading an Ultrasonic Sensor to calculate the bin fill percentage and
     sending it back to the backend.
*/

#include <Servo.h>

// Pins Configuration
const int SERVO_PIN = 9;
const int TRIG_PIN = 10;
const int ECHO_PIN = 11;

// Bin Dimensions (in cm)
// Adjust these based on your actual bin size for accurate percentage
const float BIN_DEPTH = 30.0; // Distance from sensor to bottom of empty bin
const float SENSOR_OFFSET = 2.0; // Margin to prevent 100% reading from touching sensor

Servo sortingServo;

unsigned long lastUltrasonicTime = 0;
const unsigned long ULTRASONIC_INTERVAL = 2000; // Read every 2 seconds

void setup() {
  Serial.begin(9600);
  
  // Setup Servo
  sortingServo.attach(SERVO_PIN);
  sortingServo.write(90); // Default middle position
  
  // Setup Ultrasonic Sensor
  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);
}

void loop() {
  // 1. Handle incoming Serial Commands for Sorting
  if (Serial.available() > 0) {
    char command = Serial.read();
    
    // Ignore newlines and carriage returns
    if (command == '\n' || command == '\r') {
      return;
    }
    
    // Rotate servo based on command from Python
    // '1' = Plastic
    // '2' = Paper
    // '3' = Metal
    // '4' = Organic
    switch (command) {
      case '1':
        sortingServo.write(0);
        delay(1000); // Give time to drop
        break;
      case '2':
        sortingServo.write(60);
        delay(1000);
        break;
      case '3':
        sortingServo.write(120);
        delay(1000);
        break;
      case '4':
        sortingServo.write(180);
        delay(1000);
        break;
      default:
        // Unknown command, ignore
        break;
    }
    
    // Return to default position (optional, depending on mechanical design)
    // sortingServo.write(90); 
  }

  // 2. Periodically read Ultrasonic Sensor and send fill percentage
  unsigned long currentMillis = millis();
  if (currentMillis - lastUltrasonicTime >= ULTRASONIC_INTERVAL) {
    lastUltrasonicTime = currentMillis;
    
    long distance = getDistanceCM();
    
    // Calculate percentage
    // 0% full = distance is BIN_DEPTH
    // 100% full = distance is SENSOR_OFFSET
    int percentage = 0;
    
    if (distance >= BIN_DEPTH) {
      percentage = 0;
    } else if (distance <= SENSOR_OFFSET) {
      percentage = 100;
    } else {
      // Map the distance to a percentage
      float fillAmount = BIN_DEPTH - distance;
      float totalCapacity = BIN_DEPTH - SENSOR_OFFSET;
      percentage = (int)((fillAmount / totalCapacity) * 100.0);
    }
    
    // Send to Python over Serial
    Serial.print("FILL:");
    Serial.print(percentage);
    Serial.println("%");
  }
}

long getDistanceCM() {
  // Clear the trigPin
  digitalWrite(TRIG_PIN, LOW);
  delayMicroseconds(2);
  
  // Sets the trigPin on HIGH state for 10 micro seconds
  digitalWrite(TRIG_PIN, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);
  
  // Reads the echoPin, returns the sound wave travel time in microseconds
  long duration = pulseIn(ECHO_PIN, HIGH);
  
  // Calculate the distance
  // Speed of sound = 343 m/s = 0.0343 cm/us
  long distance = duration * 0.034 / 2;
  
  return distance;
}
