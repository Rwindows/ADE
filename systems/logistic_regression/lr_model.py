"""
Logistic Regression Model for ADE Detection
Baseline ML model for comparison with LLM synthesis
"""

import os
import json
import pickle
from typing import List, Dict, Tuple, Optional
from datetime import datetime
from pathlib import Path

import duckdb
import pandas as pd
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import (
    precision_score, recall_score, f1_score, 
    accuracy_score, confusion_matrix, classification_report,
    roc_auc_score, precision_recall_curve, roc_curve
)

from shared.ade_labeling import create_ade_labels_fast


class ADEFeatureEngineering:
    """Feature engineering for ADE detection"""
    
    def __init__(self, db_path: str = "data/ade_database.db"):
        """Initialize with database path"""
        self.db_path = db_path
        self.medication_columns = []
        self.condition_columns = []
        self.scaler = StandardScaler()
        self.label_encoders = {}
    
    def load_and_prepare_data(self) -> pd.DataFrame:
        """Load data from database and prepare features"""
        conn = duckdb.connect(self.db_path, read_only=True)
        
        # Load base encounter data
        encounters = conn.execute("""
            SELECT 
                e.Id as encounter_id,
                e.PATIENT as patient_id,
                DATE(e.START) as encounter_date,
                p.GENDER,
                p.RACE,
                DATE_DIFF('year', p.BIRTHDATE, DATE(e.START)) as age,
                CASE WHEN a.PATIENT IS NOT NULL THEN 1 ELSE 0 END as has_allergies
            FROM encounters e
            INNER JOIN patients p ON e.PATIENT = p.Id
            LEFT JOIN (SELECT DISTINCT PATIENT FROM allergies) a ON p.Id = a.PATIENT
        """).df()
        
        # Load medications per encounter
        medications = conn.execute("""
            SELECT 
                ENCOUNTER as encounter_id,
                DESCRIPTION as medication
            FROM medications
            WHERE DESCRIPTION IS NOT NULL
        """).df()
        
        # Load conditions per encounter
        conditions = conn.execute("""
            SELECT 
                ENCOUNTER as encounter_id,
                DESCRIPTION as condition
            FROM conditions
            WHERE DESCRIPTION IS NOT NULL
        """).df()
        
        conn.close()
        
        return encounters, medications, conditions
    
    def create_feature_matrix(self, top_n_meds: int = 50, top_n_conds: int = 50, use_ground_truth: bool = True) -> Tuple[pd.DataFrame, pd.Series]:
        """Create feature matrix for logistic regression"""
        encounters, medications, conditions = self.load_and_prepare_data()
        
        # Get top medications
        top_meds = medications['medication'].value_counts().head(top_n_meds).index.tolist()
        self.medication_columns = [f"med_{m[:30]}" for m in top_meds]
        
        # Create medication one-hot encoding
        med_pivot = medications[medications['medication'].isin(top_meds)].copy()
        med_pivot['value'] = 1
        med_matrix = med_pivot.pivot_table(
            index='encounter_id',
            columns='medication',
            values='value',
            fill_value=0
        ).reset_index()
        
        # Rename columns
        med_matrix.columns = ['encounter_id'] + [f"med_{c[:30]}" for c in med_matrix.columns[1:]]
        
        # Get top conditions
        top_conds = conditions['condition'].value_counts().head(top_n_conds).index.tolist()
        self.condition_columns = [f"cond_{c[:30]}" for c in top_conds]
        
        # Create condition one-hot encoding
        cond_pivot = conditions[conditions['condition'].isin(top_conds)].copy()
        cond_pivot['value'] = 1
        cond_matrix = cond_pivot.pivot_table(
            index='encounter_id',
            columns='condition',
            values='value',
            fill_value=0
        ).reset_index()
        
        # Rename columns
        cond_matrix.columns = ['encounter_id'] + [f"cond_{c[:30]}" for c in cond_matrix.columns[1:]]
        
        # Merge all features
        features = encounters.merge(med_matrix, on='encounter_id', how='left')
        features = features.merge(cond_matrix, on='encounter_id', how='left')
        
        # Fill NaN with 0 for medication/condition columns
        features = features.fillna(0)
        
        # Encode categorical variables
        for col in ['GENDER', 'RACE']:
            if col in features.columns:
                le = LabelEncoder()
                features[f'{col}_encoded'] = le.fit_transform(features[col].astype(str))
                self.label_encoders[col] = le
        
        # Calculate medication and condition counts for reference
        features['medication_count'] = features[[c for c in features.columns if c.startswith('med_')]].sum(axis=1)
        features['condition_count'] = features[[c for c in features.columns if c.startswith('cond_')]].sum(axis=1)
        
        # Load ground truth labels from reference-based labeling
        if use_ground_truth:
            print("   Loading ground truth labels from reference database...")
            
            # Check if labels already exist in database
            conn = duckdb.connect(self.db_path, read_only=True)
            table_exists = conn.execute("""
                SELECT COUNT(*) FROM information_schema.tables 
                WHERE table_name = 'ade_ground_truth'
            """).fetchone()[0]
            conn.close()
            
            if table_exists:
                # Load existing labels
                conn = duckdb.connect(self.db_path, read_only=True)
                labels_df = conn.execute("""
                    SELECT encounter_id, has_ade 
                    FROM ade_ground_truth
                """).df()
                conn.close()
                print(f"   Loaded {len(labels_df)} existing labels from database")
            else:
                # Create new labels using reference-based labeling
                print("   Creating new ground truth labels (fast SQL-based method)...")
                labels_df = create_ade_labels_fast(db_path=self.db_path, save_to_db=True)
                labels_df = labels_df[['encounter_id', 'has_ade']]
            
            # Merge labels with features
            features = features.merge(labels_df, on='encounter_id', how='left')
            
            # Handle any encounters without labels (shouldn't happen, but just in case)
            if features['has_ade'].isna().any():
                print(f"   Warning: {features['has_ade'].isna().sum()} encounters without labels, setting to 0")
                features['has_ade'] = features['has_ade'].fillna(0).astype(int)
        
        # Select feature columns (EXCLUDING any reference-based indicators to avoid leakage)
        feature_cols = (
            ['age', 'has_allergies', 'GENDER_encoded', 'RACE_encoded', 'medication_count', 'condition_count'] +
            [c for c in features.columns if c.startswith('med_')] +
            [c for c in features.columns if c.startswith('cond_')]
        )
        
        # Filter to columns that exist
        feature_cols = [c for c in feature_cols if c in features.columns]
        
        X = features[feature_cols]
        y = features['has_ade']
        
        # Store encounter IDs for later reference
        self.encounter_ids = features['encounter_id']
        
        return X, y
    
    def get_feature_names(self) -> List[str]:
        """Get list of feature names"""
        return self.medication_columns + self.condition_columns


class ADELogisticRegression:
    """Logistic Regression model for ADE detection"""
    
    def __init__(self, db_path: str = "data/ade_database.db"):
        """Initialize the model"""
        self.db_path = db_path
        self.feature_engineer = ADEFeatureEngineering(db_path)
        self.model = None
        self.scaler = StandardScaler()
        self.metrics = {}
        self.feature_importance = {}
    
    def train(self, test_size: float = 0.2, random_state: int = 42) -> Dict:
        """Train the logistic regression model"""
        print("=== Training Logistic Regression Model ===\n")
        
        # Create features
        print("1. Creating feature matrix...")
        X, y = self.feature_engineer.create_feature_matrix()
        print(f"   Features: {X.shape[1]}")
        print(f"   Samples: {X.shape[0]}")
        print(f"   ADE positive: {y.sum()} ({y.mean()*100:.1f}%)\n")
        
        # Split data
        print("2. Splitting data...")
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=random_state, stratify=y
        )
        print(f"   Train: {len(X_train)}, Test: {len(X_test)}\n")
        
        # Scale features
        print("3. Scaling features...")
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Train model with regularization
        print("4. Training model...")
        self.model = LogisticRegression(
            max_iter=1000,
            class_weight='balanced',
            random_state=random_state,
            C=0.1,  # Strong L2 regularization (smaller C = stronger regularization)
            penalty='l2',
            solver='lbfgs'
        )
        self.model.fit(X_train_scaled, y_train)
        
        # Predictions
        print("5. Generating predictions...")
        y_pred = self.model.predict(X_test_scaled)
        y_pred_proba = self.model.predict_proba(X_test_scaled)[:, 1]
        
        # Calculate metrics
        print("6. Calculating metrics...")
        self.metrics = {
            'accuracy': accuracy_score(y_test, y_pred),
            'precision': precision_score(y_test, y_pred, zero_division=0),
            'recall': recall_score(y_test, y_pred, zero_division=0),
            'f1': f1_score(y_test, y_pred, zero_division=0),
            'roc_auc': roc_auc_score(y_test, y_pred_proba) if len(np.unique(y_test)) > 1 else 0,
            'confusion_matrix': confusion_matrix(y_test, y_pred).tolist(),
            'classification_report': classification_report(y_test, y_pred, output_dict=True)
        }
        
        # Cross-validation
        print("7. Running cross-validation...")
        cv_scores = cross_val_score(self.model, X_train_scaled, y_train, cv=5, scoring='f1')
        self.metrics['cv_f1_mean'] = cv_scores.mean()
        self.metrics['cv_f1_std'] = cv_scores.std()
        
        # Feature importance
        print("8. Calculating feature importance...")
        feature_names = X.columns.tolist()
        coefficients = self.model.coef_[0]
        self.feature_importance = dict(zip(feature_names, coefficients))
        self.feature_importance = dict(sorted(
            self.feature_importance.items(), 
            key=lambda x: abs(x[1]), 
            reverse=True
        ))
        
        # Store test data for comparison
        self.X_test = X_test
        self.y_test = y_test
        self.y_pred = y_pred
        self.y_pred_proba = y_pred_proba
        self.test_encounter_ids = self.feature_engineer.encounter_ids.iloc[X_test.index].tolist()
        
        # Store for external access (e.g., LLM comparison)
        self.test_size = len(X_test)
        self.train_size = len(X_train)
        
        print("\n=== Training Complete ===")
        self._print_metrics()
        
        return self.metrics
    
    def _print_metrics(self):
        """Print model metrics"""
        print(f"\nModel Performance:")
        print(f"  Accuracy:  {self.metrics['accuracy']:.4f}")
        print(f"  Precision: {self.metrics['precision']:.4f}")
        print(f"  Recall:    {self.metrics['recall']:.4f}")
        print(f"  F1 Score:  {self.metrics['f1']:.4f}")
        print(f"  ROC AUC:   {self.metrics['roc_auc']:.4f}")
        print(f"  CV F1:     {self.metrics['cv_f1_mean']:.4f} (+/- {self.metrics['cv_f1_std']:.4f})")
        
        print(f"\nTop 10 Important Features:")
        for i, (feature, importance) in enumerate(list(self.feature_importance.items())[:10]):
            print(f"  {i+1}. {feature}: {importance:.4f}")
    
    def predict(self, X: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        """Make predictions on new data"""
        if self.model is None:
            raise ValueError("Model not trained. Call train() first.")
        
        X_scaled = self.scaler.transform(X)
        predictions = self.model.predict(X_scaled)
        probabilities = self.model.predict_proba(X_scaled)[:, 1]
        
        return predictions, probabilities
    
    def get_predictions_for_comparison(self) -> pd.DataFrame:
        """Get predictions in format suitable for LLM comparison"""
        if self.y_pred is None:
            raise ValueError("No predictions available. Call train() first.")
        
        results = pd.DataFrame({
            'encounter_id': self.test_encounter_ids,
            'lr_prediction': self.y_pred,
            'lr_probability': self.y_pred_proba,
            'actual': self.y_test.values
        })
        
        return results
    
    def save_model(self, path: str = "systems/logistic_regression/lr_model.pkl"):
        """Save the trained model"""
        model_data = {
            'model': self.model,
            'scaler': self.scaler,
            'feature_importance': self.feature_importance,
            'metrics': self.metrics,
            'label_encoders': self.feature_engineer.label_encoders
        }
        
        with open(path, 'wb') as f:
            pickle.dump(model_data, f)
        
        print(f"Model saved to {path}")
    
    def load_model(self, path: str = "systems/logistic_regression/lr_model.pkl"):
        """Load a trained model"""
        with open(path, 'rb') as f:
            model_data = pickle.load(f)
        
        self.model = model_data['model']
        self.scaler = model_data['scaler']
        self.feature_importance = model_data['feature_importance']
        self.metrics = model_data['metrics']
        self.feature_engineer.label_encoders = model_data['label_encoders']
        
        print(f"Model loaded from {path}")


class LRResultStorage:
    """Store logistic regression results in database"""
    
    def __init__(self, db_path: str = "data/ade_database.db"):
        """Initialize database connection"""
        self.db_path = db_path
        self._ensure_results_table()
    
    def _ensure_results_table(self):
        """Create results table if it doesn't exist"""
        conn = duckdb.connect(self.db_path)
        
        conn.execute("""
            CREATE SEQUENCE IF NOT EXISTS lr_results_seq START 1
        """)
        
        conn.execute("""
            CREATE TABLE IF NOT EXISTS lr_analysis_results (
                id INTEGER PRIMARY KEY DEFAULT nextval('lr_results_seq'),
                run_timestamp TIMESTAMP,
                accuracy DOUBLE,
                precision_score DOUBLE,
                recall_score DOUBLE,
                f1_score DOUBLE,
                roc_auc DOUBLE,
                cv_f1_mean DOUBLE,
                cv_f1_std DOUBLE,
                confusion_matrix JSON,
                feature_importance JSON,
                predictions JSON
            )
        """)
        
        conn.close()
    
    def store_results(self, model: ADELogisticRegression):
        """Store model results"""
        conn = duckdb.connect(self.db_path)
        
        predictions_df = model.get_predictions_for_comparison()
        
        conn.execute("""
            INSERT INTO lr_analysis_results (
                run_timestamp, accuracy, precision_score, recall_score,
                f1_score, roc_auc, cv_f1_mean, cv_f1_std,
                confusion_matrix, feature_importance, predictions
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, [
            datetime.now(),
            model.metrics['accuracy'],
            model.metrics['precision'],
            model.metrics['recall'],
            model.metrics['f1'],
            model.metrics['roc_auc'],
            model.metrics['cv_f1_mean'],
            model.metrics['cv_f1_std'],
            json.dumps(model.metrics['confusion_matrix']),
            json.dumps(dict(list(model.feature_importance.items())[:20])),
            predictions_df.to_json()
        ])
        
        conn.close()
        print("Results stored in database")


def run_lr_analysis(
    db_path: str = "data/ade_database.db",
    test_size: float = 0.2,
    save_model: bool = True,
    store_results: bool = True
) -> Dict:
    """
    Main function to run logistic regression analysis
    
    Args:
        db_path: Path to the DuckDB database
        test_size: Proportion of data for testing
        save_model: Whether to save the trained model
        store_results: Whether to store results in database
    
    Returns:
        Dictionary with model metrics
    """
    # Initialize and train model
    model = ADELogisticRegression(db_path)
    metrics = model.train(test_size=test_size)
    
    # Save model
    if save_model:
        model.save_model()
    
    # Store results
    if store_results:
        storage = LRResultStorage(db_path)
        storage.store_results(model)
    
    return metrics


if __name__ == "__main__":
    # Run analysis
    metrics = run_lr_analysis()
    
    print("\n=== Final Metrics ===")
    print(json.dumps(metrics, indent=2, default=str))
