"""
Configuration for ADE Detection Project
Central configuration for all modules
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Project paths
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
SYSTEMS_DIR = PROJECT_ROOT / "systems"
COMPARATIVE_DIR = PROJECT_ROOT / "comparative_study"
PAPER_DIR = PROJECT_ROOT / "paper"

# Database
DATABASE_PATH = DATA_DIR / "ade_database.db"
RAW_DATA_DIR = DATA_DIR / "raw_synthea"

# LLM Configuration
LLM_CONFIG = {
    "model_name": os.getenv("LLM_MODEL", "gpt-4"),
    "temperature": 0,
    "max_tokens": 4096,
    "api_key_env": "OPENAI_API_KEY",
    "limit": None if os.getenv("LLM_LIMIT", "None") == "None" else int(os.getenv("LLM_LIMIT")),
    "analyze_test_set_only": os.getenv("LLM_ANALYZE_TEST_SET_ONLY", "true").lower() == "true",
    "max_concurrent": int(os.getenv("LLM_MAX_CONCURRENT", "10"))  # Parallel requests for async processing
}

# Logistic Regression Configuration
LR_CONFIG = {
    "test_size": 0.2,
    "random_state": 42,
    "max_iter": 1000,
    "class_weight": "balanced",
    "top_n_medications": 50,
    "top_n_conditions": 50
}

# Visualization Configuration
VIZ_CONFIG = {
    "output_dir": PAPER_DIR / "charts",
    "dpi": 300,
    "style": "seaborn-v0_8-whitegrid",
    "figsize_default": (10, 6)
}

# ADE Detection Keywords
ADE_KEYWORDS = [
    "adverse",
    "reaction",
    "allerg",
    "toxic",
    "rash",
    "nausea",
    "vomit",
    "side effect"
]

def get_db_path() -> str:
    """Get database path as string"""
    return str(DATABASE_PATH)

def ensure_directories():
    """Ensure all required directories exist"""
    dirs = [
        DATA_DIR,
        SYSTEMS_DIR / "llm_synthesis",
        SYSTEMS_DIR / "logistic_regression",
        COMPARATIVE_DIR,
        PAPER_DIR / "charts",
        PROJECT_ROOT / "predictive_analysis"
    ]
    
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)
