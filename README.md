# AI Smart Waste Segregation & Monitoring System

A complete Artificial Intelligence-powered system to detect, segregate, and monitor waste levels in real-time. Built with YOLO for object detection, Streamlit for the dashboard, and Arduino for hardware control.

## Project Structure
- `dashboard/app.py`: The main Streamlit web application.
- `detection/detect.py`: YOLO-based detection module with strict cooldowns, confidence filtering, and CSV logging.
- `utils/`: Core helper utilities (Prediction, Serial Handler, Logger).
- `hardware/`: Arduino sketch (`servo_control.ino`) for sorting mechanisms.
- `config.yaml`: Centralized configuration file.

## Setup
1. **Hardware Preparation**: 
   - Upload `hardware/servo_control.ino` to your Arduino.
   - Connect your Camera and note its index (usually `0`).
   - Determine the Arduino's COM port (e.g., `COM3` on Windows, `/dev/ttyUSB0` on Linux).
2. **Update Configuration**:
   - Open `config.yaml` and update the `com_port` and `camera_index` according to your specific setup.
3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
4. **Model weights**:
   - Ensure you have a trained YOLO model file named `best.pt` in the project root. If you don't have one, you can rename `yolov8n.pt` to `best.pt` to test the fallback COCO mappings.

## Training a Custom Model (Optional)
If you want to train your own `best.pt` model for specific waste categories:
1. Gather a dataset of your specific waste items and format it for YOLO (e.g., using Roboflow).
2. Run YOLO training CLI:
   ```bash
   yolo task=detect mode=train model=yolov8n.pt data=dataset.yaml epochs=50 imgsz=640
   ```
3. Copy the resulting `runs/detect/train/weights/best.pt` to the root folder of this project.

## Running the Dashboard & Detection System
The core detection logic and UI are tightly integrated to provide real-time metrics.

1. Start the Streamlit application:
   ```bash
   streamlit run dashboard/app.py
   ```
2. Open the web URL provided in the terminal (usually `http://localhost:8501`).
3. Click **Start System** in the sidebar to initiate the camera, start sending sorting signals to the Arduino, and begin logging valid detections to the `logs/detections.csv` file.

## Features
- Clean OOP Architecture.
- Zero hardcoded values (all configurations handled via `config.yaml`).
- Strict 2-second cooldown on consecutive physical routing commands.
- Configurable confidence thresholds.
- Live Real-time analytics dashboard with CSV metric binding.
- Advanced prediction capabilities utilizing Linear Regression for fill-levels.
- Auto-reconnect capabilities for hardware dropping.
