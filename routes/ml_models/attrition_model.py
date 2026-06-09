import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score, confusion_matrix, classification_report
import pickle
import os

class AttritionPredictor:
    def __init__(self, model_type='random_forest'):
        self.model_type = model_type
        self.model = None
        self.scaler = StandardScaler()
        self.label_encoders = {}
        self.feature_importance = None
        
    def generate_mock_data(self, n_samples=500):
        """Generate mock HR data for attrition prediction"""
        np.random.seed(42)
        
        data = {
            'age': np.random.randint(22, 60, n_samples),
            'years_at_company': np.random.randint(0, 20, n_samples),
            'salary': np.random.randint(30000, 150000, n_samples),
            'department': np.random.choice(['Engineering', 'Sales', 'Marketing', 'HR', 'Finance'], n_samples),
            'job_level': np.random.choice(['Junior', 'Mid', 'Senior', 'Lead', 'Manager'], n_samples),
            'performance_rating': np.random.uniform(1, 5, n_samples),
            'satisfaction_score': np.random.uniform(1, 5, n_samples),
            'work_life_balance': np.random.uniform(1, 5, n_samples),
            'promotions_last_5years': np.random.randint(0, 5, n_samples),
            'training_hours_last_year': np.random.randint(0, 100, n_samples),
            'distance_from_home': np.random.randint(1, 50, n_samples),
            'overtime_hours_per_month': np.random.randint(0, 60, n_samples)
        }
        
        df = pd.DataFrame(data)
        
        # Create attrition label based on factors
        attrition_prob = (
            (df['satisfaction_score'] < 2.5).astype(int) * 0.3 +
            (df['work_life_balance'] < 2.5).astype(int) * 0.25 +
            (df['salary'] < 50000).astype(int) * 0.2 +
            (df['overtime_hours_per_month'] > 40).astype(int) * 0.15 +
            (df['promotions_last_5years'] == 0).astype(int) * 0.1
        )
        
        df['attrition'] = (attrition_prob + np.random.uniform(0, 0.2, n_samples) > 0.5).astype(int)
        
        return df
    
    def preprocess_data(self, df, is_training=True):
        """Preprocess data for model training/prediction"""
        df = df.copy()
        
        # Encode categorical variables
        categorical_cols = ['department', 'job_level']
        
        for col in categorical_cols:
            if is_training:
                self.label_encoders[col] = LabelEncoder()
                df[col] = self.label_encoders[col].fit_transform(df[col])
            else:
                df[col] = self.label_encoders[col].transform(df[col])
        
        return df
    
    def train(self, df=None):
        """Train the attrition prediction model"""
        if df is None:
            df = self.generate_mock_data()
        
        # Separate features and target
        X = df.drop('attrition', axis=1)
        y = df['attrition']
        
        # Preprocess
        X = self.preprocess_data(X, is_training=True)
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Train model
        if self.model_type == 'random_forest':
            self.model = RandomForestClassifier(
                n_estimators=100,
                max_depth=10,
                random_state=42,
                class_weight='balanced'
            )
        else:  # logistic_regression
            self.model = LogisticRegression(
                random_state=42,
                max_iter=1000,
                class_weight='balanced'
            )
        
        self.model.fit(X_train_scaled, y_train)
        
        # Get feature importance
        if self.model_type == 'random_forest':
            self.feature_importance = dict(zip(X.columns, self.model.feature_importances_))
        else:
            self.feature_importance = dict(zip(X.columns, abs(self.model.coef_[0])))
        
        # Evaluate
        y_pred = self.model.predict(X_test_scaled)
        
        metrics = {
            'accuracy': accuracy_score(y_test, y_pred),
            'precision': precision_score(y_test, y_pred),
            'recall': recall_score(y_test, y_pred),
            'confusion_matrix': confusion_matrix(y_test, y_pred).tolist(),
            'classification_report': classification_report(y_test, y_pred, output_dict=True),
            'feature_importance': self.feature_importance
        }
        
        return metrics
    
    def predict(self, X):
        """Predict attrition for new data"""
        X = self.preprocess_data(X, is_training=False)
        X_scaled = self.scaler.transform(X)
        predictions = self.model.predict(X_scaled)
        probabilities = self.model.predict_proba(X_scaled)
        
        return predictions, probabilities
    
    def save_model(self, filepath):
        """Save model to file"""
        with open(filepath, 'wb') as f:
            pickle.dump({
                'model': self.model,
                'scaler': self.scaler,
                'label_encoders': self.label_encoders,
                'feature_importance': self.feature_importance,
                'model_type': self.model_type
            }, f)
    
    def load_model(self, filepath):
        """Load model from file"""
        with open(filepath, 'rb') as f:
            data = pickle.load(f)
            self.model = data['model']
            self.scaler = data['scaler']
            self.label_encoders = data['label_encoders']
            self.feature_importance = data['feature_importance']
            self.model_type = data['model_type']

def train_and_save_model():
    """Train both models and save them"""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Train Random Forest
    print("Training Random Forest model...")
    rf_predictor = AttritionPredictor(model_type='random_forest')
    rf_metrics = rf_predictor.train()
    rf_predictor.save_model(os.path.join(base_dir, 'rf_model.pkl'))
    print(f"Random Forest Accuracy: {rf_metrics['accuracy']:.4f}")
    
    # Train Logistic Regression
    print("Training Logistic Regression model...")
    lr_predictor = AttritionPredictor(model_type='logistic_regression')
    lr_metrics = lr_predictor.train()
    lr_predictor.save_model(os.path.join(base_dir, 'lr_model.pkl'))
    print(f"Logistic Regression Accuracy: {lr_metrics['accuracy']:.4f}")
    
    return rf_metrics, lr_metrics

if __name__ == '__main__':
    train_and_save_model()
