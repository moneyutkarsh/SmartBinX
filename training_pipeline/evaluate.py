import os
from ultralytics import YOLO

def evaluate_model():
    """
    Evaluates the best trained model on the validation dataset.
    Prints accuracy metrics and generates a confusion matrix image.
    """
    # Define paths
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    best_weights = os.path.join(base_dir, "training_pipeline", "runs", "waste_cls", "weights", "best.pt")
    
    if not os.path.exists(best_weights):
        raise FileNotFoundError(f"Trained model not found at {best_weights}. Please run train.py first.")

    print(f"Loading best model from {best_weights}...")
    model = YOLO(best_weights)

    print("Evaluating model on validation set...")
    # metrics will automatically include Accuracy Top-1 and Top-5
    # project/name ensures the confusion matrix is saved explicitly
    metrics = model.val(
        project="runs",
        name="waste_eval",
        exist_ok=True
    )

    print("\n--- Evaluation Results ---")
    print(f"Top-1 Accuracy: {metrics.top1:.4f}")
    print(f"Top-5 Accuracy: {metrics.top5:.4f}")
    print("\nDetailed visualizations (including Confusion Matrix) have been saved to 'runs/waste_eval/'.")

if __name__ == "__main__":
    evaluate_model()
