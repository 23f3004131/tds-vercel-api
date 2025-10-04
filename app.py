from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict
import json
import numpy as np
from pathlib import Path

app = FastAPI()

# Enable CORS for all origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# Pydantic models
class MetricsRequest(BaseModel):
    regions: List[str]
    threshold_ms: float

class RegionMetrics(BaseModel):
    region: str
    avg_latency: float
    p95_latency: float
    avg_uptime: float
    breaches: int

class MetricsResponse(BaseModel):
    regions: List[RegionMetrics]

# Load latency data
def load_latency_data():
    """Load the latency data from JSON file."""
    data_file = Path(__file__).parent / "q-vercel-latency.json"
    with open(data_file, 'r') as f:
        return json.load(f)

# Calculate metrics per region
def calculate_region_metrics(data: List[dict], regions: List[str], threshold_ms: float) -> List[RegionMetrics]:
    """Calculate metrics for each requested region."""
    results = []
    
    for region in regions:
        # Filter data for this region
        region_data = [record for record in data if record['region'] == region]
        
        if not region_data:
            # If no data for region, return zeros
            results.append(RegionMetrics(
                region=region,
                avg_latency=0.0,
                p95_latency=0.0,
                avg_uptime=0.0,
                breaches=0
            ))
            continue
        
        # Extract metrics
        latencies = [record['latency_ms'] for record in region_data]
        uptimes = [record['uptime_pct'] for record in region_data]
        
        # Calculate metrics
        avg_latency = np.mean(latencies)
        p95_latency = np.percentile(latencies, 95)
        avg_uptime = np.mean(uptimes)
        breaches = sum(1 for latency in latencies if latency > threshold_ms)
        
        results.append(RegionMetrics(
            region=region,
            avg_latency=round(avg_latency, 2),
            p95_latency=round(p95_latency, 2),
            avg_uptime=round(avg_uptime, 3),
            breaches=breaches
        ))
    
    return results

@app.get("/")
def read_root():
    return {"message": "Hello, World!"}

@app.post("/metrics", response_model=MetricsResponse)
def get_metrics(request: MetricsRequest):
    """Get per-region metrics based on requested regions and threshold."""
    # Load data
    data = load_latency_data()
    
    # Calculate metrics
    regions_metrics = calculate_region_metrics(data, request.regions, request.threshold_ms)
    
    return MetricsResponse(regions=regions_metrics)

