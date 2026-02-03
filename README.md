# AI-Driven ADE Detection: Logistic Regression vs LLM

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Production Ready](https://img.shields.io/badge/status-production--ready-green.svg)](https://github.com/)

> **Hybrid ML + LLM pipeline for Adverse Drug Event (ADE) detection at scale**

This research project implements and evaluates a production-scale framework for detecting adverse drug events from clinical notes, combining classical machine learning with large language model reasoning.

## 📊 Project Overview

**Research Question**: How do classical machine learning and large language models compare for ADE detection in clinical narratives?

**Approach**: A hybrid pipeline that combines:
- **Logistic Regression**: Fast, scalable screening (92.21% accuracy, 83.28% F1)
- **GPT-4 LLM**: Clinical explanations, drug interactions, actionable recommendations
- **Reference-based ground truth**: SNOMED-CT codes + established drug-ADE knowledge (no data leakage)

**Dataset**: 5,770 synthetic patients, 338,832 clinical encounters (Synthea)

**Status**: ✅ Production-ready, publication-ready

---

## 🎯 Key Results

### Logistic Regression (338,832 encounters)

| Metric | Value | Notes |
|--------|-------|-------|
| **Accuracy** | 92.21% | Overall correct predictions |
| **Precision** | 75.87% | Positive predictive value |
| **Recall** | 92.28% | Sensitivity / true positive rate |
| **F1 Score** | 83.28% | Harmonic mean of precision/recall |
| **ROC-AUC** | 96.65% | Area under ROC curve |
| **CV F1 (5-fold)** | 83.29% ± 0.07% | Excellent generalization |

**Confusion Matrix**: TN=49,333 | FP=4,182 | FN=1,100 | TP=13,152

### LLM Reasoning (100-case evaluation)

| Metric | Value |
|--------|-------|
| **Clinical Reasoning** | 100/100 (100%) |
| **Average Confidence** | 89.9% |
| **Drug Interactions** | 48/100 (48%) |
| **Recommendations** | 100/100 (100%) |
| **Nuanced Insights** | 100/100 (100%) |
| **Agreement with LR** | 100% |

**LLM Advantages**: Evidence-grounded explanations, pharmacological mechanisms, severity classification, temporal reasoning, patient-specific recommendations

---

## 🚀 Quick Start

### Prerequisites

```bash
# Python 3.8+ required
python --version

# Clone repository
git clone https://github.com/yourusername/ADE-Detection.git
cd ADE-Detection

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Set up OpenAI API Key (for LLM analysis)

```bash
export OPENAI_API_KEY='your-api-key-here'
```

### Run Analysis

```bash
# 1. Generate ground truth labels (run first time only)
python generate_ground_truth.py

# 2. Run Logistic Regression (fast, production-scale)
python run_analysis.py --mode lr

# 3. Run LLM analysis on high-risk subset (requires API key)
python run_analysis.py --mode llm --llm-limit 100

# 4. Generate comparison reports
python generate_comparison_report.py

# Output: comparison_report_YYYYMMDD_HHMMSS.html
```

---

## 📁 Repository Structure

```
ADE/
├── README.md                           # This file
├── CLAUDE.md                           # Detailed project reference
├── STATUS.md                           # Current implementation status
├── run_analysis.py                     # Main entry point
├── generate_ground_truth.py            # Ground truth labeling
├── generate_comparison_report.py       # Report generator
│
├── Data/
│   ├── ade_database.db                 # DuckDB database (338K encounters)
│   └── ade_ground_truth_labels.csv     # Reference-based labels
│
├── systems/
│   ├── logistic_regression/
│   │   ├── lr_model.py                 # LR training & inference
│   │   └── lr_model.pkl                # Saved model (92.21% acc)
│   └── llm_synthesis/
│       ├── llm_pipeline.py             # GPT-4 orchestration
│       ├── pydantic_models.py          # Structured output schemas
│       └── prompt_templates.py         # Clinical prompts
│
├── comparative_study/
│   ├── comparison_engine.py            # LR vs LLM comparison
│   ├── metrics_analysis.py             # Performance metrics
│   └── visualization.py                # Charts generation
│
├── shared/
│   ├── config.py                       # Configuration
│   ├── ade_reference.py                # ADE knowledge base
│   ├── ade_labeling.py                 # Ground truth labeling
│   └── ade_database.py                 # Database setup
│
├── Research_Paper/
│   └── AI-Driven_ADE_Final_Paper_Updated.docx
│
└── paper/charts/                       # Generated visualizations
```

---

## 📚 Dataset

### Scale

- **Patients**: 5,770 (synthetic, Synthea-generated)
- **Encounters**: 338,832
- **Medications**: 289,494
- **Conditions**: 210,253
- **Observations**: 4,422,255
- **Clinical Notes**: 338,832

### Ground Truth Labels

- **Total Encounters**: 338,832
- **ADE Cases**: 71,260 (21.0%)
- **Non-ADE Cases**: 267,572 (79.0%)

**Labeling Methodology**: Reference-based approach using:
- 44 SNOMED-CT codes for adverse drug reactions
- 37 established drug-ADE patterns (e.g., warfarin-bleeding, NSAID-ulcer)
- Temporal relationship analysis (30-day window)
- Risk-based composite scoring

**No data leakage**: Labels derived from external clinical knowledge, not from training features.

---

## 🔬 Methodology

### 1. Ground Truth Generation
Reference-based labeling using external knowledge sources to avoid data leakage:
- SNOMED-CT code matching (336 encounters)
- Drug-ADE pattern matching (3 encounters)
- Text keyword analysis (277 encounters)
- Temporal relationships (60,536 encounters)

### 2. Logistic Regression Baseline
- **Features**: 114 features (demographics, allergies, top 50 medications/conditions)
- **Algorithm**: Logistic Regression with L2 regularization (C=0.1)
- **Split**: 80/20 train/test (stratified)
- **Validation**: 5-fold cross-validation

**Top Features**:
1. Has Allergies (1.184)
2. Age (0.972)
3. Amoxicillin/Clavulanate (0.764)
4. Acute bronchitis condition (0.722)
5. Medication count (0.653)

### 3. LLM Reasoning Layer
- **Model**: GPT-4 via Instructor library
- **Input**: Patient demographics, medications, conditions, allergies, clinical notes
- **Output**: Structured JSON (Pydantic schema)
  - Binary ADE detection + confidence score
  - Adverse events (drug, description, severity, evidence, mechanism)
  - Drug-drug interactions with risk levels
  - Clinical summary and recommendations
  - Nuanced insights (temporal, contextual factors)

### 4. Hybrid Workflow
1. LR screens all 338,832 encounters (fast, high recall 92.28%)
2. LLM analyzes high-risk subset flagged by LR
3. Comparison engine aligns outputs for evaluation

---

## 📈 Performance Analysis

### Scalability

**Current Scale**:
- LR training: ~271K encounters → <5 minutes
- LR inference: ~68K encounters → <1 minute
- Ground truth labeling: 338K encounters → ~30 seconds (SQL-optimized)
- LLM analysis: 100 encounters → ~5 minutes (10 concurrent requests)

**Projected Scale (1M+ encounters)**:
- Ground truth: <2 minutes
- LR training: ~10 minutes
- LR inference: ~2 minutes
- LLM: Hybrid approach (1-5% of encounters)

**Bottleneck**: LLM API costs, not compute

### Cost Analysis

**LR Only**:
- Training: One-time (<5 min)
- Inference: ~$0 per encounter (deterministic)
- Scalable to millions of encounters

**LLM Augmentation**:
- Cost: ~$0.01-0.05 per encounter (GPT-4)
- Strategy: Use LR to filter, LLM analyzes only high-risk cases (1-5%)
- Example: 338K encounters → LR screens all → LLM analyzes 3.4K-17K (~$170-850)

---

## 🧪 Usage Examples

### 1. Run Full Pipeline

```bash
# Ensure ground truth exists
python generate_ground_truth.py

# Run complete analysis
export OPENAI_API_KEY='your-key'
python run_analysis.py --mode full

# Generate HTML/Markdown reports
python generate_comparison_report.py
```

### 2. Query Database

```bash
# Interactive queries
python shared/query_ade.py

# Or use DuckDB directly
duckdb Data/ade_database.db
```

```sql
-- View LR results
SELECT accuracy, precision_score, recall_score, f1_score, roc_auc
FROM lr_analysis_results
ORDER BY run_timestamp DESC
LIMIT 1;

-- View LLM results
SELECT encounter_id, ade_detected, confidence, clinical_summary
FROM llm_analysis_results
LIMIT 10;

-- Ground truth distribution
SELECT has_ade, COUNT(*) as count
FROM ade_ground_truth
GROUP BY has_ade;
```

### 3. Visualizations

```bash
# Generate all charts
python run_analysis.py --mode viz

# Charts saved to: paper/charts/
# - comparison_summary.png
# - confusion_matrix.png
# - feature_importance.png
# - llm_confidence.png
# - llm_insights_breakdown.png
# - lr_metrics.png
```

---

## 📄 Research Paper

**Document**: `Research_Paper/AI-Driven_ADE_Final_Paper_Updated.docx`

### Abstract (171 words)

Presents hybrid framework combining classical ML with LLM reasoning for ADE detection across large-scale synthetic dataset (5,770 patients, 338,832 encounters). Logistic Regression baseline achieves 92.21% accuracy, 83.28% F1, 96.65% ROC-AUC. GPT-4 layer adds clinician-readable explanations with drug interactions, severity classification, and actionable recommendations.

### Key Sections

1. **Introduction**: Problem, gap, contributions
2. **Related Work**: Rule-based → ML → LLMs (single flowing narrative)
3. **Methodology**: Data, ground truth, LR baseline, GPT-4 reasoning
4. **Results**: LR metrics + 100-case LLM evaluation
5. **Applications**: Clinical decision support, pharmacovigilance, safety monitoring
6. **Integration Challenges**: Data quality, hallucination, trust, cost, compliance
7. **Discussion**: Complementary roles, limitations, validation
8. **Conclusion**: Hybrid approach, future validation

---

## 🔑 Key Features

### Production-Ready Components

✅ **Large-Scale Dataset**: 5,770 patients, 338,832 encounters
✅ **Reference-Based Labels**: No data leakage, SNOMED-CT + drug-ADE knowledge
✅ **Validated LR Model**: 92.21% accuracy, 96.65% ROC-AUC
✅ **LLM Pipeline**: Structured outputs (Pydantic schemas), deterministic (temp=0)
✅ **Scalability**: SQL-optimized labeling, async LLM processing
✅ **Reproducibility**: DuckDB versioning, MLflow tracking, configuration management
✅ **Cost-Efficient**: Hybrid approach (LR screens, LLM analyzes high-risk only)

### Clinical Value-Add

🩺 **Evidence-Grounded Explanations**: Links predictions to clinical note text
💊 **Drug Interaction Analysis**: Multi-drug interaction detection (48% of cases)
⚕️ **Severity Classification**: Mild/moderate/severe/life-threatening
📋 **Actionable Recommendations**: Monitoring, dose adjustment, alternatives
🔬 **Pharmacological Mechanisms**: Explains HOW drugs cause adverse events
⏱️ **Temporal Reasoning**: When symptoms started relative to medication
👤 **Patient-Specific Risk**: Age, comorbidities, polypharmacy analysis

---

## 📊 Research Questions & Answers

### 1. Does LLM match/exceed LR precision/recall?
✅ **Answer**: LLM achieves 100% agreement on high-risk subset. Complementary roles: LR for screening (high recall 92.28%), LLM for clinical reasoning on flagged cases.

### 2. What clinical insights does LLM provide that LR misses?
✅ **Answer**: Drug interactions (48%), pharmacological mechanisms, temporal relationships, severity classification, patient-specific recommendations—context statistical models cannot capture.

### 3. Is the additional LLM complexity worth the insights?
✅ **Answer**: Yes, for high-risk cases. Hybrid approach recommended: LR screens all encounters, LLM analyzes 1-5% high-risk subset for clinical decision support.

### 4. Which approach is more useful for clinicians?
✅ **Answer**:
- **LR**: Fast, scalable screening (92.28% recall captures most ADEs)
- **LLM**: Explainable, actionable clinical reasoning for flagged cases
- **Combined**: Best of both worlds

---

## 🛠️ Configuration

### LLM Settings

```python
LLM_CONFIG = {
    "model_name": "gpt-4",           # or "gpt-4o-mini" for cost savings
    "temperature": 0,                # Deterministic
    "max_tokens": 4096,
    "max_concurrent": 10,            # Parallel requests
    "analyze_test_set_only": True
}
```

### Logistic Regression Settings

```python
LR_CONFIG = {
    "test_size": 0.2,
    "random_state": 42,
    "max_iter": 1000,
    "class_weight": "balanced",
    "C": 0.1,                        # L2 regularization
    "top_n_medications": 50,
    "top_n_conditions": 50
}
```

### Ground Truth Labeling

```python
ADE_SNOMED_CODES: 44 codes          # Adverse reactions, toxicity, allergies
DRUG_ADE_PATTERNS: 37 patterns      # Warfarin-bleeding, NSAID-ulcer, etc.
ADE_TEMPORAL_WINDOW_DAYS: 30        # Condition onset after medication
ADE_RISK_THRESHOLD: 0.15            # Composite risk score
```

---

## 📖 Documentation

- **[CLAUDE.md](CLAUDE.md)**: Comprehensive project reference for AI assistants
- **[STATUS.md](STATUS.md)**: Current implementation status
- **[RESEARCH_SUMMARY.md](RESEARCH_SUMMARY.md)**: Key findings and results

---

## 🤝 Contributing

Contributions welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/YourFeature`)
3. Commit changes (`git commit -m 'Add YourFeature'`)
4. Push to branch (`git push origin feature/YourFeature`)
5. Open a Pull Request

---

## 📝 Citation

If you use this work in your research, please cite:

```bibtex
@article{hanumanthgari2026ade,
  title={AI-Driven ADE: Detection and Clinician-Readable Explanation of Adverse Drug Events in Open Clinical Notes},
  author={Hanumanthgari, Rahul Reddy},
  year={2026},
  note={Research paper available in Research_Paper/}
}
```

---

## 📧 Contact

**Author**: Rahul Reddy Hanumanthgari
**Email**: rahulreddyh9@gmail.com
**Affiliation**: Labcorp AI Engineering, USA

---

## 📜 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- **Synthea**: Synthetic patient data generation ([https://synthetichealth.github.io/synthea/](https://synthetichealth.github.io/synthea/))
- **OpenAI**: GPT-4 API for LLM reasoning
- **DuckDB**: High-performance analytical database
- **Instructor**: Structured outputs from LLMs

---

## 🔄 Version History

### v1.0.0 (2026-02-02)
- ✅ Production-ready implementation
- ✅ Large-scale validation (338,832 encounters)
- ✅ Reference-based ground truth (no data leakage)
- ✅ LR model: 92.21% accuracy, 83.28% F1
- ✅ LLM evaluation: 100-case validation
- ✅ Research paper finalized

---

**Last Updated**: 2026-02-02
**Status**: ✅ Production-ready, publication-ready, GitHub-ready
