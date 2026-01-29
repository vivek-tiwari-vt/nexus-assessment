#!/usr/bin/env python3
"""
Docker Entrypoint for LLM-Based Utility Load Forecasting.

Outputs validation metrics and 24-hour forecasts in a clean format:

    Utility_1 - Validation Metrics:
    MAE: 613.22 | MAPE: 5.93% | RMSE: 731.94

    Utility_1 - Next 24h Forecast:
    2024-05-08 01:00: 10500.5 MW
    2024-05-08 02:00: 10234.2 MW
    ...
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

# Suppress verbose logging for cleaner output
logging.basicConfig(
    level=logging.WARNING,
    format="%(message)s",
)
logger = logging.getLogger(__name__)


def setup_environment() -> None:
    """Set up environment for clean output."""
    # Suppress HTTP request logs
    logging.getLogger("httpx").setLevel(logging.ERROR)
    logging.getLogger("urllib3").setLevel(logging.ERROR)
    logging.getLogger("google").setLevel(logging.ERROR)
    
    # Suppress our internal logs
    logging.getLogger("src").setLevel(logging.ERROR)


def create_forecasting_service():
    """Create the forecasting service with all dependencies."""
    from src.infrastructure.data.data_preparer import DataPreparationService
    from src.infrastructure.llm.client_chain import create_default_chain
    from src.infrastructure.parsing.response_parser import ForecastResponseParser
    from src.infrastructure.post_processing.pipeline import PostProcessingPipeline
    from src.infrastructure.prompts.builder import ForecastPromptBuilder
    from src.application.forecasting_service import ForecastingService
    
    return ForecastingService(
        data_preparer=DataPreparationService(),
        prompt_builder=ForecastPromptBuilder(),
        llm_client=create_default_chain(),
        response_parser=ForecastResponseParser(),
        post_processor=PostProcessingPipeline(),
    )


def run_utility_validation(
    utility_id: int,
    data_loader,
    forecasting_service,
    validation_service,
    max_windows: int,
) -> dict[str, Any]:
    """Run validation for a single utility and return results."""
    utility_name = f"Utility_{utility_id}"
    
    # Load data
    df = data_loader.load(utility_id)
    
    # Run validation
    results = validation_service.run_validation(
        forecasting_service=forecasting_service,
        df=df,
        utility_name=utility_name,
        max_windows=max_windows,
    )
    
    return {
        "utility_name": utility_name,
        "metrics": results.overall_metrics,
        "window_results": results.window_results,
        "df": df,
    }


def generate_next_24h_forecast(
    utility_name: str,
    df: pd.DataFrame,
    forecasting_service,
) -> tuple[list[datetime], list[float]]:
    """Generate next 24h forecast from the end of available data."""
    # Get the last timestamp in the data
    last_timestamp = df["timestamp"].max()
    
    # Forecast starts from the next hour
    forecast_start = last_timestamp + timedelta(hours=1)
    
    # Generate forecast
    result = forecasting_service.forecast(
        historical_data=df,
        target_timestamp=forecast_start,
        utility_name=utility_name,
    )
    
    # Create timestamps for the 24 hours
    timestamps = [forecast_start + timedelta(hours=i) for i in range(24)]
    loads = result.final_loads.tolist()
    
    return timestamps, loads


def print_utility_results(
    utility_name: str,
    metrics,
    timestamps: list[datetime],
    forecasts: list[float],
) -> None:
    """Print utility results in the requested format."""
    # Print validation metrics
    print(f"\n{'='*60}")
    print(f"{utility_name} - Validation Metrics:")
    print(f"MAE: {metrics.mae:.2f} | MAPE: {metrics.mape*100:.1f}% | RMSE: {metrics.rmse:.2f}")
    
    # Print next 24h forecast
    print(f"\n{utility_name} - Next 24h Forecast:")
    for ts, load in zip(timestamps, forecasts):
        print(f"{ts.strftime('%Y-%m-%d %H:%M')}: {load:.1f} MW")


def main():
    """Main entry point for Docker container."""
    parser = argparse.ArgumentParser(
        description="LLM-Based Utility Load Forecasting - Docker Output"
    )
    parser.add_argument(
        "--utility", "-u",
        type=int,
        choices=[1, 2, 3],
        help="Run for specific utility (default: all)",
    )
    parser.add_argument(
        "--windows", "-w",
        type=int,
        default=3,
        help="Number of validation windows (default: 3)",
    )
    parser.add_argument(
        "--data-dir", "-d",
        type=str,
        default=None,
        help="Data directory (default: ./data or /app/data)",
    )
    parser.add_argument(
        "--forecast-only",
        action="store_true",
        help="Skip validation, only generate 24h forecasts",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose logging",
    )
    
    args = parser.parse_args()
    
    # Setup environment
    if not args.verbose:
        setup_environment()
    else:
        logging.getLogger().setLevel(logging.INFO)
    
    # Import after logging setup
    from src.config import load_config
    from src.infrastructure.data.csv_loader import CSVDataLoader
    from src.application.validation_service import ValidationService
    
    # Load configuration
    config = load_config()
    
    # Check for API keys
    if not config.has_any_llm():
        print("ERROR: No LLM API key configured.", file=sys.stderr)
        print("Set OPENROUTER_API_KEY or GEMINI_API_KEY environment variable.", file=sys.stderr)
        sys.exit(1)
    
    # Determine data directory
    data_dir = Path(args.data_dir) if args.data_dir else config.data_dir
    
    # Create components
    try:
        data_loader = CSVDataLoader(data_dir)
        forecasting_service = create_forecasting_service()
        validation_service = ValidationService(
            context_hours=config.context_hours,
            forecast_hours=config.forecast_hours,
        )
    except Exception as e:
        print(f"ERROR: Failed to initialize: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Determine utilities to process
    if args.utility:
        utilities = [args.utility]
    else:
        utilities = data_loader.get_available_utilities()
    
    if not utilities:
        print("ERROR: No utilities found in data directory", file=sys.stderr)
        sys.exit(1)
    
    print("=" * 60)
    print("LLM-Based Utility Load Forecasting System")
    print("=" * 60)
    
    # Process each utility
    for utility_id in utilities:
        utility_name = f"Utility_{utility_id}"
        
        try:
            # Load data
            df = data_loader.load(utility_id)
            
            if args.forecast_only:
                # Skip validation, just generate forecast
                print(f"\nGenerating forecast for {utility_name}...", file=sys.stderr)
                
                # Use a simple placeholder for metrics
                class DummyMetrics:
                    mae = 0.0
                    mape = 0.0
                    rmse = 0.0
                
                metrics = DummyMetrics()
            else:
                # Run validation
                print(f"\nValidating {utility_name}...", file=sys.stderr)
                
                results = validation_service.run_validation(
                    forecasting_service=forecasting_service,
                    df=df,
                    utility_name=utility_name,
                    max_windows=args.windows,
                )
                metrics = results.overall_metrics
            
            # Generate next 24h forecast
            print(f"Generating 24h forecast for {utility_name}...", file=sys.stderr)
            timestamps, forecasts = generate_next_24h_forecast(
                utility_name, df, forecasting_service
            )
            
            # Print results
            print_utility_results(utility_name, metrics, timestamps, forecasts)
            
        except Exception as e:
            print(f"\nERROR processing {utility_name}: {e}", file=sys.stderr)
            if args.verbose:
                import traceback
                traceback.print_exc()
            continue
    
    print("\n" + "=" * 60)
    print("Forecasting complete.")
    print("=" * 60)


if __name__ == "__main__":
    main()
