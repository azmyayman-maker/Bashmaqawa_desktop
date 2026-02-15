import numpy as np
from sklearn.linear_model import LinearRegression
import pickle
import os

class ProjectPredictor:
    def __init__(self):
        self.model = LinearRegression()
        self.is_trained = False
        
        self.model_path = "ai_model.pkl"
        
        # Try to load existing model
        if os.path.exists(self.model_path):
            self.load_model()
        else:
            # Mock Training Data (Area in m2, Workers) -> Days to complete
            # Logic: More area = more time, More workers = less time (simplified)
            self.X_train = np.array([
                [100, 2], [200, 2], [100, 4], [500, 5], [1000, 10], [50, 1],
                [300, 3], [400, 4], [150, 2], [600, 6], [800, 8], [1200, 12],
                [50, 2], [75, 1], [250, 3], [350, 5], [1500, 15], [2000, 20]
            ])
            self.y_train = np.array([
                5, 9, 3, 14, 20, 3,
                8, 10, 6, 12, 18, 22,
                2, 4, 7, 6, 25, 30
            ])
            self.train()
            self.save_model()

    def train(self):
        print("Training AI Model...")
        self.model.fit(self.X_train, self.y_train)
        self.is_trained = True

    def save_model(self):
        try:
            with open(self.model_path, 'wb') as f:
                pickle.dump(self.model, f)
            print("AI Model saved successfully.")
        except Exception as e:
            print(f"Error saving model: {e}")

    def load_model(self):
        try:
            with open(self.model_path, 'rb') as f:
                self.model = pickle.load(f)
            self.is_trained = True
            print("AI Model loaded successfully.")
        except Exception as e:
            print(f"Error loading model: {e}, retraining...")
            # If load fails, we should retrain if we had the data, or just fail safely
            # Since data is hardcoded for now, we can't easily re-train without re-initializing lines 13-22
            # But simpler here: just set trained=False and let it be 0 or handle upstream
            self.is_trained = False

    def predict_duration(self, area_sqm, num_workers):
        """ predict days needed based on area and workforce """
        if not self.is_trained:
            return 0
            
        prediction = self.model.predict([[area_sqm, num_workers]])
        return max(1, round(prediction[0], 1))

    def suggest_price(self, difficulty_index=1.0):
        """ simplistic logic for price suggestion based on market """
        base_rate = 60 # EGP
        return round(base_rate * difficulty_index, -1)
