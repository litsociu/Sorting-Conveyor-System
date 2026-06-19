#include <Arduino.h>
#include <ESP32Servo.h>

// ================= PIN CONFIG =================
const int SERVO_PIN = 18;

// L298N dieu khien xi lanh
const int ACT_IN1 = 19;
const int ACT_IN2 = 21;

// ================= SERVO CONFIG =================
const int SERVO_OPEN_ANGLE  = 0;
const int SERVO_BLOCK_ANGLE = 90;

// ================= TIME CONFIG =================
// Sau khi quet QR SIDE, servo quay 90 deg ngay.
// Sau do doi 6 giay de hang di toi nga 3.
const unsigned long WAIT_TO_JUNCTION_MS = 6000;

// Xi lanh 200mm, toc do 90mm/s
// Thoi gian ly thuyet: 200 / 90 = 2.22s
// De du mot chut nen dung 2.6s
const unsigned long PUSH_OUT_MS  = 2600;
const unsigned long PUSH_BACK_MS = 2600;

// Dung ngan giua cac pha xi lanh
const unsigned long ACTUATOR_STOP_GAP_MS = 300;

// Tong thoi gian toi thieu servo giu 90 deg
// Tinh tu luc servo quay 90 deg den luc servo ve 0 deg
const unsigned long TOTAL_SERVO_HOLD_MS = 13000;

Servo barrierServo;
bool systemBusy = false;

// ================= FUNCTION DECLARATION =================
void readSerialCommand();

void handleStraight();
void handleSide();

void barrierOpen();
void barrierBlock();

void actuatorExtend();
void actuatorRetract();
void actuatorStop();

void setup() {
  Serial.begin(9600);
  delay(1000);

  // Servo setup
  barrierServo.setPeriodHertz(50);
  barrierServo.attach(SERVO_PIN, 500, 2400);
  barrierOpen();

  // L298N setup
  pinMode(ACT_IN1, OUTPUT);
  pinMode(ACT_IN2, OUTPUT);
  actuatorStop();

  Serial.println();
  Serial.println("=================================");
  Serial.println("ESP32 QR SORTING SYSTEM READY");
  Serial.println("Logic:");
  Serial.println("STRAIGHT -> Servo 0 deg, actuator stop");
  Serial.println("SIDE -> Servo 90 deg, wait 6s, actuator extend/retract, then servo 0 deg");
  Serial.println("Commands:");
  Serial.println("CMD:STRAIGHT or STRAIGHT");
  Serial.println("CMD:SIDE or SIDE");
  Serial.println("=================================");
}

void loop() {
  readSerialCommand();
}

// ================= SERIAL COMMAND =================

void readSerialCommand() {
  if (Serial.available()) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();

    Serial.print("Received command: ");
    Serial.println(cmd);

    if (systemBusy) {
      Serial.println("BUSY: System is running, command ignored");
      Serial.println("---------------------------------");
      return;
    }

    if (cmd == "CMD:STRAIGHT" || cmd == "STRAIGHT") {
      handleStraight();
    }
    else if (cmd == "CMD:SIDE" || cmd == "SIDE") {
      handleSide();
    }
    else {
      Serial.println("ERROR: Unknown command");
    }

    Serial.println("---------------------------------");
  }
}

// ================= MAIN LOGIC =================

void handleStraight() {
  Serial.println("ACTION: STRAIGHT");

  // Hang loai 1 di thang:
  // Servo mo, xi lanh dung
  barrierOpen();
  actuatorStop();

  Serial.println("Servo OPEN 0 deg");
  Serial.println("Actuator STOP");
  Serial.println("DONE: STRAIGHT");
}

void handleSide() {
  systemBusy = true;

  Serial.println("ACTION: SIDE SORT START");

  // Luu thoi diem servo bat dau giu 90 deg
  unsigned long servoBlockStart = millis();

  // 1. Servo quay 90 deg ngay sau khi nhan lenh SIDE
  Serial.println("Step 1: Servo BLOCK 90 deg immediately after QR SIDE");
  barrierBlock();

  // 2. Doi 6 giay de hang di toi nga 3
  Serial.println("Step 2: Wait 6 seconds for box to reach junction");
  delay(WAIT_TO_JUNCTION_MS);

  // 3. Xi lanh day ra, servo van giu 90 deg
  Serial.println("Step 3: Actuator EXTEND while servo still at 90 deg");
  actuatorExtend();
  delay(PUSH_OUT_MS);

  // 4. Dung xi lanh ngan
  Serial.println("Step 4: Actuator STOP after extend");
  actuatorStop();
  delay(ACTUATOR_STOP_GAP_MS);

  // 5. Xi lanh thu ve, servo van giu 90 deg
  Serial.println("Step 5: Actuator RETRACT while servo still at 90 deg");
  actuatorRetract();
  delay(PUSH_BACK_MS);

  // 6. Dung xi lanh hoan toan
  Serial.println("Step 6: Actuator STOP after retract");
  actuatorStop();
  delay(ACTUATOR_STOP_GAP_MS);

  // 7. Neu tong thoi gian giu servo chua du 13 giay thi doi them
  unsigned long elapsed = millis() - servoBlockStart;

  if (elapsed < TOTAL_SERVO_HOLD_MS) {
    unsigned long remain = TOTAL_SERVO_HOLD_MS - elapsed;

    Serial.print("Step 7: Waiting extra time before servo open: ");
    Serial.print(remain);
    Serial.println(" ms");

    delay(remain);
  }

  // 8. Sau khi xi lanh da thu ve va du thoi gian, servo moi mo lai
  Serial.println("Step 8: Servo OPEN 0 deg after actuator returned");
  barrierOpen();
  delay(300);

  Serial.println("DONE: SIDE SORT");

  systemBusy = false;
}

// ================= SERVO FUNCTIONS =================

void barrierOpen() {
  barrierServo.write(SERVO_OPEN_ANGLE);
}

void barrierBlock() {
  barrierServo.write(SERVO_BLOCK_ANGLE);
}

// ================= ACTUATOR FUNCTIONS =================

void actuatorExtend() {
  digitalWrite(ACT_IN1, HIGH);
  digitalWrite(ACT_IN2, LOW);
}

void actuatorRetract() {
  digitalWrite(ACT_IN1, LOW);
  digitalWrite(ACT_IN2, HIGH);
}

void actuatorStop() {
  digitalWrite(ACT_IN1, LOW);
  digitalWrite(ACT_IN2, LOW);
}