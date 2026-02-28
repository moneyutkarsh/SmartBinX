import splitfolders
import os
import argparse

def split_dataset(input_folder, output_folder, val_ratio=0.2):
    """
    Splits the original dataset into YOLO-compatible train/val sets.
    
    Args:
        input_folder (str): Path to the original un-split dataset containing class folders.
        output_folder (str): Path where the split dataset will be saved.
        val_ratio (float): The ratio of images to allocate to the validation set.
    """
    print(f"Reading images from {input_folder}...")
    
    # Calculate train ratio
    train_ratio = 1.0 - val_ratio
    
    # Execute splitfolders
    # It will automatically detect subfolders as classes and split them maintaining ratios.
    splitfolders.ratio(
        input_folder, 
        output=output_folder, 
        seed=42, 
        ratio=(train_ratio, val_ratio), 
        group_prefix=None, # If set to 2 means that it will group files in 2 (image, label) if object detection. For cls, keep None.
        move=False # Set to True to physically move instead of copying
    )
    
    print(f"\n✅ Dataset successfully split recursively into: {output_folder}")
    print(f"Train/Val ratio: {train_ratio*100:.0f}% / {val_ratio*100:.0f}%")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Split image dataset into YOLOv8 classification structure.")
    parser.add_argument("--source", type=str, default=r"D:\SmartBinX\original", help="Path to original un-split dataset")
    parser.add_argument("--dest", type=str, default="dataset", help="Output directory path")
    args = parser.parse_args()

    # Determine absolute paths
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    source_path = os.path.join(base_dir, '..', 'original') if args.source == r"D:\SmartBinX\original" else args.source
    dest_path = os.path.join(base_dir, args.dest)

    split_dataset(source_path, dest_path)
