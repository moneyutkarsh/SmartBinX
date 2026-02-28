import numpy as np
from sklearn.linear_model import LinearRegression
from datetime import datetime
import pandas as pd
from utils.logger import get_logger

logger = get_logger("Prediction")

class FillLevelPredictor:
    """
    Predicts when the waste bin will be full (100% capacity) using simple Linear Regression
    based on historical fill level data over time.
    """
    def __init__(self):
        """Initializes the FillLevelPredictor with an empty history and a LinearRegression model."""
        self.history = []  # list of dicts: {'timestamp': float, 'fill_level': int}
        self.model = LinearRegression()
        
    def add_reading(self, fill_level):
        """
        Add a new fill level reading to the history buffer for predictions.
        
        Args:
            fill_level (int): The current bin fill percentage (0-100).
        """
        # Only record if the reading is significantly different from last, or enough time has passed
        now = datetime.now().timestamp()
        
        if not self.history:
            self.history.append({'timestamp': now, 'fill_level': fill_level})
        else:
            last_entry = self.history[-1]
            if last_entry['fill_level'] != fill_level or (now - last_entry['timestamp']) > 60:
                # If bin was emptied (fill level dropped significantly), reset history
                if fill_level < last_entry['fill_level'] - 10:
                    logger.info("Bin emptied detected. Resetting prediction history.")
                    self.history = [{'timestamp': now, 'fill_level': fill_level}]
                else:
                    self.history.append({'timestamp': now, 'fill_level': fill_level})
                    
        # Keep history manageable (e.g., last 1000 readings)
        if len(self.history) > 1000:
            self.history.pop(0)

    def predict_full_time(self):
        """
        Predicts the time when the bin will reach 100% capacity.
        
        Returns:
            tuple: (datetime object or None, status string message).
        """
        if len(self.history) < 2:
            return None, "Not enough data"
            
        df = pd.DataFrame(self.history)
        
        # Check if the fill level is actually increasing across the history we have
        if df['fill_level'].iloc[-1] <= df['fill_level'].iloc[0]:
            return None, "Fill level is not strictly increasing"
            
        # Prepare data for regression
        # X: timestamp (normalized by subtracting first timestamp to avoid large numbers)
        start_time = df['timestamp'].iloc[0]
        X = (df['timestamp'] - start_time).values.reshape(-1, 1)
        y = df['fill_level'].values
        
        # Fit model
        self.model.fit(X, y)
        
        # Ensure positive slope (it's getting fuller)
        if self.model.coef_[0] <= 0:
            return None, "Unpredictable (stable or decreasing slope)"
            
        # Predict time when y = 100
        # 100 = coef * x + intercept  =>  x = (100 - intercept) / coef
        x_100 = (100 - self.model.intercept_) / self.model.coef_[0]
        
        predicted_timestamp = start_time + x_100
        now = datetime.now().timestamp()
        
        # If predicted time is in the past, bin is likely already full or data is anomalous
        if predicted_timestamp < now:
            return datetime.fromtimestamp(predicted_timestamp), "Full Soon/Already Full"
            
        return datetime.fromtimestamp(predicted_timestamp), "OK"
        
    def get_history_df(self):
        """
        Returns the fill level history as a Pandas DataFrame for plotting.
        
        Returns:
            pd.DataFrame: DataFrame containing 'Time' and 'Fill Percentage' columns.
        """
        if not self.history:
            return pd.DataFrame(columns=['Time', 'Fill Percentage'])
            
        df = pd.DataFrame(self.history)
        # Convert timestamps to readable string format for charts
        df['Time'] = df['timestamp'].apply(lambda x: datetime.fromtimestamp(x).strftime('%H:%M:%S'))
        df = df.rename(columns={'fill_level': 'Fill Percentage'})
        return df[['Time', 'Fill Percentage']]
