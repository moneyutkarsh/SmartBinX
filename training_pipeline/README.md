# AI Smart Waste - YOLOv8 Classification Training Pipeline

This folder contains a fully modular training pipeline to convert raw datasets, train a YOLOv8 classification model, evaluate metrics, and test inferences locally before deploying the weights back to the primary project dashboard.

## Prerequisites
We highly recommend running this within a virtual environment. Ensure you have installed the requirements specifically for training:
```bash
cd training_pipeline
pip install -r requirements.txt
```

## Step 1: Data Preparation
Your dataset needs to be split dynamically into an 80/20 train/validation ratio for YOLO. Run the splitting script, configuring your source directory (default is `D:\SmartBinX\original`).
```bash
python split_data.py --source D:\path\to\original
```
*This will create a `../dataset/` directory structured perfectly for training.*

## Step 2: Training
Execute the training loop. This script automatically downloads the `yolov8n-cls.pt` base model, connects it to your prepared `../dataset/`, and trains for **40 epochs** with an image size of 224x224 using GPU 0.
```bash
python train.py
```
*Best weights are saved to `runs/waste_cls/weights/best.pt`.*

## Step 3: Evaluation
To understand how well your newly trained model performs visually, run the evaluation script. This loads the best weights from your previous run and calculates the Top-1 / Top-5 Accuracy scores on your validation set.
```bash
python evaluate.py
```
*A detailed Confusion Matrix image and related metrics graphics will be saved to `runs/waste_eval/`.*

## Step 4: Individual Inference Testing
Pass an absolute or relative path to a single test image to ensure your model correctly identifies objects in the wild!
```bash
python predict.py --image path/to/sample/bottle.jpg
```
*This script will output the top predicted class string and its confidence percentage directly to the console.*

## Deployment
Once you are satisfied with your `best.pt` file located in `runs/waste_cls/weights/`, copy it backward into the root project directory (`D:\SmartBinX\smart_waste\`) and update `config.yaml` to utilize your custom classification weights inside the Streamlit Dashboard pipeline.
