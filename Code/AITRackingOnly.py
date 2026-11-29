import cv2
import math
import time
import mediapipe as mp
import serial
import pybullet as p
import pybullet_data
p.connect(p.GUI)
p.setAdditionalSearchPath(pybullet_data.getDataPath())
p.configureDebugVisualizer(p.COV_ENABLE_GUI, 0)
p.resetDebugVisualizerCamera(cameraDistance=1.2, cameraYaw=45, cameraPitch=-30, cameraTargetPosition=[0, 0, 0.3])

# Load a built-in multi-axis arm 
robot_id = p.loadURDF("kuka_iiwa/model.urdf", useFixedBase=True)
joint_map = [0, 1, 3, 5, 6]



# --- 1. SETUP SERIAL CONNECTION TO ARDUINO UNO ---
# Update 'COM3' to match your Arduino Uno port in Windows Device Manager
try:
    arduino = serial.Serial(port="COM3", baudrate=115200, timeout=0.1)
    time.sleep(2)  # Wait 2 seconds for Arduino serial reset
    print("Arduino Uno Connected Successfully!")
except Exception as e:
    print(f"Could not connect to Arduino Uno: {e}")
    arduino = None

# --- 2. MEDIAPIPE TASKS API SETUP ---
BaseOptions = mp.tasks.BaseOptions
HandLandmarker = mp.tasks.vision.HandLandmarker
HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions
VisionRunningMode = mp.tasks.vision.RunningMode

latest_result = None

def on_result(result, output_image: mp.Image, timestamp_ms: int):
    global latest_result
    latest_result = result

options = HandLandmarkerOptions(
    base_options=BaseOptions(model_asset_path="hand_landmarker.task"),
    running_mode=VisionRunningMode.LIVE_STREAM,
    num_hands=1,  # Set to 1 for focused single-hand tracking
    result_callback=on_result,
)

cap = cv2.VideoCapture(0)

# --- DEADBAND CONFIG & STATE ---
DEADBAND = 2  # Minimum degree change required per joint to update
old_angles = [90, 90, 90, 90, 90]  # [Base, Shoulder, Elbow, Wrist, Claw]

# --- 3. MAIN VISION & CONTROL LOOP ---
with HandLandmarker.create_from_options(options) as landmarker:
    print("Camera running... Press 'q' to quit.")

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        # Mirror preview horizontally
        frame = cv2.flip(frame, 1)
        h, w, _ = frame.shape

        # Convert color space for MediaPipe Tasks
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)

        frame_timestamp_ms = int(time.time() * 1000)
        landmarker.detect_async(mp_image, frame_timestamp_ms)

        # ------------------------------------------------------------------
        # PROCESS LATEST ASYNC DETECTION FRAME
        # ------------------------------------------------------------------
        if latest_result and latest_result.hand_landmarks:
            for hand_landmarks in latest_result.hand_landmarks:
                # Draw all 21 joint landmarks
                for lm in hand_landmarks:
                    cx, cy = int(lm.x * w), int(lm.y * h)
                    cv2.circle(frame, (cx, cy), 4, (0, 255, 0), -1)

                # --------------------------------------------------------------
                # 1. BASE YAW (Wrist Landmark 0 - Screen X mapping)
                # --------------------------------------------------------------
                wrist_lm = hand_landmarks[0]
                base_angle = int(wrist_lm.x * 180)

                # --------------------------------------------------------------
                # 2. SHOULDER PITCH (Wrist Landmark 0 - Screen Y height mapping)
                # --------------------------------------------------------------
                # Inverted: moving hand UP (lower Y ratio) raises the shoulder
                shoulder_angle = int((1.0 - wrist_lm.y) * 180)

                # --------------------------------------------------------------
                # 3. ELBOW PITCH (Distance between Wrist 0 & Middle MCP 9)
                # --------------------------------------------------------------
                middle_mcp = hand_landmarks[9]
                wx, wy = int(wrist_lm.x * w), int(wrist_lm.y * h)
                mx, my = int(middle_mcp.x * w), int(middle_mcp.y * h)
                hand_scale = math.hypot(mx - wx, my - wy)
                
                # Larger hand scale = hand closer to camera -> Extend elbow forward
                # Maps ~40px gap -> 30 deg | ~150px gap -> 150 deg
                raw_elbow = 30 + (hand_scale - 40) * (120 / (150 - 40))
                elbow_angle = int(raw_elbow)

                # --------------------------------------------------------------
                # 4. WRIST ROLL (Palm slope angle: Index MCP 5 to Pinky MCP 17)
                # --------------------------------------------------------------
                index_mcp = hand_landmarks[5]
                pinky_mcp = hand_landmarks[17]
                ix, iy = int(index_mcp.x * w), int(index_mcp.y * h)
                px, py = int(pinky_mcp.x * w), int(pinky_mcp.y * h)
                
                palm_angle_rad = math.atan2(py - iy, px - ix)
                palm_angle_deg = math.degrees(palm_angle_rad)
                # Map tilt (-60° to +60°) to continuous wrist speed/direction (0 to 180 deg)
                raw_wrist = 90 + (palm_angle_deg * (90 / 60))
                wrist_angle = int(raw_wrist)

                # --------------------------------------------------------------
                # 5. CLAW PINCH (Thumb Tip 4 to Index Tip 8 Distance)
                # --------------------------------------------------------------
                thumb_tip = hand_landmarks[4]
                index_tip = hand_landmarks[8]
                tx, ty = int(thumb_tip.x * w), int(thumb_tip.y * h)
                itx, ity = int(index_tip.x * w), int(index_tip.y * h)

                cv2.line(frame, (tx, ty), (itx, ity), (255, 0, 255), 2)
                pinch_distance = math.hypot(itx - tx, ity - ty)

                # ~20px gap -> 90 deg (Closed) | ~140px gap -> 180 deg (Open)
                raw_claw = 70 + (pinch_distance - 20) * (90 / (140 - 20))
                claw_angle = int(raw_claw)

                # --------------------------------------------------------------
                # SAFETY CLAMPING (Enforce mechanical limits)
                # --------------------------------------------------------------
                base_angle = max(0, min(180, base_angle))
                shoulder_angle = max(15, min(165, shoulder_angle))
                elbow_angle = max(15, min(165, elbow_angle))
                wrist_angle = max(0, min(180, wrist_angle))
                claw_angle = max(70, min(180, claw_angle))

                # --------------------------------------------------------------
                # DEADBAND FILTER (Only update joints that moved >= 2 deg)
                # --------------------------------------------------------------
                current_angles = [base_angle, shoulder_angle, elbow_angle, wrist_angle, claw_angle]
                packet_changed = False

                for i in range(5):
                    if abs(current_angles[i] - old_angles[i]) >= 2:
                        old_angles[i] = current_angles[i]
                        packet_changed = True

                for kuka_idx, servo_deg in zip(joint_map, current_angles):
                    rad = math.radians(servo_deg - 90)
                    p.resetJointState(robot_id, kuka_idx, rad)
                    p.stepSimulation()

                # --------------------------------------------------------------
                # TELEMETRY OVERLAY ON STREAM (Shows locked servo angles)
                # --------------------------------------------------------------
                cv2.putText(frame, f"Base (Yaw): {old_angles[0]} deg | Shoulder: {old_angles[1]} deg", 
                            (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 2)
                cv2.putText(frame, f"Elbow Pitch: {old_angles[2]} deg | Wrist Roll: {old_angles[3]}", 
                            (20, 55), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 2)
                cv2.putText(frame, f"Pinch: {int(pinch_distance)}px -> Claw: {old_angles[4]} deg", 
                            (20, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 0, 255), 2)

                # --------------------------------------------------------------
                # TRANSMIT 5-CHANNEL PACKET TO ARDUINO UNO
                # Packet format: "Base,Shoulder,Elbow,Wrist,Claw\n"
                # --------------------------------------------------------------
                if packet_changed and arduino and arduino.is_open:
                    data_packet = f"{old_angles[0]},{old_angles[1]},{old_angles[2]},{old_angles[3]},{old_angles[4]}\n"
                    arduino.write(data_packet.encode("utf-8"))

        cv2.imshow("Robotic Arm & Claw Vision Controller", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

# Clean up connections
if arduino and arduino.is_open:
    arduino.close()

cap.release()
cv2.destroyAllWindows()