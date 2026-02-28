import os
import argparse
from ultralytics import YOLO

def predict_image(image_path):
    """
    Loads the trained model and performs inference on a single test image.
    Outputs the top predicted class and its confidence.
    
    Args:
        image_path (str): The absolute or relative path to the test image.
    """
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Test image not found at {image_path}")

    # Define paths
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    best_weights = os.path.join(base_dir, "training_pipeline", "runs", "waste_cls", "weights", "best.pt")
    
    if not os.path.exists(best_weights):
        raise FileNotFoundError(f"Trained model not found at {best_weights}. Please run train.py first.")

    print(f"Loading best model from {best_weights}...")
    model = YOLO(best_weights)

    print(f"Running inference on {image_path}...")
    results = model(image_path)[0] # Run inference, get the first list element
    
    # Extract prediction data
    # In cls mode, `results.probs.top1` contains the index of highest probability class
    top1_index = results.probs.top1
    top1_confidence = float(results.probs.top1conf)
    
    # Map index back to class name
    class_name = model.names[top1_index]
    
    print("\n--- Prediction Results ---")
    print(f"Predicted Class: '{class_name.upper()}'")
    print(f"Confidence:      {top1_confidence*100:.2f} %")
    
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Test inference on a single image.")
    parser.add_argument("--image", type=str, required=True, help="Path to the image you want to classify")
    args = parser.parse_args()

    predict_image(args.image)
