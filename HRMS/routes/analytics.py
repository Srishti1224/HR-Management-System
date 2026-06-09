from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
from ml_models.attrition_model import AttritionPredictor
import os
import pandas as pd

analytics_bp = Blueprint('analytics', __name__)

@analytics_bp.route('/attrition')
@login_required
def attrition_page():
    if not current_user.is_admin():
        return jsonify({'error': 'Unauthorized'}), 403
    return render_template('analytics/attrition.html')

@analytics_bp.route('/api/train', methods=['POST'])
@login_required
def train_model():
    if not current_user.is_admin():
        return jsonify({'error': 'Unauthorized'}), 403
    
    data = request.get_json()
    model_type = data.get('model_type', 'random_forest')
    
    try:
        predictor = AttritionPredictor(model_type=model_type)
        metrics = predictor.train()
        
        # Save model
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        model_path = os.path.join(base_dir, 'ml_models', f'{model_type}_model.pkl')
        predictor.save_model(model_path)
        
        return jsonify({
            'message': f'{model_type.replace("_", " ").title()} model trained successfully',
            'metrics': {
                'accuracy': round(metrics['accuracy'], 4),
                'precision': round(metrics['precision'], 4),
                'recall': round(metrics['recall'], 4),
                'confusion_matrix': metrics['confusion_matrix'],
                'feature_importance': {k: round(v, 4) for k, v in sorted(metrics['feature_importance'].items(), key=lambda x: x[1], reverse=True)[:10]}
            }
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@analytics_bp.route('/api/predict', methods=['POST'])
@login_required
def predict_attrition():
    if not current_user.is_admin():
        return jsonify({'error': 'Unauthorized'}), 403
    
    data = request.get_json()
    model_type = data.get('model_type', 'random_forest')
    employee_data = data.get('employee_data')
    
    try:
        # Load model
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        model_path = os.path.join(base_dir, 'ml_models', f'{model_type}_model.pkl')
        
        if not os.path.exists(model_path):
            return jsonify({'error': 'Model not found. Please train the model first.'}), 404
        
        predictor = AttritionPredictor(model_type=model_type)
        predictor.load_model(model_path)
        
        # Convert to DataFrame
        df = pd.DataFrame([employee_data])
        
        # Predict
        predictions, probabilities = predictor.predict(df)
        
        return jsonify({
            'prediction': int(predictions[0]),
            'probability': {
                'no_attrition': round(probabilities[0][0], 4),
                'attrition': round(probabilities[0][1], 4)
            },
            'risk_level': 'High' if probabilities[0][1] > 0.7 else 'Medium' if probabilities[0][1] > 0.4 else 'Low'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@analytics_bp.route('/api/model-comparison', methods=['GET'])
@login_required
def model_comparison():
    if not current_user.is_admin():
        return jsonify({'error': 'Unauthorized'}), 403
    
    try:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        
        results = {}
        for model_type in ['random_forest', 'logistic_regression']:
            model_path = os.path.join(base_dir, 'ml_models', f'{model_type}_model.pkl')
            
            if os.path.exists(model_path):
                predictor = AttritionPredictor(model_type=model_type)
                predictor.load_model(model_path)
                
                # Re-evaluate on test data
                df = predictor.generate_mock_data()
                X = df.drop('attrition', axis=1)
                y = df['attrition']
                
                X = predictor.preprocess_data(X, is_training=False)
                X_scaled = predictor.scaler.transform(X)
                y_pred = predictor.model.predict(X_scaled)
                
                from sklearn.metrics import accuracy_score, precision_score, recall_score
                
                results[model_type] = {
                    'accuracy': round(accuracy_score(y, y_pred), 4),
                    'precision': round(precision_score(y, y_pred), 4),
                    'recall': round(recall_score(y, y_pred), 4)
                }
        
        return jsonify(results)
    except Exception as e:
        return jsonify({'error': str(e)}), 500
