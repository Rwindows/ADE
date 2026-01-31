# ADE Detection Project Structure

## Final Project Structure

```
ADE/
├── data/                           # Shared data layer
│   ├── ade_database.db             # Main DuckDB database
│   ├── clinical_notes_by_encounter.csv
│   ├── ade_detection_dataset.csv
│   ├── ade_sample.csv
│   └── raw_synthea/                # Original Synthea data
│       └── output/
│           ├── csv/                # Structured EHR tables
│           └── text/               # Clinical notes
│
├── systems/                        # Two approaches for comparison
│   ├── llm_synthesis/              # LLM Pipeline (Main Focus)
│   │   ├── __init__.py
│   │   ├── llm_pipeline.py         # LangGraph orchestration
│   │   ├── pydantic_models.py      # Structured JSON schemas
│   │   └── prompt_templates.py     # LLM prompts
│   │
│   └── logistic_regression/        # ML Baseline
│       ├── __init__.py
│       └── lr_model.py             # Logistic regression model
│
├── comparative_study/              # Main Research: Compare both
│   ├── __init__.py
│   ├── comparison_engine.py        # Run both systems
│   ├── metrics_analysis.py         # Precision, recall, F1
│   └── visualization.py            # Charts for paper
│
├── predictive_analysis/            # Future: Advanced ML (not implemented)
│   └── (placeholder for Phase 2)
│
├── paper/                          # Research paper materials
│   └── charts/                     # Generated visualizations
│
├── shared/                         # Common utilities
│   ├── __init__.py
│   ├── config.py                   # Central configuration
│   ├── Ingestion.py                # Data ingestion script
│   ├── ade_database.py             # Database setup
│   ├── explore_ade_data.py         # Data exploration
│   └── query_ade.py                # Query tool
│
├── docs/                           # Documentation
│   ├── README.md                   # Main documentation
│   ├── PROJECT_STRUCTURE.md        # This file
│   ├── QUICK_START.md
│   ├── Clinicalnotes.md
│   └── (DuckDB demos)
│
├── run_analysis.py                 # Main entry point
├── pyproject.toml                  # Dependencies
└── venv/                           # Virtual environment
```

## Key Components

### 1. LLM Synthesis Pipeline (`systems/llm_synthesis/`)

**Purpose**: Generate nuanced ADE explanations using LLMs

**Files**:
- `llm_pipeline.py` - LangGraph workflow for ADE analysis
- `pydantic_models.py` - Structured output schemas (ADEAnalysisResult, etc.)
- `prompt_templates.py` - Clinical prompts for LLM

**Key Features**:
- LangGraph for orchestration
- Pydantic for structured JSON output
- Clinical context understanding
- Nuanced insights generation

### 2. Logistic Regression (`systems/logistic_regression/`)

**Purpose**: Statistical baseline for comparison

**Files**:
- `lr_model.py` - Feature engineering and model training

**Key Features**:
- One-hot encoding of medications/conditions
- Precision, recall, F1 metrics
- Feature importance analysis
- Cross-validation

### 3. Comparative Study (`comparative_study/`)

**Purpose**: Compare LLM vs LR and generate research findings

**Files**:
- `comparison_engine.py` - Run both systems, calculate agreement
- `metrics_analysis.py` - Detailed metrics comparison
- `visualization.py` - Generate paper charts

**Key Outputs**:
- Agreement rate between methods
- LLM-only vs LR-only detections
- Nuanced insights analysis
- Publication-ready visualizations

## How to Run

### Full Pipeline
```bash
python run_analysis.py --mode full
```

### Individual Components
```bash
# Logistic Regression only
python run_analysis.py --mode lr

# LLM only (requires OPENAI_API_KEY)
python run_analysis.py --mode llm --llm-limit 10

# Comparison analysis
python run_analysis.py --mode compare

# Generate visualizations
python run_analysis.py --mode viz
```

### Skip LLM (no API key)
```bash
python run_analysis.py --mode full --skip-llm
```

## Research Paper Flow

1. **Build Systems** → LLM pipeline + LR model
2. **Run Analysis** → Generate predictions from both
3. **Compare Results** → Metrics, agreement, nuance
4. **Visualize** → Charts for paper
5. **Write Paper** → Show LLM provides more nuance

## Key Research Questions

1. Does LLM match/exceed LR precision/recall?
2. What clinical insights does LLM provide that LR misses?
3. Is the additional LLM complexity worth the insights?
4. Which approach is more useful for clinicians?

## Dependencies

```toml
# Database
duckdb>=1.4.0
pandas>=1.5.0

# LLM Pipeline
langchain>=0.1.0
langchain-openai>=0.0.5
langgraph>=0.0.20
pydantic>=2.0.0

# ML
scikit-learn>=1.0.0

# Visualization
matplotlib>=3.5.0
seaborn>=0.12.0
```

## Environment Variables

```bash
export OPENAI_API_KEY='your-api-key'  # Required for LLM
export LLM_MODEL='gpt-4'              # Optional, default: gpt-4
```
