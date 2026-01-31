"""
Pydantic Models for ADE Detection
Structured JSON output schemas for LLM responses
"""

from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum
from datetime import date


class SeverityLevel(str, Enum):
    """ADE severity classification"""
    MILD = "mild"
    MODERATE = "moderate"
    SEVERE = "severe"
    LIFE_THREATENING = "life_threatening"
    UNKNOWN = "unknown"


class DrugInteraction(BaseModel):
    """Model for drug-drug interactions"""
    drug_1: str = Field(description="First drug in the interaction")
    drug_2: str = Field(description="Second drug in the interaction")
    interaction_type: str = Field(description="Type of interaction (e.g., synergistic, antagonistic)")
    risk_level: str = Field(description="Risk level of the interaction")
    clinical_significance: str = Field(description="Clinical significance of the interaction")


class AdverseEvent(BaseModel):
    """Model for a single adverse drug event"""
    event_description: str = Field(description="Description of the adverse event")
    suspected_drug: str = Field(description="Drug suspected to cause the event")
    onset_timing: Optional[str] = Field(default=None, description="When the event occurred relative to drug administration")
    severity: SeverityLevel = Field(description="Severity of the adverse event")
    evidence: str = Field(description="Evidence from clinical notes supporting this ADE")
    mechanism: Optional[str] = Field(default=None, description="Proposed mechanism of the adverse event")


class ADEAnalysisResult(BaseModel):
    """Complete ADE analysis result for a patient encounter"""
    patient_id: str = Field(description="Patient identifier")
    encounter_id: str = Field(description="Encounter identifier")
    encounter_date: str = Field(description="Date of the encounter")
    
    # ADE Detection
    ade_detected: bool = Field(description="Whether an ADE was detected")
    confidence_score: float = Field(description="Confidence score (0-100%) in ADE detection", ge=0, le=100)
    
    # Adverse Events
    adverse_events: List[AdverseEvent] = Field(default_factory=list, description="List of detected adverse events")
    
    # Drug Interactions
    drug_interactions: List[DrugInteraction] = Field(default_factory=list, description="Potential drug interactions")
    
    # Clinical Context
    medications_analyzed: List[str] = Field(description="List of medications analyzed")
    conditions_present: List[str] = Field(description="List of conditions present")
    
    # LLM Synthesis
    clinical_summary: str = Field(description="Summary of clinical findings")
    ade_explanation: str = Field(description="Detailed explanation of ADE findings")
    recommendations: List[str] = Field(default_factory=list, description="Clinical recommendations")
    
    # Nuance Analysis (what LR would miss)
    nuanced_insights: List[str] = Field(default_factory=list, description="Insights that require clinical reasoning")
    temporal_relationships: Optional[str] = Field(default=None, description="Temporal relationships between drugs and events")
    contextual_factors: Optional[str] = Field(default=None, description="Contextual factors affecting ADE risk")


class BatchAnalysisResult(BaseModel):
    """Results for batch ADE analysis"""
    total_encounters: int = Field(description="Total encounters analyzed")
    ade_detected_count: int = Field(description="Number of encounters with ADE detected")
    high_confidence_count: int = Field(description="Number of high confidence detections")
    results: List[ADEAnalysisResult] = Field(description="Individual analysis results")
    
    # Summary Statistics
    most_common_ades: List[str] = Field(default_factory=list, description="Most frequently detected ADEs")
    high_risk_drugs: List[str] = Field(default_factory=list, description="Drugs most associated with ADEs")


class ComparisonMetrics(BaseModel):
    """Metrics for comparing LLM vs Logistic Regression"""
    # LLM Metrics
    llm_ade_detected: int = Field(description="ADEs detected by LLM")
    llm_high_confidence: int = Field(description="High confidence LLM detections")
    
    # LR Metrics
    lr_ade_detected: int = Field(description="ADEs detected by Logistic Regression")
    lr_precision: float = Field(description="LR precision score")
    lr_recall: float = Field(description="LR recall score")
    lr_f1: float = Field(description="LR F1 score")
    
    # Comparison
    agreement_rate: float = Field(description="Rate of agreement between LLM and LR")
    llm_only_detections: int = Field(description="ADEs detected only by LLM")
    lr_only_detections: int = Field(description="ADEs detected only by LR")
    
    # Nuance Analysis
    nuanced_insights_count: int = Field(description="Number of nuanced insights from LLM")
    clinical_context_additions: int = Field(description="Clinical context additions by LLM")
