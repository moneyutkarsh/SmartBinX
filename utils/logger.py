import logging
import os
import csv
from datetime import datetime

def get_logger(name="SmartWasteLogger"):
    """
    Creates and configures a standard text logger for console and file output.
    
    Args:
        name (str): The name of the logger.
        
    Returns:
        logging.Logger: Configured logger instance.
    """
    logger = logging.getLogger(name)
    
    # Avoid duplicate handlers if logger is imported multiple times
    if logger.handlers:
        return logger
        
    logger.setLevel(logging.DEBUG)
    
    # Formatter
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    # Console Handler
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(formatter)
    logger.addHandler(ch)
    
    # File Handler
    log_dir = os.path.join(os.path.dirname(__file__), '..', 'logs')
    os.makedirs(log_dir, exist_ok=True)
    fh = logging.FileHandler(os.path.join(log_dir, 'smart_waste.log'))
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(formatter)
    logger.addHandler(fh)
    
    return logger

class CSVLogger:
    """
    Handles logging detection events to a CSV file.
    """
    def __init__(self, file_path='logs/detections.csv'):
        """
        Initializes the CSVLogger.
        
        Args:
            file_path (str): Relative or absolute path to the CSV log file.
        """
        self.file_path = os.path.join(os.path.dirname(__file__), '..', file_path)
        
        # Ensure directory exists
        os.makedirs(os.path.dirname(self.file_path), exist_ok=True)
        
        # Create file with headers if it doesn't exist
        if not os.path.exists(self.file_path):
            with open(self.file_path, mode='w', newline='') as file:
                writer = csv.writer(file)
                writer.writerow(['timestamp', 'detected_class', 'confidence'])
                
    def log_detection(self, detected_class, confidence):
        """
        Logs a single detection event.
        
        Args:
            detected_class (str): The class of the detected waste.
            confidence (float): The confidence score of the detection.
        """
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        with open(self.file_path, mode='a', newline='') as file:
            writer = csv.writer(file)
            writer.writerow([timestamp, detected_class, f"{confidence:.2f}"])
