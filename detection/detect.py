import cv2
import time
from ultralytics import YOLO
from utils.logger import get_logger, CSVLogger

logger = get_logger("WasteDetector")

class WasteDetector:
    """
    Handles loading the YOLO model, processing video frames,
    detecting waste categories, and triggering hardware signals.
    """
    def __init__(self, config):
        """
        Initializes the WasteDetector with configuration parameters.

        Args:
            config (dict): Configuration dictionary loaded from config.yaml.
        """
        self.config = config['detection']
        model_path = self.config.get('model_path', 'best.pt')
        self.confidence_threshold = self.config.get('confidence_threshold', 0.3)
        self.signal_cooldown = self.config.get('cooldown_seconds', 2.0)
        
        logger.info(f"Loading YOLO model from {model_path}...")
        self.model = YOLO(model_path)
        
        # Initialize CSV Logger
        csv_path = self.config.get('csv_log_path', 'logs/detections.csv')
        self.csv_logger = CSVLogger(file_path=csv_path)
        
        # Mapping COCO dataset classes to our 4 categories.
        # This mapping serves as a fallback for standard weights,
        # but custom weights will use the classes natively.
        self.coco_to_waste = {
            'bottle': 'plastic', 'cup': 'plastic',
            'book': 'paper',
            'apple': 'organic', 'orange': 'organic', 'sandwich': 'organic',
            'hot dog': 'organic', 'pizza': 'organic', 'donut': 'organic',
            'cake': 'organic', 'banana': 'organic',
            'scissors': 'metal', 'fork': 'metal', 'knife': 'metal', 'spoon': 'metal'
        }
        
        self.waste_signals = {
            'plastic': '1',
            'paper': '2',
            'metal': '3',
            'organic': '4'
        }
        
        # Global cooldown to avoid rapid fire signals and massive CSV logs for the same item
        self.last_signal_time = 0

    def process_frame(self, frame, serial_handler):
        """
        Processes a single OpenCV frame for object detection.
        Draws bounding boxes, handles cooldowns, sends serial signals, and logs to CSV.

        Args:
            frame (numpy.ndarray): The current video frame.
            serial_handler (SerialHandler): The active serial handler instance.

        Returns:
            tuple: (Annotated frame with bounding boxes, internal dictionary of counts).
        """
        results = self.model(frame, verbose=False)[0]
        
        detected_counts = {
            'plastic': 0, 'paper': 0, 'metal': 0, 'organic': 0
        }
        
        primary_detected = None
        max_conf = 0.0
        
        for box in results.boxes:
            conf = float(box.conf[0])
            if conf < self.confidence_threshold:
                continue
                
            class_id = int(box.cls[0])
            coco_class_name = self.model.names[class_id]
            
            # If the model natively outputs our classes, use them directly
            if coco_class_name in self.waste_signals:
                waste_category = coco_class_name
            else:
                # Fallback to mapping
                waste_category = self.coco_to_waste.get(coco_class_name)
            
            if waste_category:
                detected_counts[waste_category] += 1
                
                # Draw bounding box
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                label = f"{waste_category.upper()} ({conf:.2f})"
                
                # Pick colors based on category
                colors = {
                    'plastic': (255, 0, 0),    # Blue
                    'paper': (255, 255, 0),    # Cyan/Yellow
                    'metal': (128, 128, 128),  # Gray
                    'organic': (0, 255, 0)     # Green
                }
                color = colors.get(waste_category, (0, 0, 255))
                
                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                cv2.putText(frame, label, (x1, max(y1-10, 0)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
                
                # Find the most confident detection to send the signal for
                if conf > max_conf:
                    max_conf = conf
                    primary_detected = waste_category

        # Signal Hardware and Log to CSV if cooldown has passed
        current_time = time.time()
        if primary_detected and (current_time - self.last_signal_time) > self.signal_cooldown:
            # 1. Log to CSV
            self.csv_logger.log_detection(primary_detected, max_conf)
            
            # 2. Send signal to Arduino
            signal = self.waste_signals.get(primary_detected)
            if signal and serial_handler:
                logger.info(f"Detecting {primary_detected} with {max_conf:.2f} conf. Sending signal '{signal}'")
                serial_handler.send_signal(signal)
            
            # 3. Reset cooldown timer
            self.last_signal_time = current_time

        return frame, detected_counts
