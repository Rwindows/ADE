"""
Visualization for ADE Detection Comparison
Generate charts and visualizations for the research paper
"""

import json
from typing import Dict, List, Optional
from datetime import datetime
import os

import duckdb
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns


class ComparisonVisualizer:
    """Generate visualizations for LLM vs LR comparison"""
    
    def __init__(self, db_path: str = "data/ade_database.db", output_dir: str = "paper/charts"):
        """Initialize visualizer"""
        self.db_path = db_path
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        # Set style
        plt.style.use('seaborn-v0_8-whitegrid')
        sns.set_palette("husl")
    
    def load_comparison_data(self) -> Dict:
        """Load comparison data from database"""
        conn = duckdb.connect(self.db_path)
        
        data = {}
        
        try:
            # Load LR metrics
            lr_result = conn.execute("""
                SELECT * FROM lr_analysis_results
                ORDER BY run_timestamp DESC LIMIT 1
            """).df()
            
            if len(lr_result) > 0:
                data['lr'] = lr_result.iloc[0].to_dict()
            
            # Load LLM results
            llm_results = conn.execute("""
                SELECT * FROM llm_analysis_results
            """).df()
            
            data['llm'] = llm_results
            
            # Load comparison results
            comp_results = conn.execute("""
                SELECT * FROM comparison_results
                ORDER BY comparison_timestamp DESC LIMIT 1
            """).df()
            
            if len(comp_results) > 0:
                data['comparison'] = comp_results.iloc[0].to_dict()
                
        except Exception as e:
            print(f"Error loading data: {e}")
        
        conn.close()
        return data
    
    def plot_metrics_comparison(self, save: bool = True) -> plt.Figure:
        """Create bar chart comparing LR metrics"""
        data = self.load_comparison_data()
        
        if 'lr' not in data:
            print("No LR data available")
            return None
        
        lr = data['lr']
        
        # Metrics to plot
        metrics = ['accuracy', 'precision_score', 'recall_score', 'f1_score', 'roc_auc']
        values = [lr.get(m, 0) for m in metrics]
        labels = ['Accuracy', 'Precision', 'Recall', 'F1 Score', 'ROC AUC']
        
        fig, ax = plt.subplots(figsize=(10, 6))
        
        bars = ax.bar(labels, values, color=['#2ecc71', '#3498db', '#e74c3c', '#9b59b6', '#f39c12'])
        
        # Add value labels on bars
        for bar, val in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.01,
                   f'{val:.3f}', ha='center', va='bottom', fontsize=11)
        
        ax.set_ylim(0, 1.1)
        ax.set_ylabel('Score', fontsize=12)
        ax.set_title('Logistic Regression Performance Metrics', fontsize=14, fontweight='bold')
        
        plt.tight_layout()
        
        if save:
            path = os.path.join(self.output_dir, 'lr_metrics.png')
            plt.savefig(path, dpi=300, bbox_inches='tight')
            print(f"Saved: {path}")
        
        return fig
    
    def plot_confusion_matrix(self, save: bool = True) -> plt.Figure:
        """Plot confusion matrix for LR model"""
        data = self.load_comparison_data()
        
        if 'lr' not in data:
            print("No LR data available")
            return None
        
        cm = json.loads(data['lr'].get('confusion_matrix', '[[0,0],[0,0]]'))
        cm = np.array(cm)
        
        fig, ax = plt.subplots(figsize=(8, 6))
        
        sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', ax=ax,
                   xticklabels=['No ADE', 'ADE'],
                   yticklabels=['No ADE', 'ADE'])
        
        ax.set_xlabel('Predicted', fontsize=12)
        ax.set_ylabel('Actual', fontsize=12)
        ax.set_title('Logistic Regression Confusion Matrix', fontsize=14, fontweight='bold')
        
        plt.tight_layout()
        
        if save:
            path = os.path.join(self.output_dir, 'confusion_matrix.png')
            plt.savefig(path, dpi=300, bbox_inches='tight')
            print(f"Saved: {path}")
        
        return fig
    
    def plot_llm_confidence_distribution(self, save: bool = True) -> plt.Figure:
        """Plot distribution of LLM confidence levels"""
        data = self.load_comparison_data()
        
        if 'llm' not in data or data['llm'].empty:
            print("No LLM data available")
            return None
        
        llm_df = data['llm']
        
        fig, ax = plt.subplots(figsize=(8, 6))
        
        confidence_counts = llm_df['confidence'].value_counts()
        colors = {'high': '#2ecc71', 'medium': '#f39c12', 'low': '#e74c3c'}
        
        bars = ax.bar(confidence_counts.index, confidence_counts.values,
                     color=[colors.get(c, '#3498db') for c in confidence_counts.index])
        
        # Add value labels
        for bar in bars:
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5,
                   f'{int(bar.get_height())}', ha='center', va='bottom', fontsize=11)
        
        ax.set_xlabel('Confidence Level', fontsize=12)
        ax.set_ylabel('Count', fontsize=12)
        ax.set_title('LLM ADE Detection Confidence Distribution', fontsize=14, fontweight='bold')
        
        plt.tight_layout()
        
        if save:
            path = os.path.join(self.output_dir, 'llm_confidence.png')
            plt.savefig(path, dpi=300, bbox_inches='tight')
            print(f"Saved: {path}")
        
        return fig
    
    def plot_comparison_summary(self, save: bool = True) -> plt.Figure:
        """Create summary comparison chart"""
        data = self.load_comparison_data()
        
        fig, axes = plt.subplots(1, 2, figsize=(14, 6))
        
        # Left: Detection counts
        ax1 = axes[0]
        
        lr_detected = 0
        llm_detected = 0
        
        if 'lr' in data:
            preds = json.loads(data['lr'].get('predictions', '{}'))
            lr_detected = sum(preds.get('lr_prediction', {}).values()) if preds else 0
        
        if 'llm' in data and not data['llm'].empty:
            llm_detected = data['llm']['ade_detected'].sum()
        
        methods = ['Logistic Regression', 'LLM Synthesis']
        detections = [lr_detected, llm_detected]
        colors = ['#3498db', '#9b59b6']
        
        bars = ax1.bar(methods, detections, color=colors)
        
        for bar, val in zip(bars, detections):
            ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5,
                    f'{int(val)}', ha='center', va='bottom', fontsize=12, fontweight='bold')
        
        ax1.set_ylabel('ADEs Detected', fontsize=12)
        ax1.set_title('ADE Detection Count Comparison', fontsize=14, fontweight='bold')
        
        # Right: Qualitative comparison
        ax2 = axes[1]
        
        categories = ['Precision/Recall', 'Clinical Context', 'Explanations', 'Speed']
        lr_scores = [4, 1, 1, 5]  # Relative scores
        llm_scores = [3, 5, 5, 2]
        
        x = np.arange(len(categories))
        width = 0.35
        
        bars1 = ax2.bar(x - width/2, lr_scores, width, label='Logistic Regression', color='#3498db')
        bars2 = ax2.bar(x + width/2, llm_scores, width, label='LLM Synthesis', color='#9b59b6')
        
        ax2.set_ylabel('Relative Score (1-5)', fontsize=12)
        ax2.set_title('Qualitative Comparison', fontsize=14, fontweight='bold')
        ax2.set_xticks(x)
        ax2.set_xticklabels(categories, rotation=15, ha='right')
        ax2.legend()
        ax2.set_ylim(0, 6)
        
        plt.tight_layout()
        
        if save:
            path = os.path.join(self.output_dir, 'comparison_summary.png')
            plt.savefig(path, dpi=300, bbox_inches='tight')
            print(f"Saved: {path}")
        
        return fig
    
    def plot_feature_importance(self, top_n: int = 15, save: bool = True) -> plt.Figure:
        """Plot top feature importance from LR model"""
        data = self.load_comparison_data()
        
        if 'lr' not in data:
            print("No LR data available")
            return None
        
        importance = json.loads(data['lr'].get('feature_importance', '{}'))
        
        if not importance:
            print("No feature importance data")
            return None
        
        # Get top N features
        sorted_features = sorted(importance.items(), key=lambda x: abs(x[1]), reverse=True)[:top_n]
        features, values = zip(*sorted_features)
        
        # Shorten feature names
        features = [f[:25] + '...' if len(f) > 25 else f for f in features]
        
        fig, ax = plt.subplots(figsize=(10, 8))
        
        colors = ['#2ecc71' if v > 0 else '#e74c3c' for v in values]
        bars = ax.barh(features, values, color=colors)
        
        ax.axvline(x=0, color='black', linewidth=0.5)
        ax.set_xlabel('Coefficient Value', fontsize=12)
        ax.set_title('Top Feature Importance (Logistic Regression)', fontsize=14, fontweight='bold')
        
        # Invert y-axis for better readability
        ax.invert_yaxis()
        
        plt.tight_layout()
        
        if save:
            path = os.path.join(self.output_dir, 'feature_importance.png')
            plt.savefig(path, dpi=300, bbox_inches='tight')
            print(f"Saved: {path}")
        
        return fig
    
    def plot_llm_insights_breakdown(self, save: bool = True) -> plt.Figure:
        """Plot breakdown of LLM insights types"""
        data = self.load_comparison_data()
        
        if 'llm' not in data or data['llm'].empty:
            print("No LLM data available")
            return None
        
        llm_df = data['llm']
        
        # Count different types of insights
        insight_types = {
            'Nuanced Insights': 0,
            'Drug Interactions': 0,
            'Adverse Events': 0,
            'Recommendations': 0
        }
        
        for _, row in llm_df.iterrows():
            try:
                insights = json.loads(row.get('nuanced_insights', '[]') or '[]')
                insight_types['Nuanced Insights'] += len(insights)
                
                interactions = json.loads(row.get('drug_interactions', '[]') or '[]')
                insight_types['Drug Interactions'] += len(interactions)
                
                events = json.loads(row.get('adverse_events', '[]') or '[]')
                insight_types['Adverse Events'] += len(events)
                
                recs = json.loads(row.get('recommendations', '[]') or '[]')
                insight_types['Recommendations'] += len(recs)
            except:
                pass
        
        fig, ax = plt.subplots(figsize=(8, 8))
        
        labels = list(insight_types.keys())
        sizes = list(insight_types.values())
        colors = ['#3498db', '#e74c3c', '#2ecc71', '#f39c12']
        
        if sum(sizes) > 0:
            wedges, texts, autotexts = ax.pie(sizes, labels=labels, colors=colors,
                                              autopct='%1.1f%%', startangle=90)
            ax.set_title('LLM Analysis Output Breakdown', fontsize=14, fontweight='bold')
        else:
            ax.text(0.5, 0.5, 'No LLM insights data available', 
                   ha='center', va='center', fontsize=12)
        
        plt.tight_layout()
        
        if save:
            path = os.path.join(self.output_dir, 'llm_insights_breakdown.png')
            plt.savefig(path, dpi=300, bbox_inches='tight')
            print(f"Saved: {path}")
        
        return fig
    
    def generate_all_charts(self):
        """Generate all visualization charts"""
        print("=== Generating Visualization Charts ===\n")
        
        charts = [
            ('LR Metrics', self.plot_metrics_comparison),
            ('Confusion Matrix', self.plot_confusion_matrix),
            ('LLM Confidence', self.plot_llm_confidence_distribution),
            ('Comparison Summary', self.plot_comparison_summary),
            ('Feature Importance', self.plot_feature_importance),
            ('LLM Insights', self.plot_llm_insights_breakdown)
        ]
        
        for name, func in charts:
            print(f"Generating {name}...")
            try:
                func(save=True)
            except Exception as e:
                print(f"  Error: {e}")
        
        print(f"\nAll charts saved to: {self.output_dir}")
        plt.close('all')


def generate_paper_visualizations(db_path: str = "data/ade_database.db"):
    """Generate all visualizations for the research paper"""
    visualizer = ComparisonVisualizer(db_path)
    visualizer.generate_all_charts()


if __name__ == "__main__":
    generate_paper_visualizations()
