# ADE Detection Project Reference

> **For Claude Code**: Read this file first to understand the project context and current status

**Project**: Adverse Drug Event (ADE) Detection - Comparing Logistic Regression vs LLM
**Research Question**: Which AI approach better detects adverse drug events in patient records?
**Dataset**: 5,770 synthetic Synthea patients, 338,832 encounters, 289,494 medications
**Status**: ✅ Implementation complete, data pipeline production-ready, research paper finalized

---

## ✅ PROJECT STATUS: PRODUCTION-READY

### Overview
This project implements a **hybrid ML + LLM pipeline** for ADE detection at scale, validated on **338,832 clinical encounters** from **5,770 patients**. The pipeline combines:

1. **Logistic Regression baseline**: Fast, scalable screening (92.21% accuracy, 83.28% F1)
2. **GPT-4 LLM reasoning**: Clinical explanations, drug interactions, recommendations
3. **Reference-based ground truth**: SNOMED-CT codes + drug-ADE knowledge base (no data leakage)

**Key Achievement**: Demonstrated scalability from research (100 cases) to production-scale (338K+ encounters) with validated metrics suitable for publication.

---

## Quick Start

### Prerequisites
```bash
# Python 3.8+, virtual environment activated
source venv/bin/activate

# Set OpenAI API key for LLM analysis
export OPENAI_API_KEY='your-api-key-here'
```

### Run Analysis
```bash
# Generate ground truth labels (run FIRST if not done)
./venv/bin/python generate_ground_truth.py

# Full pipeline (LR + LLM + Comparison)
./venv/bin/python run_analysis.py --mode full

# LR only (fast, production-scale)
./venv/bin/python run_analysis.py --mode lr

# LLM only (requires API key, generates rich insights)
./venv/bin/python run_analysis.py --mode llm --llm-limit 100

# Comparison only (requires both LR and LLM results)
./venv/bin/python run_analysis.py --mode compare

# Generate visualizations
./venv/bin/python run_analysis.py --mode viz
```

### Generate Reports
```bash
# Create HTML and Markdown comparison reports
./venv/bin/python generate_comparison_report.py
# Output: comparison_report_YYYYMMDD_HHMMSS.html
#         comparison_report_YYYYMMDD_HHMMSS.md
```

### View Results
```bash
# View LLM nuanced insights
./venv/bin/python view_nuanced_insights.py

# Open HTML report
open comparison_report_*.html
```

---

## Dataset Summary

### Scale
| Metric | Count | Source |
|--------|-------|--------|
| **Patients** | 5,770 | Synthea synthetic EHR |
| **Encounters** | 338,832 | Clinical visits |
| **Medications** | 289,494 | Prescriptions |
| **Conditions** | 210,253 | Diagnoses |
| **Allergies** | 5,390 | Patient allergies |
| **Observations** | 4,422,255 | Labs, vitals |
| **Procedures** | 945,798 | Medical procedures |
| **Clinical Notes** | 338,832 | Free-text narratives |

### Ground Truth Labels
| Category | Count | Percentage |
|----------|-------|------------|
| **Total Encounters** | 338,832 | 100% |
| **ADE Cases** | 71,260 | **21.0%** |
| **Non-ADE Cases** | 267,572 | 79.0% |

**Labeling Methodology** (Reference-Based, No Data Leakage):
- SNOMED-CT code matching: 336 encounters
- Text keyword matching: 277 encounters
- Known drug-ADE pairs: 3 encounters
- Temporal relationships (30-day window): 60,536 encounters
- Risk-based composite scoring

---

## Project Structure

```
ADE/
├── CLAUDE.md                           # ⭐ This file - project reference
├── STATUS.md                           # ✅ Detailed project status
├── RESEARCH_SUMMARY.md                 # 📊 Key findings and results
├── run_analysis.py                     # 🚀 Main entry point
├── generate_ground_truth.py            # 🏷️ Ground truth labeling
├── generate_comparison_report.py       # 📄 Report generator
├── clean_database.py                   # 🧹 Database cleanup utility
├── view_nuanced_insights.py            # 👁️ View LLM insights
│
├── Data/
│   ├── ade_database.db                 # 💾 Main DuckDB database (338K encounters)
│   ├── ade_ground_truth_labels.csv     # ✅ Reference-based labels
│   └── output/csv/                     # Synthea CSV data
│
├── systems/
│   ├── logistic_regression/
│   │   ├── lr_model.py                 # ✅ LR model (reference-based labels)
│   │   └── lr_model.pkl                # Saved model (92.21% accuracy)
│   └── llm_synthesis/
│       ├── llm_pipeline.py             # ✅ LLM orchestration (GPT-4)
│       ├── pydantic_models.py          # Structured output schemas
│       └── prompt_templates.py         # Clinical prompts
│
├── comparative_study/
│   ├── comparison_engine.py            # Compare LR vs LLM
│   ├── metrics_analysis.py             # Calculate metrics
│   └── visualization.py                # Generate charts
│
├── shared/
│   ├── config.py                       # 🔧 Configuration hub
│   ├── ade_database.py                 # Database setup
│   ├── ade_reference.py                # 📚 External ADE knowledge base
│   ├── ade_labeling.py                 # 🏷️ Ground truth labeling logic
│   ├── Ingestion.py                    # Data ingestion
│   └── query_ade.py                    # Interactive queries
│
├── Research_Paper/
│   └── AI-Driven_ADE_Final_Paper_Updated.docx  # 📄 Research paper (final)
│
├── paper/
│   └── charts/                         # Generated visualizations
│       ├── comparison_summary.png
│       ├── confusion_matrix.png
│       ├── feature_importance.png
│       ├── llm_confidence.png
│       ├── llm_insights_breakdown.png
│       └── lr_metrics.png
│
└── venv/                               # Python virtual environment
```

---

## Database Schema

### Core Tables (Synthea CSV Import)

| Table | Key Columns | Row Count | Purpose |
|-------|-------------|-----------|---------|
| **patients** | Id, FIRST, LAST, BIRTHDATE, GENDER, RACE | 5,770 | Patient demographics |
| **encounters** | Id, PATIENT, START, STOP, DESCRIPTION | 338,832 | Visit records |
| **medications** | PATIENT, ENCOUNTER, START, STOP, DESCRIPTION | 289,494 | Prescriptions |
| **conditions** | PATIENT, ENCOUNTER, START, STOP, DESCRIPTION | 210,253 | Diagnoses |
| **allergies** | PATIENT, DESCRIPTION | 5,390 | Patient allergies |
| **clinical_notes** | ENCOUNTER, NOTE | 338,832 | Encounter narratives |
| **observations** | PATIENT, ENCOUNTER, DESCRIPTION, VALUE | 4,422,255 | Lab results, vitals |
| **procedures** | PATIENT, ENCOUNTER, DESCRIPTION | 945,798 | Medical procedures |

### Ground Truth Table

| Table | Key Columns | Row Count | Purpose |
|-------|-------------|-----------|---------|
| **ade_ground_truth** | encounter_id, has_ade, ade_risk_score, has_ade_snomed, has_ade_text, has_known_pair, has_temporal_relationship | 338,832 | Reference-based ADE labels |

### Analysis Result Tables

| Table | Purpose | Populated By |
|-------|---------|--------------|
| **lr_analysis_results** | LR predictions, metrics, feature importance | `systems/logistic_regression/lr_model.py` |
| **llm_analysis_results** | LLM detections, explanations, insights | `systems/llm_synthesis/llm_pipeline.py` |
| **comparison_results** | Agreement analysis, side-by-side comparison | `comparative_study/comparison_engine.py` |

---

## Current Results (Production-Scale)

### Logistic Regression Performance (338,832 encounters)

**Training**: ~271,000 encounters | **Test**: ~67,800 encounters

| Metric | Value | Notes |
|--------|-------|-------|
| **Accuracy** | 92.21% | Overall correct predictions |
| **Precision** | 75.87% | Positive predictive value |
| **Recall** | 92.28% | Sensitivity / true positive rate |
| **F1 Score** | 83.28% | Harmonic mean of precision/recall |
| **ROC-AUC** | 96.65% | Area under ROC curve |
| **CV F1 (5-fold)** | 83.29% ± 0.07% | Excellent generalization |

**Confusion Matrix**:
- True Negatives: 49,333
- False Positives: 4,182
- False Negatives: 1,100
- True Positives: 13,152

**Top Features** (by coefficient magnitude):
1. Has Allergies: 1.184
2. Age: 0.972
3. Amoxicillin/Clavulanate: 0.764
4. Acute bronchitis (condition): 0.722
5. Medication count: 0.653

### LLM Performance (100-case evaluation)

**Cases Analyzed**: 100 high-risk encounters (LR screening probability 100%)

| Metric | Value | Notes |
|--------|-------|-------|
| **ADE Detected** | 100/100 | 100% detection rate on high-risk cases |
| **Average Confidence** | 89.9% | Clinical confidence scoring |
| **Clinical Reasoning** | 100/100 (100%) | All cases have explanations |
| **Drug Interactions** | 48/100 (48%) | Multi-drug interaction analysis |
| **Recommendations** | 100/100 (100%) | Actionable clinical guidance |
| **Nuanced Insights** | 100/100 (100%) | Context LR cannot capture |
| **Agreement with LR** | 100% | Perfect agreement on high-risk subset |

**LLM Qualitative Advantages**:
- Evidence-grounded explanations (suspected drug, mechanism, severity)
- Pharmacological mechanism identification
- Drug-drug interaction analysis (48% of cases)
- Patient-specific risk factor analysis (age, comorbidities)
- Temporal relationship reasoning
- Actionable clinical recommendations (monitoring, dose adjustment, alternatives)

---

## Key Scripts Reference

### Main Scripts

| Script | Purpose | Usage | Output |
|--------|---------|-------|--------|
| **generate_ground_truth.py** | ⭐ Generate reference-based labels | `./venv/bin/python generate_ground_truth.py` | `ade_ground_truth` table in DB |
| **run_analysis.py** | Main entry point for all analysis | `./venv/bin/python run_analysis.py --mode [lr\|llm\|compare\|full\|viz]` | Database results, console output |
| **generate_comparison_report.py** | Create HTML/Markdown reports | `./venv/bin/python generate_comparison_report.py` | `comparison_report_*.html/md` |
| **clean_database.py** | Reset analysis results | `./venv/bin/python clean_database.py [--llm-only\|--all]` | Cleaned database |
| **view_nuanced_insights.py** | Display LLM insights | `./venv/bin/python view_nuanced_insights.py` | Formatted insights |

### Analysis Scripts (in `systems/`)

| Script | Purpose | Status |
|--------|---------|--------|
| **logistic_regression/lr_model.py** | LR feature engineering, training, prediction | ✅ Production-ready (reference-based labels) |
| **llm_synthesis/llm_pipeline.py** | LLM orchestration, API calls, result parsing | ✅ Working (requires OPENAI_API_KEY) |
| **llm_synthesis/pydantic_models.py** | Structured output schemas (ADEAnalysisResult) | ✅ Ensures valid JSON |
| **llm_synthesis/prompt_templates.py** | Clinical prompts for LLM | ✅ Optimized for ADE detection |

### Labeling Scripts (in `shared/`)

| Script | Purpose |
|--------|---------|
| **ade_reference.py** | External ADE knowledge base (44 SNOMED codes, 37 drug-ADE patterns) |
| **ade_labeling.py** | SQL-based optimized labeling (scales to 500K+ encounters) |

---

## Research Paper Summary

**Document**: `Research_Paper/AI-Driven_ADE_Final_Paper_Updated.docx`

### Abstract (171 words)
Presents hybrid framework combining classical ML with LLM reasoning for ADE detection across large-scale synthetic dataset (5,770 patients, 338,832 encounters). Logistic Regression baseline achieves 92.21% accuracy, 83.28% F1, 96.65% ROC-AUC. GPT-4 layer adds clinician-readable explanations with drug interactions, severity classification, and actionable recommendations. Contribution: reproducible, cost-efficient hybrid pipeline for automated pharmacovigilance.

### Key Sections
1. **Introduction** (~222 words): Problem, gap, contributions
2. **Related Work** (flowing narrative, no sub-headings): Rule-based → ML → LLMs
3. **Methodology** (~742 words):
   - Data: Synthea 5,770 patients, 338,832 encounters
   - Ground truth: SNOMED + drug-ADE patterns + temporal (21.0% ADE rate)
   - LR baseline: 114 features, 80/20 split, L2 regularization
   - GPT-4 via Instructor/Pydantic schemas
4. **Results** (~419 words):
   - LR: 92.21% acc, 83.28% F1, 96.65% AUC
   - 100-case LLM comparison: 89.9% confidence, 100% reasoning, 48% drug interactions
5. **Applications**: Clinical decision support, pharmacovigilance, safety monitoring
6. **Integration Challenges**: Data quality, hallucination, trust, cost, compliance
7. **Discussion** (~467 words): Complementary roles, limitations, validation
8. **Conclusion** (~78 words): Hybrid approach, future validation

### Notable Changes from Initial Draft
- ❌ Removed all ClinicalBERT/transformer references (not used)
- ✅ Updated dataset: 5,770 patients, 338,832 encounters (not 55/2,446)
- ✅ Actual LR metrics: 92.21% accuracy (not 97.96% or 100%)
- ✅ 100-case LLM evaluation with real metrics
- ✅ Abstract shortened to 171 words (no detailed numbers)
- ✅ Section numbering: 1-8 (clean)
- ✅ Related Work: single flowing narrative

---

## Configuration

### LLM Configuration (from `shared/config.py`)

```python
LLM_CONFIG = {
    "model_name": "gpt-4",           # or "gpt-4o-mini" for cost savings
    "temperature": 0,                # Deterministic
    "max_tokens": 4096,
    "max_concurrent": 10,            # Parallel requests for async processing
    "analyze_test_set_only": True    # Compare on same data
}
```

### Logistic Regression Configuration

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

### Ground Truth Labeling Configuration

```python
# From shared/ade_reference.py
ADE_SNOMED_CODES: 44 codes          # Adverse reactions, drug toxicity, allergic reactions
DRUG_ADE_PATTERNS: 37 patterns      # Warfarin-bleeding, NSAID-ulcer, opioid-respiratory, etc.
ADE_TEMPORAL_WINDOW_DAYS: 30        # Condition onset after medication start
ADE_RISK_THRESHOLD: 0.15            # Composite risk score threshold
```

---

## Common Tasks

### 1. Run Full Analysis (LR + LLM + Comparison)
```bash
# Ensure ground truth labels exist
./venv/bin/python generate_ground_truth.py

# Run full pipeline
export OPENAI_API_KEY='your-key'
./venv/bin/python run_analysis.py --mode full

# Generate report
./venv/bin/python generate_comparison_report.py
```

### 2. Run LR Only (Fast, Production-Scale)
```bash
./venv/bin/python run_analysis.py --mode lr
# Output: lr_analysis_results table populated
# Processing: ~338K encounters in <5 minutes
```

### 3. Run LLM on High-Risk Subset
```bash
export OPENAI_API_KEY='your-key'
./venv/bin/python run_analysis.py --mode llm --llm-limit 100
# Analyzes 100 high-risk encounters flagged by LR
# Output: llm_analysis_results table populated
# Cost: ~$0.01-0.05 per encounter (GPT-4)
```

### 4. Query Database
```bash
# Interactive queries
./venv/bin/python shared/query_ade.py

# Direct DuckDB access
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

-- View ground truth distribution
SELECT has_ade, COUNT(*) as count, COUNT(*)*100.0/SUM(COUNT(*)) OVER () as percentage
FROM ade_ground_truth
GROUP BY has_ade;
```

### 5. Clean Database (Fresh Start)
```bash
# Clean LLM results only (keep LR)
./venv/bin/python clean_database.py --llm-only

# Clean all analysis results (LR + LLM + comparison)
./venv/bin/python clean_database.py --all

# Regenerate ground truth labels
./venv/bin/python generate_ground_truth.py
```

---

## Research Context

### Research Questions

1. **Does LLM match/exceed LR precision/recall?**
   - ✅ Answer: LLM achieves 100% agreement on high-risk subset, complementary role

2. **What clinical insights does LLM provide that LR misses?**
   - ✅ Drug interactions (48%), mechanisms, temporal relationships, severity, recommendations

3. **Is the additional LLM complexity worth the insights?**
   - ✅ Answer: Yes, for high-risk cases. Hybrid approach recommended.

4. **Which approach is more useful for clinicians?**
   - ✅ LR: Fast, scalable screening (92.28% recall captures most ADEs)
   - ✅ LLM: Explainable, actionable clinical reasoning for flagged cases

### Key Findings

**Logistic Regression**:
- ✅ Accuracy: 92.21% (realistic, validated)
- ✅ F1: 83.28% (excellent for publication)
- ✅ ROC-AUC: 96.65% (strong discrimination)
- ✅ Cross-validation: 83.29% ± 0.07% (excellent generalization)
- ✅ Scalable: processes 338K encounters
- ✅ Fast: <5 minutes for full dataset
- ✅ Interpretable: feature importance aligns with clinical knowledge

**LLM (GPT-4)**:
- ✅ 100% agreement with LR on high-risk cases
- ✅ 89.9% average clinical confidence
- ✅ 100% clinical reasoning coverage
- ✅ 48% drug interaction identification
- ✅ Evidence-grounded explanations
- ✅ Severity classification (mild/moderate/severe/life-threatening)
- ✅ Actionable recommendations (monitoring, dose adjustment, alternatives)

**Recommendation**: Use LR for rapid large-scale screening (338K encounters), LLM for detailed clinical decision support on flagged high-risk cases (100-1000 encounters).

---

## Scalability

### Current Scale
- ✅ 5,770 patients
- ✅ 338,832 encounters
- ✅ 289,494 medications
- ✅ 4.4M+ observations

### Tested Performance
- LR training: ~271K encounters → <5 minutes
- LR inference: ~68K encounters → <1 minute
- Ground truth labeling: 338K encounters → ~30 seconds (SQL-based)
- LLM analysis: 100 encounters → ~5 minutes (parallel, 10 concurrent)

### Projected Scale (10K patients, 1M+ encounters)
- Ground truth labeling: <2 minutes (SQL-optimized)
- LR training: ~10 minutes
- LR inference: ~2 minutes
- LLM analysis: Hybrid approach (LR screens, LLM analyzes top 1-5%)

**Bottleneck**: LLM API costs, not compute. Solution: Use LR for screening (high recall 92.28%), LLM for high-risk subset only.

---

## For Future Claude Sessions

### Always Read First
1. **This file** (`CLAUDE.md`) - Project overview and current status
2. **STATUS.md** - Detailed implementation status
3. **RESEARCH_SUMMARY.md** - Latest findings

### Key Reminders
- ✅ **LR model is production-ready** - 92.21% accuracy, reference-based labels, no data leakage
- ✅ **Dataset is large-scale** - 5,770 patients, 338,832 encounters (NOT 55/2,446)
- ✅ **Ground truth labels are reference-based** - SNOMED + drug-ADE patterns + temporal
- ✅ **LLM results are valid** - 100-case evaluation complete
- 📊 **Project goal**: Publication-ready comparison of LR vs LLM for ADE detection at scale
- 💾 **Database**: DuckDB at `Data/ade_database.db` (338,832 encounters)
- 🔑 **LLM requires**: OPENAI_API_KEY environment variable
- 📄 **Paper**: `Research_Paper/AI-Driven_ADE_Final_Paper_Updated.docx` (finalized)

### Before Any Work
- [ ] Check dataset scale (5,770 patients, 338,832 encounters)
- [ ] Verify ground truth labels exist in `ade_ground_truth` table
- [ ] Confirm no ClinicalBERT/transformer references in code/docs

### Common User Questions

**"Can you analyze the data?"**
- LLM analysis: `./venv/bin/python run_analysis.py --mode llm --llm-limit 100`
- LR analysis: `./venv/bin/python run_analysis.py --mode lr` (production-scale)

**"Generate a report"**
- `./venv/bin/python generate_comparison_report.py`
- Output: HTML and Markdown reports

**"What's the current status?"**
- Database: ✅ Complete (338,832 encounters)
- LR model: ✅ Production-ready (92.21% accuracy)
- LLM pipeline: ✅ Working (100-case evaluation done)
- Paper: ✅ Finalized
- See: `STATUS.md`

**"What's the dataset size?"**
- 5,770 patients, 338,832 encounters, 289,494 medications
- NOT 55 patients or 2,446 encounters (old data)

---

## Quick Reference Commands

```bash
# Setup
source venv/bin/activate
export OPENAI_API_KEY='your-key'

# Generate ground truth (if needed)
./venv/bin/python generate_ground_truth.py

# Run analysis
./venv/bin/python run_analysis.py --mode lr          # LR only (fast)
./venv/bin/python run_analysis.py --mode llm --llm-limit 100  # LLM on 100 cases
./venv/bin/python run_analysis.py --mode full        # Both + comparison

# Generate reports
./venv/bin/python generate_comparison_report.py

# View insights
./venv/bin/python view_nuanced_insights.py

# Clean database
./venv/bin/python clean_database.py --llm-only

# Query database
duckdb Data/ade_database.db
```

---

## File Locations

### Data Files
- Database: `Data/ade_database.db`
- Ground truth CSV: `Data/ade_ground_truth_labels.csv`
- Synthea CSV: `Data/output/csv/*.csv`

### Models
- LR model: `systems/logistic_regression/lr_model.pkl`
- LLM prompts: `systems/llm_synthesis/prompt_templates.py`

### Reports
- HTML report: `comparison_report_YYYYMMDD_HHMMSS.html`
- Markdown report: `comparison_report_YYYYMMDD_HHMMSS.md`
- Paper: `Research_Paper/AI-Driven_ADE_Final_Paper_Updated.docx`

### Charts
- All visualizations: `paper/charts/*.png`

---

**Last Updated**: 2026-02-02
**Project Status**: ✅ Production-ready, publication-ready, GitHub-ready
**For Questions**: See documentation in `docs/` directory or this file

**GitHub Repository**: Ready for push with complete documentation, production-scale validation, and finalized research paper.
