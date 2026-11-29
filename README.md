# 🤖 5-Axis AI Hand-Tracking Robotic Arm (V1)

> **Coming from MakerWorld?** Firstly, **HII!** Thank you for your interest in my project! All the `.stl` and `.3mf` files in this repo are identical to what's on MakerWorld—all you need to grab from here are the **code files**.
>
> **Found this straight on GitHub?** Also **HII!** Thank you for showing interest in my project! The `.stl` files are included as individual references and don't need to be touched unless you want to remix or modify parts (if you do, let me know—I'm genuinely curious what you change!). If you just want to print and forget, open the **`.3mf` file** with pre-configured plates and settings, or grab the build guide over on **[MakerWorld](INSERT_MAKERWORLD_LINK_HERE)**.

---

## 👋 What is this?

A 3D-printable 5-axis desktop robotic arm controlled in real time by your hand using a standard webcam, Python, and an Arduino Uno.

Instead of joysticks or a teach pendant, this setup uses **OpenCV** and **Google MediaPipe** to track your wrist position and thumb-index pinch in 3D space. It streams smoothed 5-channel angle packets over serial to an Arduino Uno + PCA9685 servo driver while simultaneously driving a live **PyBullet 3D simulation** on your screen (so you can test movements even without hardware plugged in).

### Features
* **5 Degrees of Freedom:** Base rotation, shoulder, elbow, bevel-geared wrist rotation, and a parallel-geared gripper claw.
* **Jedi-Style Webcam Control:** Tracks hand landmarks in real time and maps them straight to joint angles.
* **Live 3D Digital Twin:** Built-in PyBullet simulation window with a live webcam overlay and joint angle HUD.
* **Accessible Hardware:** Runs on standard SG90/MG90S micro servos, an Arduino Uno, and a PCA9685 16-channel PWM board.

---

## 📂 Repo Layout

* **`/Arduino`** — Firmware (`.ino`) for the Arduino Uno + PCA9685 servo driver.
* **`/Python`** — MediaPipe hand-tracking + PyBullet simulation & serial streamer script.
* **`/3MF`** — Ready-to-slice project file (just print and forget!).
* **`/STL`** — Individual part meshes for reference, custom plate layouts, or remixing.

---

## 🛠️ Hardware You'll Need

* **1x** Arduino Uno (or compatible)
* **1x** PCA9685 16-Channel PWM Servo Driver
* **5x** Micro Servos (SG90 or MG90S)
* **1x** External 5V–6V DC Power Supply *(connect to the PCA9685 `V+` terminal—do not power 5 servos off the Arduino 5V pin!)*
* **1x** Standard USB Webcam
* Jumper wires & M2/M3 screws

---

## 🚀 Quick Start

### 1. Flash the Arduino
1. Open the `.ino` sketch inside `/Arduino` in the Arduino IDE.
2. Install the **Adafruit PWM Servo Driver Library** via the Library Manager if you haven't already.
3. Select your board and COM port, then upload (runs at **115200 baud**).

### 2. Run the Python Hand-Tracker & Digital Twin
1. Install the required Python packages:
   ```bash
   pip install opencv-python mediapipe pyserial pybullet numpy
