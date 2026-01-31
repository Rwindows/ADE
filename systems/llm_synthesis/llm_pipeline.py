"""
LLM Pipeline for ADE Detection
Uses Instructor for better LLM handling and automatic Unicode handling, and Pydantic for structured output
"""

import os
import json
import asyncio
from typing import TypedDict, List, Optional, Dict
from datetime import datetime

import duckdb
import instructor
from openai import AsyncOpenAI, OpenAI
from pydantic import Field

from .pydantic_models import ADEAnalysisResult, BatchAnalysisResult
from .prompt_templates import SYSTEM_PROMPT, ADE_ANALYSIS_PROMPT
from shared.config import LLM_CONFIG

# Local imports
from .pydantic_models import (
    ADEAnalysisResult,
    AdverseEvent,
    DrugInteraction,
    SeverityLevel,
    BatchAnalysisResult
)


# State definition for LangGraph
class ADEState(TypedDict):
    """State for the ADE analysis pipeline"""
    patient_id: str
    encounter_id: str
    encounter_date: str
    gender: str
    age: int
    medications: str
    conditions: str
    allergies: str
    clinical_note: str
    analysis_result: Optional[dict]
    error: Optional[str]


class ADEPipeline:
    """Instructor-based pipeline for ADE detection"""
    
    def __init__(self, model_name: Optional[str] = None, max_concurrent: int = 10):
        """Initialize the pipeline with Instructor client"""
        # Initialize sync Instructor client
        self.client = instructor.from_openai(OpenAI(api_key=os.getenv("OPENAI_API_KEY")))
        # Initialize async Instructor client for parallel processing
        self.async_client = instructor.from_openai(AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY")))
        # Use model from .env via config, or override if provided
        self.model_name = model_name or LLM_CONFIG["model_name"]
        # Max concurrent requests
        self.max_concurrent = max_concurrent
    
    def _validate_result(self, state: ADEState) -> ADEState:
        """Validate the analysis result"""
        if state["analysis_result"]:
            # Ensure required fields are present
            result = state["analysis_result"]
            if not result.get("patient_id"):
                result["patient_id"] = state["patient_id"]
            if not result.get("encounter_id"):
                result["encounter_id"] = state["encounter_id"]
            if not result.get("encounter_date"):
                result["encounter_date"] = state["encounter_date"]
        
        return state
    
    def analyze_encounter(self, encounter_data: dict) -> ADEAnalysisResult:
        """Analyze a single encounter for ADEs using Instructor (sync)"""
        try:
            # Format the prompt
            prompt = ADE_ANALYSIS_PROMPT.format(
                patient_id=encounter_data.get("patient_id", ""),
                encounter_id=encounter_data.get("encounter_id", ""),
                encounter_date=str(encounter_data.get("encounter_date", "")),
                gender=encounter_data.get("gender", ""),
                age=encounter_data.get("age", 0),
                medications=encounter_data.get("medications", ""),
                conditions=encounter_data.get("conditions", ""),
                allergies=encounter_data.get("allergies", "") or "None reported",
                clinical_note=encounter_data.get("clinical_note", "") or "No clinical notes available"
            )
            
            # Use Instructor to get structured response
            result = self.client.chat.completions.create(
                model=self.model_name,
                response_model=ADEAnalysisResult,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                temperature=0,
                max_retries=2
            )
            
            return result
            
        except Exception as e:
            raise Exception(f"Analysis failed: {str(e)}")
    
    async def analyze_encounter_async(self, encounter_data: dict, idx: int, total: int) -> ADEAnalysisResult:
        """Analyze a single encounter for ADEs using Instructor (async)"""
        try:
            # Format the prompt
            prompt = ADE_ANALYSIS_PROMPT.format(
                patient_id=encounter_data.get("patient_id", ""),
                encounter_id=encounter_data.get("encounter_id", ""),
                encounter_date=str(encounter_data.get("encounter_date", "")),
                gender=encounter_data.get("gender", ""),
                age=encounter_data.get("age", 0),
                medications=encounter_data.get("medications", ""),
                conditions=encounter_data.get("conditions", ""),
                allergies=encounter_data.get("allergies", "") or "None reported",
                clinical_note=encounter_data.get("clinical_note", "") or "No clinical notes available"
            )
            
            # Use async Instructor to get structured response
            result = await self.async_client.chat.completions.create(
                model=self.model_name,
                response_model=ADEAnalysisResult,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                temperature=0,
                max_retries=2
            )
            
            # Real-time progress update
            ade_status = "✓ ADE" if result.ade_detected else "✗ No ADE"
            conf_score = f"{result.confidence_score:.1f}%"
            print(f"   [{idx}/{total}] {encounter_data.get('encounter_id', 'Unknown')[:20]}... | {ade_status} | Confidence: {conf_score}")
            
            return result
            
        except Exception as e:
            print(f"   [{idx}/{total}] Error analyzing encounter {encounter_data.get('encounter_id')}: {e}")
            raise Exception(f"Analysis failed: {str(e)}")
    
    async def analyze_batch_async(self, encounters: List[dict]) -> BatchAnalysisResult:
        """Analyze multiple encounters for ADEs in parallel (async)"""
        total = len(encounters)
        results = []
        
        # Create semaphore to limit concurrent requests
        semaphore = asyncio.Semaphore(self.max_concurrent)
        
        async def analyze_with_semaphore(encounter, idx):
            async with semaphore:
                return await self.analyze_encounter_async(encounter, idx, total)
        
        # Create tasks for all encounters
        tasks = [
            analyze_with_semaphore(encounter, idx)
            for idx, encounter in enumerate(encounters, 1)
        ]
        
        # Run all tasks concurrently
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Filter out exceptions and count results
        valid_results = []
        ade_count = 0
        high_confidence_count = 0
        
        for result in results:
            if isinstance(result, Exception):
                continue
            
            valid_results.append(result)
            
            if result.ade_detected:
                ade_count += 1
            if result.confidence_score >= 75:
                high_confidence_count += 1
        
        # Aggregate statistics
        all_ades = []
        drug_counts = {}
        
        for result in valid_results:
            for event in result.adverse_events:
                all_ades.append(event.event_description)
                drug = event.suspected_drug
                drug_counts[drug] = drug_counts.get(drug, 0) + 1
        
        # Get most common ADEs and high-risk drugs
        from collections import Counter
        ade_counter = Counter(all_ades)
        most_common_ades = [ade for ade, _ in ade_counter.most_common(10)]
        high_risk_drugs = [drug for drug, _ in Counter(drug_counts).most_common(10)]
        
        return BatchAnalysisResult(
            results=valid_results,
            total_encounters=len(valid_results),
            ade_detected_count=ade_count,
            high_confidence_count=high_confidence_count,
            most_common_ades=most_common_ades,
            high_risk_drugs=high_risk_drugs
        )
    
    def analyze_batch(self, encounters: List[dict]) -> BatchAnalysisResult:
        """Analyze multiple encounters for ADEs using async parallel processing"""
        # Always use async for parallel processing (8-10x faster)
        return asyncio.run(self.analyze_batch_async(encounters))


class DatabaseLoader:
    """Load patient data from DuckDB for analysis"""
    
    def __init__(self, db_path: str = "data/ade_database.db"):
        """Initialize database connection"""
        self.db_path = db_path
    
    def load_encounters(self, limit: Optional[int] = None) -> List[dict]:
        """Load encounters with medications for analysis"""
        conn = duckdb.connect(self.db_path, read_only=True)
        
        query = """
            SELECT 
                patient_id,
                encounter_id,
                encounter_date,
                GENDER as gender,
                DATE_DIFF('year', BIRTHDATE, encounter_date) as age,
                medications,
                conditions,
                allergies,
                clinical_note
            FROM ade_analysis
            WHERE medications IS NOT NULL
        """
        
        if limit:
            query += f" LIMIT {limit}"
        
        df = conn.execute(query).df()
        conn.close()
        
        return df.to_dict('records')
    
    def load_encounter_by_id(self, encounter_id: str) -> dict:
        """Load a specific encounter by ID"""
        conn = duckdb.connect(self.db_path, read_only=True)
        
        query = f"""
            SELECT 
                patient_id,
                encounter_id,
                encounter_date,
                GENDER as gender,
                DATE_DIFF('year', BIRTHDATE, encounter_date) as age,
                medications,
                conditions,
                allergies,
                clinical_note
            FROM ade_analysis
            WHERE encounter_id = '{encounter_id}'
        """
        
        df = conn.execute(query).df()
        conn.close()
        
        if len(df) == 0:
            raise ValueError(f"Encounter {encounter_id} not found")
        
        return df.to_dict('records')[0]


class ResultStorage:
    """Store LLM analysis results back to database"""
    
    def __init__(self, db_path: str = "data/ade_database.db"):
        """Initialize database connection"""
        self.db_path = db_path
        self._ensure_results_table()
    
    def _ensure_results_table(self):
        """Create results table if it doesn't exist"""
        conn = duckdb.connect(self.db_path)
        
        conn.execute("""
            CREATE SEQUENCE IF NOT EXISTS llm_results_seq START 1
        """)
        
        conn.execute("""
            CREATE TABLE IF NOT EXISTS llm_analysis_results (
                id INTEGER PRIMARY KEY DEFAULT nextval('llm_results_seq'),
                encounter_id VARCHAR,
                patient_id VARCHAR,
                analysis_timestamp TIMESTAMP,
                ade_detected BOOLEAN,
                confidence VARCHAR,
                adverse_events JSON,
                drug_interactions JSON,
                clinical_summary TEXT,
                ade_explanation TEXT,
                recommendations JSON,
                nuanced_insights JSON,
                raw_result JSON
            )
        """)
        
        conn.close()
    
    def store_result(self, result: ADEAnalysisResult):
        """Store a single analysis result (replaces existing record for clean slate)"""
        conn = duckdb.connect(self.db_path)
        
        # Delete existing record for this encounter (clean slate approach)
        conn.execute("""
            DELETE FROM llm_analysis_results 
            WHERE encounter_id = ?
        """, [result.encounter_id])
        
        # Insert new record
        conn.execute("""
            INSERT INTO llm_analysis_results (
                encounter_id, patient_id, analysis_timestamp,
                ade_detected, confidence, adverse_events,
                drug_interactions, clinical_summary, ade_explanation,
                recommendations, nuanced_insights, raw_result
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, [
            result.encounter_id,
            result.patient_id,
            datetime.now(),
            result.ade_detected,
            result.confidence_score,
            json.dumps([e.model_dump() for e in result.adverse_events]),
            json.dumps([i.model_dump() for i in result.drug_interactions]),
            result.clinical_summary,
            result.ade_explanation,
            json.dumps(result.recommendations),
            json.dumps(result.nuanced_insights),
            json.dumps(result.model_dump())
        ])
        
        conn.close()
    
    def store_batch_results(self, batch_result: BatchAnalysisResult):
        """Store batch analysis results"""
        for result in batch_result.results:
            self.store_result(result)
    
    def get_results(self, limit: Optional[int] = None) -> List[dict]:
        """Retrieve stored results"""
        conn = duckdb.connect(self.db_path, read_only=True)
        
        query = "SELECT * FROM llm_analysis_results ORDER BY analysis_timestamp DESC"
        if limit:
            query += f" LIMIT {limit}"
        
        df = conn.execute(query).df()
        conn.close()
        
        return df.to_dict('records')


def run_analysis(
    db_path: str = "data/ade_database.db",
    model_name: Optional[str] = None,
    limit: Optional[int] = None,
    store_results: bool = True,
    test_encounter_ids: Optional[List[str]] = None
) -> BatchAnalysisResult:
    """
    Main function to run ADE analysis pipeline
    
    Args:
        db_path: Path to the DuckDB database
        model_name: LLM model to use
        limit: Number of encounters to analyze (None for all)
        store_results: Whether to store results in database
    
    Returns:
        BatchAnalysisResult with all analysis results
    """
    print("=== ADE LLM Analysis Pipeline ===\n")
    
    # Load data
    print("1. Loading encounters from database...")
    loader = DatabaseLoader(db_path)
    
    if test_encounter_ids:
        # Analyze only specific test encounters (for fair LR comparison)
        encounters = []
        for enc_id in test_encounter_ids:
            try:
                encounters.append(loader.load_encounter_by_id(enc_id))
            except Exception as e:
                print(f"   Warning: Could not load encounter {enc_id}: {e}")
        print(f"   Loaded {len(encounters)} test encounters (matching LR test set)\n")
    else:
        # Analyze all encounters with medications
        encounters = loader.load_encounters(limit)
        print(f"   Loaded {len(encounters)} encounters\n")
    
    # Initialize pipeline
    print("2. Initializing LLM pipeline...")
    pipeline = ADEPipeline(model_name=model_name, max_concurrent=LLM_CONFIG["max_concurrent"])
    print(f"   Using model: {pipeline.model_name}")
    print(f"   Async processing: {LLM_CONFIG['max_concurrent']} concurrent requests\n")
    
    # Run analysis
    print("3. Running ADE analysis...")
    results = pipeline.analyze_batch(encounters)
    print(f"   Analyzed {results.total_encounters} encounters")
    print(f"   ADEs detected: {results.ade_detected_count}")
    print(f"   High confidence: {results.high_confidence_count}\n")
    
    # Store results
    if store_results:
        print("4. Storing results...")
        storage = ResultStorage(db_path)
        storage.store_batch_results(results)
        print("   Results stored in database\n")
    
    # Summary
    print("=== Analysis Complete ===")
    print(f"Most common ADEs: {results.most_common_ades}")
    print(f"High-risk drugs: {results.high_risk_drugs}")
    
    return results


if __name__ == "__main__":
    # Example usage
    import sys
    
    # Check for API key
    if not os.getenv("OPENAI_API_KEY"):
        print("Warning: OPENAI_API_KEY not set")
        print("Set it with: export OPENAI_API_KEY='your-key'")
        print("\nRunning in demo mode (no actual LLM calls)...")
        sys.exit(0)
    
    # Run analysis
    results = run_analysis(limit=5)
    
    # Print sample result
    if results.results:
        print("\n=== Sample Result ===")
        sample = results.results[0]
        print(f"Patient: {sample.patient_id}")
        print(f"ADE Detected: {sample.ade_detected}")
        print(f"Confidence: {sample.confidence_score}%")
        print(f"Summary: {sample.clinical_summary}")
