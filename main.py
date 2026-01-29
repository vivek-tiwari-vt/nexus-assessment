#!/usr/bin/env python3
"""
LLM-Based Utility Load Forecasting System

A research-backed implementation using DeepSeek R1 32B with advanced
prompt engineering and post-processing.

Usage:
    python main.py                          # Run all utilities
    python main.py --utility 1              # Run single utility
    python main.py --windows 5              # Limit validation windows
    python main.py --output results.json    # Custom output file
    python main.py --report                 # Generate report with plots
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.config import load_config
from src.infrastructure.data.csv_loader import CSVDataLoader
from src.infrastructure.data.data_preparer import DataPreparationService
from src.infrastructure.llm.client_chain import create_default_chain
from src.infrastructure.parsing.response_parser import ForecastResponseParser
from src.infrastructure.post_processing.pipeline import PostProcessingPipeline
from src.infrastructure.prompts.builder import ForecastPromptBuilder
from src.infrastructure.plotting.plots import PlotGenerator, PlotConfig
from src.infrastructure.plotting.report import ReportGenerator, ReportConfig
from src.application.forecasting_service import ForecastingService
from src.application.validation_service import ValidationService, ValidationResult

# Setup logging - also write to file
log_dir = Path("outputs")
log_dir.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(log_dir / "pipeline.log", mode="w"),
    ],
)
logger = logging.getLogger(__name__)


def create_forecasting_service() -> ForecastingService:
    """Create and wire the forecasting service with all dependencies.
    
    This is the composition root - where all dependencies are assembled.
    Following Dependency Injection pattern.
    """
    logger.info("Initializing forecasting service...")
    
    # Create infrastructure components
    data_preparer = DataPreparationService()
    prompt_builder = ForecastPromptBuilder()
    llm_chain = create_default_chain()
    response_parser = ForecastResponseParser()
    post_processor = PostProcessingPipeline()
    
    # Compose the service
    return ForecastingService(
        data_preparer=data_preparer,
        prompt_builder=prompt_builder,
        llm_client=llm_chain,
        response_parser=response_parser,
        post_processor=post_processor,
    )


def run_utility_validation(
    utility_id: int,
    data_loader: CSVDataLoader,
    forecasting_service: ForecastingService,
    validation_service: ValidationService,
    max_windows: int | None = None,
) -> dict[str, Any]:
    """Run validation for a single utility.
    
    Args:
        utility_id: Utility to validate
        data_loader: Data loader instance
        forecasting_service: Forecasting service instance
        validation_service: Validation service instance
        max_windows: Maximum number of validation windows
        
    Returns:
        Dictionary with results including plot data
    """
    utility_name = f"Utility_{utility_id}"
    logger.info(f"\n{'='*60}")
    logger.info(f"Starting validation for {utility_name}")
    logger.info(f"{'='*60}")
    
    # Load data
    df = data_loader.load(utility_id)
    logger.info(f"Loaded {len(df)} rows")
    
    # Run validation
    results = validation_service.run_validation(
        forecasting_service=forecasting_service,
        df=df,
        utility_name=utility_name,
        max_windows=max_windows,
    )
    
    # Collect data for plots
    all_actual = []
    all_forecast = []
    all_errors = []
    all_timestamps = []
    all_confidence = []
    
    windows_data = []
    for w in results.window_results:
        # Window-level data for plots
        n_points = len(w.actual_loads)
        timestamps = pd.date_range(
            start=w.window_start,
            periods=n_points,
            freq="h"
        ).tolist()
        
        window_data = {
            "index": w.window_index,
            "start": w.window_start.isoformat(),
            "metrics": w.metrics.to_dict(),
            "timestamps": [t.isoformat() for t in timestamps],
            "actual": w.actual_loads.tolist(),
            "forecast": w.predicted_loads.tolist(),
            "confidence": [80.0] * n_points,  # Default confidence
            "r_squared": w.metrics.r_squared,
            "r2": w.metrics.r_squared,
            "mae": w.metrics.mae,
        }
        windows_data.append(window_data)
        
        # Collect for aggregate analysis
        all_actual.extend(w.actual_loads.tolist())
        all_forecast.extend(w.predicted_loads.tolist())
        all_errors.extend((w.predicted_loads - w.actual_loads).tolist())
        all_timestamps.extend(timestamps)
        all_confidence.extend([80.0] * n_points)
    
    # Create DataFrame for plots
    all_forecasts_df = pd.DataFrame({
        'timestamp': all_timestamps,
        'forecast': all_forecast,
        'actual': all_actual,
        'error': all_errors,
        'confidence': all_confidence,
        'window_index': sum([[i] * len(w.actual_loads) for i, w in enumerate(results.window_results)], []),
    })
    
    all_actuals_df = pd.DataFrame({
        'timestamp': all_timestamps,
        'load': all_actual,
    })
    
    # Format results
    return {
        "utility_id": utility_id,
        "utility_name": utility_name,
        "metrics": results.overall_metrics.to_dict(),
        "n_windows": results.n_windows,
        "windows": windows_data,
        # For plotting
        "mae": results.overall_metrics.mae,
        "mape": results.overall_metrics.mape,
        "rmse": results.overall_metrics.rmse,
        "r_squared": results.overall_metrics.r_squared,
        "r2": results.overall_metrics.r_squared,
        "all_forecasts": all_forecasts_df,
        "all_actuals": all_actuals_df,
        "all_errors": np.array(all_errors),
        "all_timestamps": pd.Series(all_timestamps),
    }


def generate_plots_and_report(
    all_results: list[dict[str, Any]],
    config: Any,
    improvement_history: list[dict[str, Any]] | None = None,
) -> tuple[list[Path], Path]:
    """Generate plots and markdown report.
    
    Args:
        all_results: Results from all utilities
        config: Application configuration
        improvement_history: Optional improvement journey data
        
    Returns:
        Tuple of (plot_files, report_path)
    """
    logger.info("\n" + "="*60)
    logger.info("GENERATING PLOTS AND REPORT")
    logger.info("="*60)
    
    # Convert results to format expected by plot generator
    validation_results = {}
    for result in all_results:
        name = result["utility_name"]
        validation_results[name] = {
            "mae": result.get("mae", result["metrics"]["mae"]),
            "mape": result.get("mape", result["metrics"]["mape"]),
            "rmse": result.get("rmse", result["metrics"]["rmse"]),
            "r_squared": result.get("r_squared", result["metrics"]["r_squared"]),
            "r2": result.get("r2", result["metrics"]["r_squared"]),
            "n_windows": result["n_windows"],
            "windows": result["windows"],
            "all_forecasts": result.get("all_forecasts", pd.DataFrame()),
            "all_actuals": result.get("all_actuals", pd.DataFrame()),
            "all_errors": result.get("all_errors", np.array([])),
            "all_timestamps": result.get("all_timestamps", pd.Series()),
        }
    
    # Generate plots
    plot_config = PlotConfig(output_dir=config.output_dir / "plots")
    plot_generator = PlotGenerator(plot_config)
    
    plot_files = plot_generator.generate_all(
        validation_results=validation_results,
        improvement_history=improvement_history,
    )
    
    # Generate report
    report_config = ReportConfig(output_dir=config.output_dir)
    report_generator = ReportGenerator(report_config)
    
    run_metadata = {
        "model": "DeepSeek R1 Distill Qwen 32B",
        "temperature": 0.6,
        "max_tokens": 4096,
        "utilities": [r["utility_name"] for r in all_results],
        "windows": sum(r["n_windows"] for r in all_results),
    }
    
    report_path = report_generator.generate(
        validation_results=validation_results,
        improvement_history=improvement_history,
        plot_files=plot_files,
        run_metadata=run_metadata,
    )
    
    return plot_files, report_path


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="LLM-Based Utility Load Forecasting System"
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
        default=None,
        help="Maximum validation windows per utility",
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        default=None,
        help="Output file for results (JSON)",
    )
    parser.add_argument(
        "--data-dir", "-d",
        type=str,
        default=None,
        help="Data directory (default: ./data)",
    )
    parser.add_argument(
        "--report", "-r",
        action="store_true",
        help="Generate plots and markdown report",
    )
    parser.add_argument(
        "--no-report",
        action="store_true",
        help="Skip report generation (run validation only)",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose logging",
    )
    
    args = parser.parse_args()
    
    # Configure logging
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Load configuration
    config = load_config()
    
    # Check for API keys
    if not config.has_any_llm():
        logger.error(
            "No LLM API key configured. "
            "Set OPENROUTER_API_KEY or GEMINI_API_KEY environment variable."
        )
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
        logger.error(f"Failed to initialize: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)
    
    # Determine utilities to process
    if args.utility:
        utilities = [args.utility]
    else:
        utilities = data_loader.get_available_utilities()
    
    if not utilities:
        logger.error("No utilities found in data directory")
        sys.exit(1)
    
    logger.info(f"Processing utilities: {utilities}")
    
    # Run validation
    all_results = []
    
    for utility_id in utilities:
        try:
            results = run_utility_validation(
                utility_id=utility_id,
                data_loader=data_loader,
                forecasting_service=forecasting_service,
                validation_service=validation_service,
                max_windows=args.windows or config.max_validation_windows,
            )
            all_results.append(results)
            
            # Print summary
            metrics = results["metrics"]
            logger.info(
                f"\n{results['utility_name']} Results:\n"
                f"  MAE:  {metrics['mae']:,.2f} MW\n"
                f"  MAPE: {metrics['mape']:.2%}\n"
                f"  RMSE: {metrics['rmse']:,.2f} MW\n"
                f"  R²:   {metrics['r_squared']:.4f}"
            )
            
        except Exception as e:
            logger.error(f"Failed to process Utility {utility_id}: {e}")
            if args.verbose:
                import traceback
                traceback.print_exc()
            continue
    
    if not all_results:
        logger.error("No utilities processed successfully")
        sys.exit(1)
    
    # Save results (JSON-serializable version)
    output_file = args.output or str(config.output_dir / "results.json")
    Path(output_file).parent.mkdir(parents=True, exist_ok=True)
    
    # Create JSON-serializable results
    json_results = []
    for result in all_results:
        json_result = {
            "utility_id": result["utility_id"],
            "utility_name": result["utility_name"],
            "metrics": result["metrics"],
            "n_windows": result["n_windows"],
            "windows": [
                {
                    "index": w["index"],
                    "start": w["start"],
                    "metrics": w["metrics"],
                }
                for w in result["windows"]
            ],
        }
        json_results.append(json_result)
    
    with open(output_file, "w") as f:
        json.dump(
            {
                "timestamp": datetime.now().isoformat(),
                "utilities": json_results,
            },
            f,
            indent=2,
        )
    
    logger.info(f"\nResults saved to {output_file}")
    
    # Generate plots and report (default: yes, unless --no-report)
    if not args.no_report:
        try:
            # Define improvement history (can be customized)
            improvement_history = [
                {"name": "Baseline\n(Initial)", "mae": 990.87, "mape": 0.0977, "rmse": 1227.82, "r2": -0.50},
                {"name": "Priority\nFixes", "mae": 843.49, "mape": 0.0833, "rmse": 997.84, "r2": -0.03},
                {"name": "R² Correction", "mae": 606.73, "mape": 0.0588, "rmse": 697.99, "r2": 0.57},
                {"name": "Quick Wins", "mae": 551.13, "mape": 0.0536, "rmse": 651.99, "r2": 0.63},
            ]
            
            # Add current run as final version
            if all_results:
                avg_mae = sum(r["metrics"]["mae"] for r in all_results) / len(all_results)
                avg_mape = sum(r["metrics"]["mape"] for r in all_results) / len(all_results)
                avg_rmse = sum(r["metrics"]["rmse"] for r in all_results) / len(all_results)
                avg_r2 = sum(r["metrics"]["r_squared"] for r in all_results) / len(all_results)
                
                improvement_history.append({
                    "name": "Current Run",
                    "mae": avg_mae,
                    "mape": avg_mape,
                    "rmse": avg_rmse,
                    "r2": avg_r2,
                })
            
            plot_files, report_path = generate_plots_and_report(
                all_results=all_results,
                config=config,
                improvement_history=improvement_history,
            )
            
            logger.info(f"\nGenerated {len(plot_files)} plots")
            logger.info(f"Report saved to: {report_path}")
            
        except Exception as e:
            logger.error(f"Failed to generate plots/report: {e}")
            if args.verbose:
                import traceback
                traceback.print_exc()
    
    # Print overall summary
    print("\n" + "="*60)
    print("OVERALL SUMMARY")
    print("="*60)
    
    for result in all_results:
        m = result["metrics"]
        print(f"\n{result['utility_name']}:")
        print(f"  MAE:  {m['mae']:>10,.2f} MW")
        print(f"  MAPE: {m['mape']*100:>10.2f}%")
        print(f"  RMSE: {m['rmse']:>10,.2f} MW")
        print(f"  R²:   {m['r_squared']:>10.4f}")
    
    # Print target assessment
    print("\n" + "-"*60)
    print("TARGET ASSESSMENT")
    print("-"*60)
    
    avg_mae = sum(r["metrics"]["mae"] for r in all_results) / len(all_results)
    avg_mape = sum(r["metrics"]["mape"] for r in all_results) / len(all_results)
    avg_r2 = sum(r["metrics"]["r_squared"] for r in all_results) / len(all_results)
    
    mae_status = "✓ PASS" if avg_mae < 1200 else "✗ FAIL"
    mape_status = "✓ PASS" if avg_mape < 0.07 else "✗ FAIL"
    r2_status = "✓ PASS" if avg_r2 > 0.70 else "✗ FAIL"
    
    print(f"\n  MAE  < 1,200 MW:  {mae_status} ({avg_mae:,.2f} MW)")
    print(f"  MAPE < 7%:        {mape_status} ({avg_mape*100:.2f}%)")
    print(f"  R²   > 0.70:      {r2_status} ({avg_r2:.4f})")
    
    print("\n" + "="*60)
    
    if not args.no_report:
        print(f"\n📊 Report: outputs/report.md")
        print(f"📈 Plots:  outputs/plots/")
    
    print()


if __name__ == "__main__":
    main()
