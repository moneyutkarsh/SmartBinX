import os
from ultralytics import YOLO

def train_model():
    """
    Trains a YOLOv8 classification model on the split dataset.
    Requires the dataset to be structured in 'train' and 'val' folders.
    """
    # 1. Initialize YOLOv8 classification base model
    model = YOLO("yolov8n-cls.pt")
    
    # Define paths
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    dataset_path = os.path.join(base_dir, "dataset")
    
    if not os.path.exists(dataset_path):
        raise FileNotFoundError(f"Dataset directory not found at {dataset_path}. Please run split_data.py first.")

    import torch
    device = "0" if torch.cuda.is_available() else "cpu"
    print(f"Starting Training Pipeline on {dataset_path} (Using Device: {device})...")
    
    # 2. Train the model
    # Note: Ultralytics classification requires the absolute path to the dataset base directory.
    # It automatically looks for 'train' and 'val' folders inside.
    results = model.train(
        data=dataset_path, 
        epochs=40,
        imgsz=224, 
        device=device,    # Automatically use GPU if available, else CPU
        project="runs",   # Save runs inside the training_pipeline folder
        name="waste_cls",
        exist_ok=True     # Overwrite previous runs with the same name if needed
    )
    
    print("\nTraining complete! Results saved to 'runs/waste_cls'.")
    print("The best weights are located at 'runs/waste_cls/weights/best.pt'.")

if __name__ == "__main__":
    train_model()
