"""
Plot Generation Module - Creates all visualization plots.

Implements SOLID principles:
- SRP: Each plotting function has single responsibility
- OCP: PlotConfig allows extension without modification
- DIP: Uses abstractions (DataFrames, dicts) not concrete implementations
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend to avoid issues
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import pandas as pd
import seaborn as sns

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PlotConfig:
    """Configuration for plot styling.
    
    Single Responsibility: Only holds plot configuration.
    """
    
    figure_dpi: int = 300
    font_family: str = "sans-serif"
    font_size: int = 11
    title_size: int = 16
    axes_title_size: int = 13
    grid_alpha: float = 0.3
    primary_color: str = "steelblue"
    secondary_color: str = "coral"
    success_color: str = "green"
    warning_color: str = "orange"
    error_color: str = "red"
    output_dir: Path = field(default_factory=lambda: Path("outputs/plots"))
    
    def apply_style(self) -> None:
        """Apply matplotlib style settings."""
        plt.style.use('seaborn-v0_8-darkgrid')
        sns.set_palette("husl")
        
        plt.rcParams.update({
            'font.family': self.font_family,
            'font.sans-serif': ['Arial', 'DejaVu Sans'],
            'font.size': self.font_size,
            'axes.labelweight': 'bold',
            'axes.titleweight': 'bold',
            'axes.titlesize': self.axes_title_size,
            'figure.titlesize': self.title_size,
            'figure.titleweight': 'bold',
            'grid.alpha': self.grid_alpha,
            'grid.linestyle': '--',
        })


class PlotGenerator:
    """Generates all visualization plots.
    
    Single Responsibility: Orchestrates plot generation.
    Open/Closed: Add new plots by adding methods, not modifying existing.
    """
    
    def __init__(self, config: PlotConfig | None = None):
        """Initialize plot generator.
        
        Args:
            config: Plot configuration (uses defaults if None)
        """
        self._config = config or PlotConfig()
        self._config.output_dir.mkdir(parents=True, exist_ok=True)
        self._config.apply_style()
        self._generated_plots: list[Path] = []
    
    @property
    def generated_plots(self) -> list[Path]:
        """Return list of generated plot files."""
        return self._generated_plots.copy()
    
    def generate_all(
        self,
        validation_results: dict[str, Any],
        baseline_results: dict[str, Any] | None = None,
        improvement_history: list[dict[str, Any]] | None = None,
    ) -> list[Path]:
        """Generate all plots.
        
        Args:
            validation_results: Results from validation
            baseline_results: Optional baseline comparison
            improvement_history: Optional improvement journey data
            
        Returns:
            List of generated plot file paths
        """
        self._generated_plots.clear()
        
        logger.info("Generating plots...")
        
        # 1. Metrics Summary
        self._generate_metrics_summary(validation_results, baseline_results)
        
        # 2. Per-utility plots
        for utility_name, data in validation_results.items():
            self._generate_utility_plots(utility_name, data)
        
        # 3. Improvement Journey (if data available)
        if improvement_history:
            self._generate_improvement_journey(improvement_history)
        
        # 4. Baseline comparison (if available)
        if baseline_results:
            self._generate_baseline_comparison(validation_results, baseline_results)
        
        logger.info(f"Generated {len(self._generated_plots)} plots to {self._config.output_dir}")
        return self._generated_plots
    
    def _generate_metrics_summary(
        self,
        results: dict[str, Any],
        baseline: dict[str, Any] | None = None,
    ) -> None:
        """Generate metrics summary bar chart."""
        utilities = list(results.keys())
        
        if not utilities:
            logger.warning("No utilities to plot")
            return
        
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        fig.suptitle('LLM Forecasting Performance Summary', fontweight='bold')
        
        # Extract metrics safely
        mae_values = [results[u].get('mae', 0) for u in utilities]
        mape_values = [results[u].get('mape', 0) * 100 for u in utilities]
        rmse_values = [results[u].get('rmse', 0) for u in utilities]
        r2_values = [results[u].get('r_squared', results[u].get('r2', 0)) for u in utilities]
        
        # MAE
        ax = axes[0, 0]
        bars = ax.bar(utilities, mae_values, color=self._config.primary_color, alpha=0.8, label='LLM Forecast')
        
        if baseline:
            baseline_mae = [baseline[u].get('mae', 0) for u in utilities if u in baseline]
            if baseline_mae:
                ax.bar(utilities[:len(baseline_mae)], baseline_mae, color=self._config.secondary_color, alpha=0.6, label='Seasonal Naive')
        
        ax.set_title('Mean Absolute Error by Utility', fontweight='bold')
        ax.set_ylabel('MAE (MW)')
        ax.legend()
        ax.grid(axis='y', alpha=self._config.grid_alpha)
        self._add_bar_labels(ax, bars, mae_values, fmt='{:.0f}')
        
        # MAPE
        ax = axes[0, 1]
        bars = ax.bar(utilities, mape_values, color=self._config.primary_color, alpha=0.8)
        ax.set_title('Mean Absolute Percentage Error by Utility', fontweight='bold')
        ax.set_ylabel('MAPE (%)')
        ax.grid(axis='y', alpha=self._config.grid_alpha)
        self._add_bar_labels(ax, bars, mape_values, fmt='{:.1f}%')
        
        # RMSE
        ax = axes[1, 0]
        bars = ax.bar(utilities, rmse_values, color=self._config.primary_color, alpha=0.8)
        ax.set_title('Root Mean Squared Error by Utility', fontweight='bold')
        ax.set_ylabel('RMSE (MW)')
        ax.grid(axis='y', alpha=self._config.grid_alpha)
        self._add_bar_labels(ax, bars, rmse_values, fmt='{:.0f}')
        
        # R-squared
        ax = axes[1, 1]
        bars = ax.bar(utilities, r2_values, color=self._config.primary_color, alpha=0.8)
        ax.set_title('R-squared by Utility', fontweight='bold')
        ax.set_ylabel('R²')
        ax.axhline(y=0, color='red', linestyle='--', alpha=0.5, label='Baseline (R²=0)')
        ax.legend()
        ax.grid(axis='y', alpha=self._config.grid_alpha)
        ax.set_ylim([-0.1, 1.0])
        self._add_bar_labels(ax, bars, r2_values, fmt='{:.3f}')
        
        plt.tight_layout()
        output_path = self._config.output_dir / 'metrics_summary.png'
        plt.savefig(output_path, dpi=self._config.figure_dpi, bbox_inches='tight')
        plt.close()
        self._generated_plots.append(output_path)
        logger.info(f"  Generated: {output_path.name}")
    
    def _generate_utility_plots(self, utility_name: str, data: dict[str, Any]) -> None:
        """Generate plots for a single utility."""
        # Timeline plot
        if 'all_forecasts' in data and 'all_actuals' in data:
            self._generate_timeline(utility_name, data)
        
        # Sample window plot
        if 'windows' in data and data['windows']:
            self._generate_sample_window(utility_name, data['windows'][0])
        
        # Error analysis
        if 'all_errors' in data:
            self._generate_error_analysis(utility_name, data)
    
    def _generate_timeline(self, utility_name: str, data: dict[str, Any]) -> None:
        """Generate forecast vs actual timeline plot."""
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(16, 10), gridspec_kw={'height_ratios': [3, 1]})
        
        mae = data.get('mae', 0)
        mape = data.get('mape', 0) * 100
        
        fig.suptitle(
            f'{utility_name} - Forecasts Timeline\n'
            f'MAE: {mae:.2f} MW, MAPE: {mape:.2f}%',
            fontweight='bold'
        )
        
        # Plot actuals
        all_actuals = data.get('all_actuals', [])
        if isinstance(all_actuals, pd.DataFrame) and not all_actuals.empty:
            ax1.plot(
                all_actuals.get('timestamp', range(len(all_actuals))),
                all_actuals.get('load', all_actuals.iloc[:, 0]),
                color='blue', linewidth=2, label='Actual', alpha=0.8
            )
        
        # Plot forecasts
        all_forecasts = data.get('all_forecasts', [])
        if isinstance(all_forecasts, pd.DataFrame) and not all_forecasts.empty:
            colors = plt.cm.Reds(np.linspace(0.4, 0.9, 10))
            
            for i, (idx, group) in enumerate(all_forecasts.groupby('window_index') if 'window_index' in all_forecasts.columns else [(0, all_forecasts)]):
                color = colors[i % len(colors)]
                ax1.plot(
                    group.get('timestamp', range(len(group))),
                    group.get('forecast', group.iloc[:, 0]),
                    color=color, linewidth=1.5, linestyle='--', alpha=0.7,
                    label=f'Forecast (Window {idx})'
                )
        
        ax1.set_ylabel('Load (MW)', fontweight='bold')
        ax1.grid(True, alpha=self._config.grid_alpha)
        ax1.legend(loc='upper left', ncol=3, fontsize=9)
        
        # Error plot
        all_errors = data.get('all_errors', [])
        if len(all_errors) > 0:
            ax2.bar(range(len(all_errors)), all_errors, color='red', alpha=0.6)
            ax2.axhline(y=0, color='black', linestyle='-', linewidth=1)
        
        ax2.set_xlabel('Timestamp', fontweight='bold')
        ax2.set_ylabel('Error (MW)', fontweight='bold')
        ax2.grid(True, alpha=self._config.grid_alpha)
        
        plt.tight_layout()
        output_path = self._config.output_dir / f'{utility_name.lower().replace(" ", "_")}_timeline.png'
        plt.savefig(output_path, dpi=self._config.figure_dpi, bbox_inches='tight')
        plt.close()
        self._generated_plots.append(output_path)
        logger.info(f"  Generated: {output_path.name}")
    
    def _generate_sample_window(self, utility_name: str, window_data: dict[str, Any]) -> None:
        """Generate detailed sample window plot."""
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10), gridspec_kw={'height_ratios': [3, 1]})
        
        # Extract data
        timestamps = window_data.get('timestamps', [])
        if isinstance(timestamps, list) and timestamps:
            timestamps = pd.to_datetime(timestamps)
        elif not len(timestamps):
            timestamps = range(24)
        
        actual = np.array(window_data.get('actual', []))
        forecast = np.array(window_data.get('forecast', []))
        confidence = np.array(window_data.get('confidence', np.ones(len(forecast)) * 80))
        
        if len(actual) == 0 or len(forecast) == 0:
            logger.warning(f"No data for sample window plot: {utility_name}")
            plt.close()
            return
        
        # Calculate uncertainty
        uncertainty = (100 - confidence) / 100 * forecast * 0.2
        
        start_str = timestamps[0].strftime("%Y-%m-%d %H:%M:%S") if hasattr(timestamps, '__getitem__') and hasattr(timestamps[0], 'strftime') else "Start"
        
        fig.suptitle(
            f'{utility_name} - Forecast vs Actual\n'
            f'Window starting {start_str}',
            fontweight='bold'
        )
        
        # Top: Forecast vs Actual
        ax1.plot(timestamps, actual, 'o-', color='blue', linewidth=2.5, markersize=6, label='Actual', alpha=0.9)
        ax1.plot(timestamps, forecast, 's--', color='red', linewidth=2, markersize=5, label='Forecast', alpha=0.8)
        
        # Confidence interval
        ax1.fill_between(
            timestamps,
            forecast - uncertainty,
            forecast + uncertainty,
            color='red', alpha=0.2, label='Uncertainty'
        )
        
        ax1.set_ylabel('Load (MW)', fontweight='bold')
        ax1.legend(loc='best', fontsize=11)
        ax1.grid(True, alpha=self._config.grid_alpha)
        
        if len(actual) > 0:
            ax1.set_ylim([actual.min() * 0.95, actual.max() * 1.05])
        
        # Format x-axis if datetime
        if hasattr(timestamps, 'dtype') and np.issubdtype(timestamps.dtype, np.datetime64):
            ax1.xaxis.set_major_formatter(mdates.DateFormatter('%m/%d %H:%M'))
            plt.setp(ax1.xaxis.get_majorticklabels(), rotation=45, ha='right')
        
        # Bottom: Error bars
        errors = forecast - actual
        colors = [
            self._config.success_color if abs(e) < 500 else 
            self._config.warning_color if abs(e) < 1000 else 
            self._config.error_color 
            for e in errors
        ]
        
        ax2.bar(timestamps, errors, color=colors, alpha=0.7)
        ax2.axhline(y=0, color='black', linestyle='-', linewidth=1)
        ax2.set_xlabel('Timestamp', fontweight='bold')
        ax2.set_ylabel('Error (MW)', fontweight='bold')
        ax2.grid(True, alpha=self._config.grid_alpha)
        
        if hasattr(timestamps, 'dtype') and np.issubdtype(timestamps.dtype, np.datetime64):
            plt.setp(ax2.xaxis.get_majorticklabels(), rotation=45, ha='right')
        
        plt.tight_layout()
        output_path = self._config.output_dir / f'{utility_name.lower().replace(" ", "_")}_forecast_sample.png'
        plt.savefig(output_path, dpi=self._config.figure_dpi, bbox_inches='tight')
        plt.close()
        self._generated_plots.append(output_path)
        logger.info(f"  Generated: {output_path.name}")
    
    def _generate_error_analysis(self, utility_name: str, data: dict[str, Any]) -> None:
        """Generate error analysis dashboard."""
        errors = np.array(data.get('all_errors', []))
        if len(errors) == 0:
            logger.warning(f"No errors for error analysis: {utility_name}")
            return
        
        timestamps = data.get('all_timestamps', pd.Series(range(len(errors))))
        if not isinstance(timestamps, pd.Series):
            timestamps = pd.Series(timestamps)
        
        fig, axes = plt.subplots(1, 3, figsize=(18, 5))
        fig.suptitle(f'{utility_name} - Error Analysis', fontweight='bold')
        
        # 1. Error Distribution
        ax = axes[0]
        ax.hist(errors, bins=30, color=self._config.primary_color, alpha=0.7, edgecolor='black')
        ax.axvline(x=0, color='green', linestyle='--', linewidth=2, label='Zero Error')
        ax.axvline(x=np.mean(errors), color='red', linestyle='--', linewidth=2, label=f'Mean: {np.mean(errors):.0f}')
        
        ax.set_xlabel('Error (MW)', fontweight='bold')
        ax.set_ylabel('Frequency', fontweight='bold')
        ax.set_title('Error Distribution', fontweight='bold')
        ax.legend()
        ax.grid(True, alpha=self._config.grid_alpha)
        
        # Add statistics box
        textstr = f'Mean: {np.mean(errors):.0f} MW\nStd: {np.std(errors):.0f} MW\nMedian: {np.median(errors):.0f} MW'
        props = dict(boxstyle='round', facecolor='wheat', alpha=0.5)
        ax.text(0.05, 0.95, textstr, transform=ax.transAxes, fontsize=10, verticalalignment='top', bbox=props)
        
        # 2. Error by Hour of Day
        ax = axes[1]
        try:
            hour_of_day = timestamps.dt.hour if hasattr(timestamps.dt, 'hour') else pd.Series(range(len(errors))) % 24
        except Exception:
            hour_of_day = pd.Series(range(len(errors))) % 24
        
        hourly_errors = pd.DataFrame({'hour': hour_of_day[:len(errors)], 'error': np.abs(errors)})
        hourly_mean = hourly_errors.groupby('hour')['error'].mean()
        
        ax.bar(hourly_mean.index, hourly_mean.values, color=self._config.primary_color, alpha=0.7)
        ax.set_xlabel('Hour of Day', fontweight='bold')
        ax.set_ylabel('Mean Absolute Error (MW)', fontweight='bold')
        ax.set_title('Error by Hour of Day', fontweight='bold')
        ax.grid(True, alpha=self._config.grid_alpha, axis='y')
        ax.set_xticks(range(0, 24, 3))
        
        # Highlight peak error hours
        if len(hourly_mean) > 3:
            peak_hours = hourly_mean.nlargest(3).index
            for hour in peak_hours:
                ax.axvline(x=hour, color='red', alpha=0.3, linestyle='--')
        
        # 3. Cumulative Error
        ax = axes[2]
        cumulative = np.cumsum(np.abs(errors))
        ax.plot(range(len(cumulative)), cumulative, color=self._config.primary_color, linewidth=2)
        ax.fill_between(range(len(cumulative)), cumulative, alpha=0.3, color=self._config.primary_color)
        ax.set_xlabel('Sample', fontweight='bold')
        ax.set_ylabel('Cumulative Absolute Error (MW)', fontweight='bold')
        ax.set_title('Cumulative Error', fontweight='bold')
        ax.grid(True, alpha=self._config.grid_alpha)
        
        plt.tight_layout()
        output_path = self._config.output_dir / f'{utility_name.lower().replace(" ", "_")}_error_analysis.png'
        plt.savefig(output_path, dpi=self._config.figure_dpi, bbox_inches='tight')
        plt.close()
        self._generated_plots.append(output_path)
        logger.info(f"  Generated: {output_path.name}")
    
    def _generate_improvement_journey(self, versions: list[dict[str, Any]]) -> None:
        """Generate improvement journey chart."""
        if not versions:
            logger.warning("No improvement history to plot")
            return
        
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        fig.suptitle('Performance Improvement Journey', fontweight='bold')
        
        version_names = [v.get('name', f'v{i}') for i, v in enumerate(versions)]
        colors = plt.cm.RdYlGn(np.linspace(0.2, 0.8, len(versions)))
        
        metrics = [
            ('mae', 'MAE (MW)', 'MAE Improvement', axes[0, 0]),
            ('mape', 'MAPE (%)', 'MAPE Improvement', axes[0, 1]),
            ('r2', 'R²', 'R² Improvement', axes[1, 0]),
            ('rmse', 'RMSE (MW)', 'RMSE Improvement', axes[1, 1]),
        ]
        
        for metric_key, ylabel, title, ax in metrics:
            values = []
            for v in versions:
                val = v.get(metric_key, 0)
                if metric_key == 'mape':
                    val = val * 100 if val < 1 else val
                values.append(val)
            
            bars = ax.bar(range(len(versions)), values, color=colors, alpha=0.8)
            ax.set_xticks(range(len(versions)))
            ax.set_xticklabels(version_names, rotation=45, ha='right')
            ax.set_ylabel(ylabel, fontweight='bold')
            ax.set_title(title, fontweight='bold')
            ax.grid(axis='y', alpha=self._config.grid_alpha)
            
            # Add improvement percentages
            if metric_key != 'r2' and values[0] != 0:
                for i in range(1, len(bars)):
                    improvement = (values[0] - values[i]) / values[0] * 100
                    color = self._config.success_color if improvement > 0 else self._config.error_color
                    sign = '-' if improvement > 0 else '+'
                    ax.annotate(
                        f'{sign}{abs(improvement):.0f}%',
                        xy=(i, values[i]), xytext=(0, 10),
                        textcoords='offset points', ha='center',
                        fontweight='bold', color=color
                    )
            
            # R² special handling
            if metric_key == 'r2':
                ax.axhline(y=0, color='red', linestyle='--', alpha=0.5, label='Baseline')
                ax.axhline(y=0.7, color='green', linestyle='--', alpha=0.5, label='Target')
                ax.legend()
        
        plt.tight_layout()
        output_path = self._config.output_dir / 'improvement_journey.png'
        plt.savefig(output_path, dpi=self._config.figure_dpi, bbox_inches='tight')
        plt.close()
        self._generated_plots.append(output_path)
        logger.info(f"  Generated: {output_path.name}")
    
    def _generate_baseline_comparison(
        self,
        llm_results: dict[str, Any],
        baseline_results: dict[str, Any],
    ) -> None:
        """Generate LLM vs baseline comparison chart."""
        utilities = [u for u in llm_results.keys() if u in baseline_results]
        
        if not utilities:
            logger.warning("No matching utilities for baseline comparison")
            return
        
        fig, axes = plt.subplots(2, 2, figsize=(14, 10))
        fig.suptitle('LLM Forecast vs Seasonal Naive Baseline', fontweight='bold')
        
        x = np.arange(len(utilities))
        width = 0.35
        
        metrics = [
            ('mae', 'MAE (MW)', 'Mean Absolute Error', axes[0, 0]),
            ('mape', 'MAPE (%)', 'Mean Absolute Percentage Error', axes[0, 1]),
            ('rmse', 'RMSE (MW)', 'Root Mean Squared Error', axes[1, 0]),
            ('r2', 'R²', 'R-squared', axes[1, 1]),
        ]
        
        for metric_key, ylabel, title, ax in metrics:
            llm_values = []
            baseline_values = []
            
            for u in utilities:
                llm_val = llm_results[u].get(metric_key, llm_results[u].get('r_squared', 0))
                base_val = baseline_results[u].get(metric_key, 0)
                
                if metric_key == 'mape':
                    llm_val = llm_val * 100 if llm_val < 1 else llm_val
                    base_val = base_val * 100 if base_val < 1 else base_val
                
                llm_values.append(llm_val)
                baseline_values.append(base_val)
            
            ax.bar(x - width/2, llm_values, width, label='LLM', color=self._config.primary_color, alpha=0.8)
            ax.bar(x + width/2, baseline_values, width, label='Baseline', color=self._config.secondary_color, alpha=0.8)
            
            ax.set_ylabel(ylabel, fontweight='bold')
            ax.set_title(title, fontweight='bold')
            ax.set_xticks(x)
            ax.set_xticklabels(utilities)
            ax.legend()
            ax.grid(axis='y', alpha=self._config.grid_alpha)
            
            # Add improvement percentages (except R²)
            if metric_key != 'r2':
                for i in range(len(utilities)):
                    if baseline_values[i] != 0:
                        improvement = (baseline_values[i] - llm_values[i]) / baseline_values[i] * 100
                        ax.text(
                            i, max(llm_values[i], baseline_values[i]) * 1.05,
                            f'-{improvement:.0f}%' if improvement > 0 else f'+{abs(improvement):.0f}%',
                            ha='center', fontweight='bold',
                            color=self._config.success_color if improvement > 0 else self._config.error_color
                        )
            else:
                ax.axhline(y=0, color='red', linestyle='--', alpha=0.3)
        
        plt.tight_layout()
        output_path = self._config.output_dir / 'baseline_comparison.png'
        plt.savefig(output_path, dpi=self._config.figure_dpi, bbox_inches='tight')
        plt.close()
        self._generated_plots.append(output_path)
        logger.info(f"  Generated: {output_path.name}")
    
    def generate_confidence_calibration(self, forecasts_df: pd.DataFrame) -> None:
        """Generate confidence calibration plot."""
        if 'confidence' not in forecasts_df.columns or 'error' not in forecasts_df.columns:
            logger.warning("Missing confidence or error columns for calibration plot")
            return
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
        fig.suptitle('Confidence Calibration Analysis', fontweight='bold')
        
        confidence = forecasts_df['confidence']
        errors = np.abs(forecasts_df['error'])
        
        # Scatter plot
        ax1.scatter(confidence, errors, alpha=0.5, s=20, color=self._config.primary_color)
        
        # Add trend line
        if len(confidence) > 2:
            z = np.polyfit(confidence, errors, 2)
            p = np.poly1d(z)
            x_trend = np.linspace(confidence.min(), confidence.max(), 100)
            ax1.plot(x_trend, p(x_trend), "r--", linewidth=2, label='Trend')
        
        ax1.set_xlabel('Predicted Confidence (%)', fontweight='bold')
        ax1.set_ylabel('Absolute Error (MW)', fontweight='bold')
        ax1.set_title('Confidence vs Error', fontweight='bold')
        ax1.grid(True, alpha=self._config.grid_alpha)
        ax1.legend()
        
        # Binned analysis
        h = ax2.hist2d(confidence, errors, bins=15, cmap='Blues')
        ax2.set_xlabel('Predicted Confidence (%)', fontweight='bold')
        ax2.set_ylabel('Absolute Error (MW)', fontweight='bold')
        ax2.set_title('Confidence-Error Density', fontweight='bold')
        
        # Add correlation coefficient
        corr = np.corrcoef(confidence, errors)[0, 1]
        textstr = f'Correlation: {corr:.3f}\n'
        textstr += 'Well calibrated' if corr < -0.3 else 'Needs improvement'
        props = dict(boxstyle='round', facecolor='wheat', alpha=0.8)
        ax2.text(0.05, 0.95, textstr, transform=ax2.transAxes, fontsize=11, verticalalignment='top', bbox=props)
        
        plt.colorbar(h[3], ax=ax2, label='Density')
        
        plt.tight_layout()
        output_path = self._config.output_dir / 'confidence_calibration.png'
        plt.savefig(output_path, dpi=self._config.figure_dpi, bbox_inches='tight')
        plt.close()
        self._generated_plots.append(output_path)
        logger.info(f"  Generated: {output_path.name}")
    
    @staticmethod
    def _add_bar_labels(
        ax: plt.Axes,
        bars: Any,
        values: list[float],
        fmt: str = '{:.0f}',
    ) -> None:
        """Add labels to bar chart."""
        for i, bar in enumerate(bars):
            height = bar.get_height()
            label = fmt.format(values[i])
            ax.text(
                bar.get_x() + bar.get_width()/2., height,
                label,
                ha='center', va='bottom', fontweight='bold'
            )
