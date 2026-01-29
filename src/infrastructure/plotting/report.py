"""
Report Generator - Creates comprehensive markdown reports.

Generates report.md with:
- Executive summary
- Metrics tables
- All plots with explanations
- Technical details
- Conclusions

Implements SOLID:
- SRP: Only generates reports
- OCP: Easy to add new sections
- DIP: Uses abstractions for data
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ReportConfig:
    """Configuration for report generation.
    
    Single Responsibility: Only holds report configuration.
    """
    
    title: str = "LLM-Based Utility Load Forecasting Report"
    output_dir: Path = Path("outputs")
    plots_dir: Path = Path("outputs/plots")
    include_technical_details: bool = True
    include_recommendations: bool = True


class ReportGenerator:
    """Generates comprehensive markdown reports.
    
    Single Responsibility: Orchestrates report generation.
    """
    
    def __init__(self, config: ReportConfig | None = None):
        """Initialize report generator.
        
        Args:
            config: Report configuration
        """
        self._config = config or ReportConfig()
        self._config.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate(
        self,
        validation_results: dict[str, Any],
        improvement_history: list[dict[str, Any]] | None = None,
        baseline_results: dict[str, Any] | None = None,
        plot_files: list[Path] | None = None,
        run_metadata: dict[str, Any] | None = None,
    ) -> Path:
        """Generate comprehensive markdown report.
        
        Args:
            validation_results: Results from validation runs
            improvement_history: Optional improvement journey data
            baseline_results: Optional baseline comparison
            plot_files: List of generated plot files
            run_metadata: Optional run metadata (timestamps, config, etc.)
            
        Returns:
            Path to generated report
        """
        logger.info("Generating report...")
        
        sections = [
            self._generate_header(run_metadata),
            self._generate_executive_summary(validation_results),
        ]
        
        # Add individual utility sections (each with its own plots)
        sections.append(self._generate_per_utility_sections(validation_results, plot_files))
        
        # Add overall summary section
        sections.append(self._generate_overall_summary(validation_results, plot_files))
        
        # Add improvement journey
        if improvement_history:
            sections.append(self._generate_improvement_section(improvement_history))
        
        # Add baseline comparison
        if baseline_results:
            sections.append(self._generate_baseline_section(validation_results, baseline_results))
        
        # Add technical details
        if self._config.include_technical_details:
            sections.append(self._generate_technical_details(run_metadata))
        
        # Add recommendations
        if self._config.include_recommendations:
            sections.append(self._generate_recommendations(validation_results))
        
        # Add conclusion
        sections.append(self._generate_conclusion(validation_results))
        
        # Write report
        report_content = "\n\n".join(sections)
        output_path = self._config.output_dir / "report.md"
        output_path.write_text(report_content)
        
        logger.info(f"Report generated: {output_path}")
        return output_path
    
    def _generate_header(self, run_metadata: dict[str, Any] | None) -> str:
        """Generate report header."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        header = f"""# {self._config.title}

**Generated:** {timestamp}
"""
        
        if run_metadata:
            if 'model' in run_metadata:
                header += f"**Model:** {run_metadata['model']}\n"
            if 'utilities' in run_metadata:
                header += f"**Utilities:** {', '.join(run_metadata['utilities'])}\n"
            if 'windows' in run_metadata:
                header += f"**Validation Windows:** {run_metadata['windows']}\n"
        
        header += "\n---"
        return header
    
    def _generate_executive_summary(self, results: dict[str, Any]) -> str:
        """Generate executive summary section."""
        if not results:
            return "## Executive Summary\n\nNo results available."
        
        # Calculate aggregate metrics
        all_mae = [r.get('mae', 0) for r in results.values()]
        all_mape = [r.get('mape', 0) for r in results.values()]
        all_r2 = [r.get('r_squared', r.get('r2', 0)) for r in results.values()]
        all_rmse = [r.get('rmse', 0) for r in results.values()]
        
        avg_mae = sum(all_mae) / len(all_mae) if all_mae else 0
        avg_mape = sum(all_mape) / len(all_mape) if all_mape else 0
        avg_r2 = sum(all_r2) / len(all_r2) if all_r2 else 0
        avg_rmse = sum(all_rmse) / len(all_rmse) if all_rmse else 0
        
        # Determine status
        mae_status = "✅" if avg_mae < 1200 else "⚠️"
        mape_status = "✅" if avg_mape < 0.07 else "⚠️"
        r2_status = "✅" if avg_r2 > 0.70 else "⚠️"
        
        return f"""## Executive Summary

### Overall Performance

| Metric | Average | Target | Status |
|--------|---------|--------|--------|
| MAE | {avg_mae:,.2f} MW | < 1,200 MW | {mae_status} |
| MAPE | {avg_mape*100:.2f}% | < 7% | {mape_status} |
| RMSE | {avg_rmse:,.2f} MW | - | - |
| R² | {avg_r2:.4f} | > 0.70 | {r2_status} |

### Key Findings

- **Utilities Evaluated:** {len(results)}
- **Best Performing:** {self._get_best_utility(results, 'r2')}
- **Average Accuracy:** {(1-avg_mape)*100:.1f}% (based on MAPE)

### Performance Assessment

{"**EXCELLENT:** All target metrics achieved." if avg_mae < 1200 and avg_mape < 0.07 and avg_r2 > 0.70 else 
 "**GOOD:** Most target metrics achieved." if (avg_mae < 1200) + (avg_mape < 0.07) + (avg_r2 > 0.70) >= 2 else
 "**NEEDS IMPROVEMENT:** Some metrics below target."}"""
    
    def _generate_metrics_table(self, results: dict[str, Any]) -> str:
        """Generate detailed metrics table."""
        if not results:
            return "## Detailed Metrics\n\nNo metrics available."
        
        table = """## Detailed Metrics

### Per-Utility Performance

| Utility | MAE (MW) | MAPE (%) | RMSE (MW) | R² | Windows |
|---------|----------|----------|-----------|-----|---------|
"""
        
        for utility, metrics in results.items():
            mae = metrics.get('mae', 0)
            mape = metrics.get('mape', 0) * 100
            rmse = metrics.get('rmse', 0)
            r2 = metrics.get('r_squared', metrics.get('r2', 0))
            windows = metrics.get('n_windows', metrics.get('n_samples', 0) // 24)
            
            table += f"| {utility} | {mae:,.2f} | {mape:.2f} | {rmse:,.2f} | {r2:.4f} | {windows} |\n"
        
        return table
    
    def _generate_per_utility_sections(
        self,
        results: dict[str, Any],
        plot_files: list[Path] | None,
    ) -> str:
        """Generate individual detailed sections for each utility with their plots."""
        section = "---\n\n# Individual Utility Analysis\n\n"
        section += "Each utility's detailed performance with visualizations.\n\n"
        
        for utility, metrics in results.items():
            section += self._generate_single_utility_section(utility, metrics, plot_files)
        
        return section
    
    def _generate_single_utility_section(
        self,
        utility: str,
        metrics: dict[str, Any],
        plot_files: list[Path] | None,
    ) -> str:
        """Generate a complete section for a single utility."""
        mae = metrics.get('mae', 0)
        mape = metrics.get('mape', 0) * 100
        rmse = metrics.get('rmse', 0)
        r2 = metrics.get('r_squared', metrics.get('r2', 0))
        n_windows = metrics.get('n_windows', metrics.get('n_samples', 0) // 24)
        
        # Performance assessment
        if r2 > 0.7 and mape < 7:
            assessment = "Excellent"
            emoji = "🟢"
            assessment_text = "Performance exceeds all target metrics."
        elif r2 > 0.5 and mape < 10:
            assessment = "Good"
            emoji = "🟡"
            assessment_text = "Performance meets most target metrics with room for improvement."
        else:
            assessment = "Needs Improvement"
            emoji = "🔴"
            assessment_text = "Performance below target metrics. Further optimization recommended."
        
        # Extract utility number for plot matching
        utility_lower = utility.lower().replace(' ', '_')
        
        section = f"""---

## {utility} {emoji}

**Overall Assessment:** {assessment} - {assessment_text}

### Performance Metrics

| Metric | Value | Target | Status |
|--------|-------|--------|--------|
| MAE | {mae:,.2f} MW | < 1,200 MW | {"✅" if mae < 1200 else "⚠️"} |
| MAPE | {mape:.2f}% | < 7% | {"✅" if mape < 7 else "⚠️"} |
| RMSE | {rmse:,.2f} MW | - | - |
| R² | {r2:.4f} | > 0.70 | {"✅" if r2 > 0.7 else "⚠️"} |
| Windows Validated | {n_windows} | - | - |

"""
        
        # Add window-by-window breakdown if available
        if 'windows' in metrics and metrics['windows']:
            section += "### Window-by-Window Performance\n\n"
            section += "| Window | Start Date | MAE (MW) | MAPE (%) | R² |\n"
            section += "|--------|------------|----------|----------|-----|\n"
            
            for i, window in enumerate(metrics['windows']):
                # Handle both nested (from JSON) and flat (from runtime) structures
                if 'metrics' in window:
                    w_metrics = window['metrics']
                else:
                    w_metrics = window
                
                w_mae = w_metrics.get('mae', 0)
                w_mape = w_metrics.get('mape', 0)
                if w_mape < 1:  # Convert decimal to percentage if needed
                    w_mape = w_mape * 100
                w_r2 = w_metrics.get('r_squared', w_metrics.get('r2', 0))
                w_start = window.get('start', f'Window {i+1}')
                if isinstance(w_start, str) and 'T' in w_start:
                    w_start = w_start.split('T')[0]
                
                section += f"| {i+1} | {w_start} | {w_mae:,.2f} | {w_mape:.2f} | {w_r2:.4f} |\n"
            
            section += "\n"
        
        # Add utility-specific plots
        if plot_files:
            section += "### Visualizations\n\n"
            
            # Find plots for this utility
            utility_plots = []
            for plot_file in plot_files:
                if utility_lower in plot_file.stem.lower():
                    utility_plots.append(plot_file)
            
            # Sort plots by type for consistent ordering
            plot_order = ['timeline', 'forecast_sample', 'error_analysis']
            utility_plots.sort(key=lambda p: next(
                (i for i, t in enumerate(plot_order) if t in p.stem.lower()), 99
            ))
            
            plot_descriptions = {
                'timeline': (
                    '**Forecast vs Actual Timeline**',
                    'Shows how the LLM forecasts track the actual load over the validation period. '
                    'Closer alignment indicates better forecast accuracy.'
                ),
                'forecast_sample': (
                    '**24-Hour Forecast Sample**',
                    'A detailed view of a single 24-hour forecast window with confidence bands. '
                    'Shows hourly prediction accuracy and uncertainty estimates.'
                ),
                'error_analysis': (
                    '**Error Distribution Analysis**',
                    'Distribution of forecast errors showing bias and spread. '
                    'A centered distribution near zero indicates unbiased forecasts.'
                ),
            }
            
            for plot_file in utility_plots:
                rel_path = f"plots/{plot_file.name}"
                
                # Find matching description
                for key, (title, desc) in plot_descriptions.items():
                    if key in plot_file.stem.lower():
                        section += f"#### {title}\n\n"
                        section += f"{desc}\n\n"
                        break
                else:
                    section += f"#### {plot_file.stem.replace('_', ' ').title()}\n\n"
                
                section += f"![{plot_file.stem}]({rel_path})\n\n"
            
            if not utility_plots:
                section += "*No visualizations available for this utility.*\n\n"
        
        # Add insights based on metrics
        section += "### Key Insights\n\n"
        insights = []
        
        if r2 > 0.7:
            insights.append("- Strong correlation between forecasts and actuals (R² > 0.70)")
        elif r2 > 0.5:
            insights.append("- Moderate correlation; some patterns not fully captured")
        else:
            insights.append("- Low correlation suggests model struggles with this utility's patterns")
        
        if mape < 5:
            insights.append("- Excellent accuracy with very low percentage error")
        elif mape < 7:
            insights.append("- Good accuracy within acceptable error margins")
        else:
            insights.append(f"- MAPE of {mape:.1f}% indicates room for accuracy improvement")
        
        if mae < 500:
            insights.append("- Low absolute error suitable for operational planning")
        elif mae < 1000:
            insights.append("- Moderate absolute error; acceptable for most applications")
        else:
            insights.append("- Higher absolute error may impact operational decisions")
        
        section += "\n".join(insights) + "\n\n"
        
        return section
    
    def _generate_overall_summary(
        self,
        results: dict[str, Any],
        plot_files: list[Path] | None,
    ) -> str:
        """Generate overall summary section with aggregate metrics and summary plots."""
        section = """---

# Overall Summary

Aggregate performance across all utilities.

"""
        
        # Calculate aggregate metrics
        all_mae = [r.get('mae', 0) for r in results.values()]
        all_mape = [r.get('mape', 0) for r in results.values()]
        all_r2 = [r.get('r_squared', r.get('r2', 0)) for r in results.values()]
        all_rmse = [r.get('rmse', 0) for r in results.values()]
        
        avg_mae = sum(all_mae) / len(all_mae) if all_mae else 0
        avg_mape = sum(all_mape) / len(all_mape) if all_mape else 0
        avg_r2 = sum(all_r2) / len(all_r2) if all_r2 else 0
        avg_rmse = sum(all_rmse) / len(all_rmse) if all_rmse else 0
        
        # Add comparison table
        section += "## Utility Comparison\n\n"
        section += "| Utility | MAE (MW) | MAPE (%) | R² | Rank |\n"
        section += "|---------|----------|----------|-----|------|\n"
        
        # Sort utilities by R² (best first)
        sorted_utilities = sorted(
            results.items(),
            key=lambda x: x[1].get('r_squared', x[1].get('r2', 0)),
            reverse=True
        )
        
        for rank, (utility, metrics) in enumerate(sorted_utilities, 1):
            mae = metrics.get('mae', 0)
            mape = metrics.get('mape', 0) * 100
            r2 = metrics.get('r_squared', metrics.get('r2', 0))
            medal = "🥇" if rank == 1 else "🥈" if rank == 2 else "🥉" if rank == 3 else str(rank)
            section += f"| {utility} | {mae:,.2f} | {mape:.2f} | {r2:.4f} | {medal} |\n"
        
        section += f"\n**Averages:** MAE={avg_mae:,.2f} MW | MAPE={avg_mape*100:.2f}% | R²={avg_r2:.4f}\n\n"
        
        # Add summary plots (metrics_summary, improvement_journey)
        if plot_files:
            section += "## Summary Visualizations\n\n"
            
            summary_plots = [
                ('metrics_summary', 'Metrics Comparison', 
                 'Comparison of key metrics (MAE, MAPE, R²) across all utilities.'),
            ]
            
            for plot_key, title, description in summary_plots:
                for plot_file in plot_files:
                    if plot_key in plot_file.stem.lower():
                        section += f"### {title}\n\n"
                        section += f"{description}\n\n"
                        section += f"![{plot_file.stem}](plots/{plot_file.name})\n\n"
                        break
        
        # Add target assessment
        section += "## Target Assessment\n\n"
        section += "| Metric | Value | Target | Status |\n"
        section += "|--------|-------|--------|--------|\n"
        section += f"| MAE | {avg_mae:,.2f} MW | < 1,200 MW | {'✅ PASS' if avg_mae < 1200 else '❌ FAIL'} |\n"
        section += f"| MAPE | {avg_mape*100:.2f}% | < 7% | {'✅ PASS' if avg_mape < 0.07 else '❌ FAIL'} |\n"
        section += f"| R² | {avg_r2:.4f} | > 0.70 | {'✅ PASS' if avg_r2 > 0.70 else '❌ FAIL'} |\n\n"
        
        return section
    
    
    def _generate_improvement_section(
        self,
        improvement_history: list[dict[str, Any]],
    ) -> str:
        """Generate improvement journey section."""
        section = """## Performance Improvement Journey

This section shows how the model performance improved through iterative development.

| Version | MAE (MW) | MAPE (%) | R² | Improvement |
|---------|----------|----------|-----|-------------|
"""
        
        baseline_mae = improvement_history[0].get('mae', 0) if improvement_history else 0
        
        for i, version in enumerate(improvement_history):
            name = version.get('name', f'Version {i+1}')
            mae = version.get('mae', 0)
            mape = version.get('mape', 0)
            if mape < 1:
                mape *= 100
            r2 = version.get('r2', version.get('r_squared', 0))
            
            improvement = ((baseline_mae - mae) / baseline_mae * 100) if baseline_mae > 0 else 0
            
            section += f"| {name} | {mae:,.2f} | {mape:.2f} | {r2:.4f} | {improvement:+.1f}% |\n"
        
        section += "\n![Improvement Journey](plots/improvement_journey.png)\n"
        
        return section
    
    def _generate_baseline_section(
        self,
        llm_results: dict[str, Any],
        baseline_results: dict[str, Any],
    ) -> str:
        """Generate baseline comparison section."""
        section = """## Baseline Comparison

Comparison of LLM forecast performance against seasonal naive baseline.

| Utility | LLM MAE | Baseline MAE | Improvement |
|---------|---------|--------------|-------------|
"""
        
        for utility in llm_results:
            if utility in baseline_results:
                llm_mae = llm_results[utility].get('mae', 0)
                base_mae = baseline_results[utility].get('mae', 0)
                improvement = ((base_mae - llm_mae) / base_mae * 100) if base_mae > 0 else 0
                
                section += f"| {utility} | {llm_mae:,.2f} | {base_mae:,.2f} | {improvement:+.1f}% |\n"
        
        section += "\n![Baseline Comparison](plots/baseline_comparison.png)\n"
        
        return section
    
    def _generate_technical_details(self, run_metadata: dict[str, Any] | None) -> str:
        """Generate technical details section."""
        section = """## Technical Details

### Model Configuration

"""
        
        if run_metadata:
            if 'model' in run_metadata:
                section += f"- **Primary Model:** {run_metadata['model']}\n"
            if 'temperature' in run_metadata:
                section += f"- **Temperature:** {run_metadata['temperature']}\n"
            if 'max_tokens' in run_metadata:
                section += f"- **Max Tokens:** {run_metadata['max_tokens']}\n"
        else:
            section += """- **Primary Model:** DeepSeek R1 Distill Qwen 32B
- **Fallback Model:** Gemini 2.5 Flash
- **Temperature:** 0.6 (as per DeepSeek documentation)
- **Max Tokens:** 4096
"""
        
        section += """
### Post-Processing Pipeline

1. **Adaptive Calibration:** Adjusts to recent mean and volatility
2. **Trend Adjustment:** Accounts for recent load trends
3. **Seasonal Naive Blending:** Conservative approach for edge cases
4. **Bias Correction:** Systematic bias detection and correction
5. **Volatility Calibration:** Matches forecast volatility to historical
6. **Pattern Alignment:** Aligns with hourly patterns
7. **Transition Smoothing:** Smooths abrupt transitions
8. **Bounds Clipping:** Enforces reasonable bounds

### Guardrails

- Empty response detection and retry
- Rate limit handling
- Response validation (minimum length, JSON structure)
- Timeout management (180s default)
- Emergency R² correction
"""
        
        return section
    
    def _generate_recommendations(self, results: dict[str, Any]) -> str:
        """Generate recommendations section."""
        # Analyze results for recommendations
        all_r2 = [r.get('r_squared', r.get('r2', 0)) for r in results.values()]
        all_mape = [r.get('mape', 0) for r in results.values()]
        
        avg_r2 = sum(all_r2) / len(all_r2) if all_r2 else 0
        avg_mape = sum(all_mape) / len(all_mape) if all_mape else 0
        
        section = """## Recommendations

### Immediate Actions

"""
        
        if avg_r2 < 0.7:
            section += """- **Improve R²:** Consider increasing ensemble size or adjusting emergency correction threshold
- **Feature Engineering:** Add more contextual features to prompts
"""
        
        if avg_mape > 0.07:
            section += """- **Reduce MAPE:** Investigate high-error periods and add specific handling
- **Prompt Optimization:** Refine few-shot examples for better accuracy
"""
        
        section += """
### Long-term Improvements

1. **Data Quality:** Ensure consistent data preprocessing
2. **Model Tuning:** Experiment with different temperature values
3. **Ensemble Methods:** Add more models to the fallback chain
4. **Feature Expansion:** Include weather data if available
5. **Monitoring:** Implement drift detection for production
"""
        
        return section
    
    def _generate_conclusion(self, results: dict[str, Any]) -> str:
        """Generate conclusion section."""
        # Calculate overall metrics
        all_mae = [r.get('mae', 0) for r in results.values()]
        all_mape = [r.get('mape', 0) for r in results.values()]
        all_r2 = [r.get('r_squared', r.get('r2', 0)) for r in results.values()]
        
        avg_mae = sum(all_mae) / len(all_mae) if all_mae else 0
        avg_mape = sum(all_mape) / len(all_mape) if all_mape else 0
        avg_r2 = sum(all_r2) / len(all_r2) if all_r2 else 0
        
        # Overall assessment
        targets_met = sum([
            avg_mae < 1200,
            avg_mape < 0.07,
            avg_r2 > 0.70,
        ])
        
        if targets_met == 3:
            assessment = "The LLM-based forecasting system has **successfully met all target metrics**."
            status = "PRODUCTION READY"
        elif targets_met >= 2:
            assessment = "The system shows **strong performance** with most targets met."
            status = "NEAR PRODUCTION"
        else:
            assessment = "The system **requires further optimization** to meet target metrics."
            status = "DEVELOPMENT"
        
        return f"""## Conclusion

{assessment}

### Final Metrics Summary

| Metric | Value | Target | Status |
|--------|-------|--------|--------|
| MAE | {avg_mae:,.2f} MW | < 1,200 MW | {"✅" if avg_mae < 1200 else "❌"} |
| MAPE | {avg_mape*100:.2f}% | < 7% | {"✅" if avg_mape < 0.07 else "❌"} |
| R² | {avg_r2:.4f} | > 0.70 | {"✅" if avg_r2 > 0.70 else "❌"} |

**System Status:** {status}

---

*Report generated by LLM-Based Utility Load Forecasting System*
"""
    
    @staticmethod
    def _get_best_utility(results: dict[str, Any], metric: str) -> str:
        """Get the best performing utility for a metric."""
        if not results:
            return "N/A"
        
        best_utility = max(
            results.keys(),
            key=lambda u: results[u].get(metric, results[u].get('r_squared', 0))
        )
        return best_utility
