# Recommended Workflow for ADE Detection Research

## Critical Issue Identified

Your current LR model has **data leakage**: the target variable (`has_ade`) is created from the same features used for training, resulting in artificially perfect performance (100% accuracy).

## Corrected Workflow: Data → Implementation → Training

### Phase 1: Obtain Ground Truth Labels

#### Option A: Extract from Synthea Output (Recommended)
Synthea generates realistic adverse events. Extract them:

```python
import duckdb
import pandas as pd

conn = duckdb.connect('data/ade_database.db')

# Find conditions that appeared AFTER medication started
# These are potential ADEs with temporal causality
ades = conn.execute("""
    SELECT
        m.ENCOUNTER,
        m.DESCRIPTION as medication,
        m.START as med_start,
        c.DESCRIPTION as adverse_condition,
        c.START as condition_start,
        DATE_DIFF('day', m.START, c.START) as days_after_med
    FROM medications m
    JOIN conditions c ON m.PATIENT = c.PATIENT
    WHERE c.START > m.START
        AND DATE_DIFF('day', m.START, c.START) <= 90
        AND c.DESCRIPTION NOT IN (
            'Medication review due',
            'Full-time employment',
            'Part-time employment',
            'Stress'
        )
    ORDER BY m.ENCOUNTER, days_after_med
""").df()

# Label encounters with temporal ADEs as positive
encounters_with_ade = ades['ENCOUNTER'].unique()
```

#### Option B: Use Known Drug-Condition Pairs
```python
# Define known ADE patterns from medical literature
known_ades = {
    'Lisinopril': ['Hyperkalemia', 'Angioedema', 'Dry cough'],
    'Cisplatin': ['Nephrotoxicity', 'Ototoxicity', 'Neuropathy'],
    'Hydrochlorothiazide': ['Hypokalemia', 'Hyperglycemia'],
    # Add more from FDA Adverse Event Reporting System (FAERS)
}

# Label based on these patterns
```

#### Option C: Generate More Synthea Data with Better Parameters
```bash
# Modify Synthea configuration to:
# 1. Increase population size (500-1000 patients)
# 2. Enable specific modules with known ADEs
# 3. Increase temporal resolution
./run_synthea -s 42 -p 1000 Massachusetts
```

### Phase 2: Proper Data Split BEFORE Any Analysis

```python
from sklearn.model_selection import train_test_split

# Get all encounters with ground truth labels
encounters_df = get_labeled_encounters()  # From Phase 1

# Split at PATIENT level (not encounter level!)
# This prevents data leakage from same patient
unique_patients = encounters_df['patient_id'].unique()
train_patients, test_patients = train_test_split(
    unique_patients,
    test_size=0.2,
    random_state=42,
    stratify=encounters_df.groupby('patient_id')['has_ade'].max()
)

# Create train/test datasets
train_df = encounters_df[encounters_df['patient_id'].isin(train_patients)]
test_df = encounters_df[encounters_df['patient_id'].isin(test_patients)]

# Save these splits
train_df.to_csv('data/train_encounters.csv')
test_df.to_csv('data/test_encounters.csv')
```

### Phase 3: Fix Feature Engineering (NO Target Leakage)

```python
class ADEFeatureEngineering:
    def create_features(self, encounters_df):
        """Create features WITHOUT looking at the target"""

        features = {
            # Demographics (collected BEFORE outcome)
            'age': encounters_df['age'],
            'gender': encounters_df['gender'],
            'race': encounters_df['race'],

            # Medication features
            'medication_count': encounters_df.groupby('encounter_id')['medication'].count(),
            'high_risk_meds': encounters_df['medication'].isin(HIGH_RISK_MEDS).sum(),

            # One-hot encoded medications (top 50)
            # ... medication dummies

            # Condition features (PRIOR conditions only)
            'chronic_condition_count': get_prior_conditions(encounters_df),

            # Allergy indicator
            'has_allergies': encounters_df['has_allergies'],

            # Risk scores (from established scoring systems)
            'polypharmacy_risk': (medication_count >= 5).astype(int),
            'elderly': (age >= 65).astype(int)
        }

        # DO NOT create target here!
        return pd.DataFrame(features)
```

### Phase 4: Train with Proper Validation

```python
def train_lr_model(train_df, test_df):
    """Train LR model with proper separation"""

    # 1. Create features from training data
    feature_eng = ADEFeatureEngineering()
    X_train = feature_eng.fit_transform(train_df)
    y_train = train_df['has_ade']  # Ground truth from Phase 1

    # 2. Transform test data (using training statistics)
    X_test = feature_eng.transform(test_df)
    y_test = test_df['has_ade']

    # 3. Train with proper regularization
    model = LogisticRegression(
        C=1.0,  # Start with moderate regularization
        class_weight='balanced',
        max_iter=1000,
        random_state=42
    )
    model.fit(X_train, y_train)

    # 4. Evaluate on held-out test set
    y_pred = model.predict(X_test)
    y_pred_proba = model.predict_proba(X_test)[:, 1]

    metrics = {
        'accuracy': accuracy_score(y_test, y_pred),
        'precision': precision_score(y_test, y_pred),
        'recall': recall_score(y_test, y_pred),
        'f1': f1_score(y_test, y_pred),
        'roc_auc': roc_auc_score(y_test, y_pred_proba)
    }

    return model, metrics
```

### Phase 5: Train LLM on Same Test Set

```python
def compare_with_llm(test_df):
    """Run LLM on SAME test encounters as LR"""

    # Use the test encounter IDs from Phase 2
    test_encounter_ids = test_df['encounter_id'].tolist()

    # Run LLM pipeline
    llm_results = run_llm_analysis(
        encounter_ids=test_encounter_ids,
        store_results=True
    )

    # Now both models are evaluated on same data
    return llm_results
```

## Expected Realistic Performance

With proper ground truth and no data leakage:

```
Logistic Regression (Expected):
- Accuracy: 70-85%
- Precision: 30-60% (many false positives)
- Recall: 40-70% (will miss some ADEs)
- F1: 35-65%

LLM (Expected):
- Similar accuracy: 70-85%
- Higher precision: 50-75% (better context understanding)
- Variable recall: 30-60% (may be more conservative)
- Rich qualitative insights
```

## Action Plan

1. **Immediate**: Fix data leakage
   - [ ] Implement Phase 1: Get ground truth labels
   - [ ] Create proper train/test splits

2. **Short-term**: Retrain models
   - [ ] Fix feature engineering (no target leakage)
   - [ ] Train LR on clean data
   - [ ] Evaluate on held-out test set

3. **Compare**: Run LLM on same test set
   - [ ] Use same encounter IDs
   - [ ] Generate comparison metrics

4. **Validate**: Check for remaining issues
   - [ ] Verify metrics make sense (not 100%)
   - [ ] Check class balance
   - [ ] Validate temporal ordering

## Key Principles

1. **Never create target from features** - Use real labels or external sources
2. **Split early** - Separate train/test BEFORE any analysis
3. **Patient-level splits** - Prevent leakage from same patient
4. **Temporal validity** - Ensure features exist BEFORE outcome
5. **External validation** - Test on completely held-out data

## Resources

- FDA FAERS Database: https://fis.fda.gov/extensions/FPD-QDE-FAERS/FPD-QDE-FAERS.html
- MIMIC-III: https://mimic.mit.edu/
- Drug-ADE databases: SIDER, ADReCS
