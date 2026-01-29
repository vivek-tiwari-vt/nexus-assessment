"""
Forecast Prompt Builder - Transforms ForecastContext into LLM-ready prompts.

Implements PromptBuilderProtocol for dependency injection.
Uses research-backed template with statistical summaries.
"""

from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING

from src.application.protocols import PromptBuilderProtocol
from src.infrastructure.prompts.template import FORECAST_PROMPT_TEMPLATE

if TYPE_CHECKING:
    from src.domain.forecast_context import ForecastContext


class ForecastPromptBuilder(PromptBuilderProtocol):
    """Builds research-backed prompts for LLM forecasting.
    
    Single Responsibility: Only builds prompts, doesn't call LLMs.
    
    The builder transforms ForecastContext (statistical summaries)
    into a formatted prompt string optimized for DeepSeek R1.
    """
    
    def build(self, context: "ForecastContext") -> str:
        """Build the forecast prompt from context.
        
        Args:
            context: Complete forecast context with statistical summaries
            
        Returns:
            Formatted prompt string ready for LLM
        """
        # Generate forecast hour timestamps
        forecast_hours = {}
        for i in range(24):
            ts = context.target_timestamp + timedelta(hours=i)
            forecast_hours[f"forecast_hour_{i+1}"] = ts.strftime("%Y-%m-%d %H:%M")
        
        # Format the prompt
        return FORECAST_PROMPT_TEMPLATE.format(
            # Utility identity
            utility_name=context.utility_name,
            current_date=context.current_date,
            day_of_week=context.day_of_week,
            season=context.season,
            
            # Operating characteristics
            min_load=context.stats.min_val,
            max_load=context.stats.max_val,
            mean_load=context.stats.mean,
            std_load=context.stats.std,
            peak_hour=context.peak_hour,
            peak_load=context.peak_load,
            trough_hour=context.trough_hour,
            trough_load=context.trough_load,
            weekday_avg=context.weekday_avg,
            weekend_avg=context.weekend_avg,
            
            # Statistical summary
            statistical_summary=context.stats.format_text(),
            
            # Patterns
            hourly_patterns=context.format_hourly_patterns(),
            daily_patterns=context.format_daily_patterns(),
            
            # Trend and current state
            trend_description=context.trend_description,
            current_timestamp=context.forecast_start,
            current_load=float(context.current_load),
            recent_change=context.recent_change,
            cycle_position=context.cycle_position,
            
            # Forecast parameters
            forecast_start=context.forecast_start,
            min_bound=context.min_bound,
            max_bound=context.max_bound,
            daily_avg=context.stats.mean,
            
            # Individual forecast hours (for timestamp references)
            **forecast_hours,
        )


class SimplePromptBuilder(PromptBuilderProtocol):
    """A simpler prompt builder for testing or lightweight scenarios.
    
    Uses a more compact prompt format that may work with smaller models.
    """
    
    _SIMPLE_TEMPLATE = '''You are an electricity load forecaster. Generate 24 hourly forecasts.

Utility: {utility_name}
Date: {current_date} ({day_of_week})
Current Load: {current_load:,.0f} MW
Average Load: {mean_load:,.0f} MW
Typical Range: {min_load:,.0f} - {max_load:,.0f} MW

Generate forecasts starting from {forecast_start}.

Output ONLY valid JSON:
{{
  "forecasts": [
    {{"hour": 1, "load_mw": <value>, "confidence": <0-100>}},
    ... (24 total)
  ]
}}

Constraints:
- All loads between {min_bound:,.0f} and {max_bound:,.0f} MW
- Smooth transitions (no sudden jumps)
- Exactly 24 forecasts
'''
    
    def build(self, context: "ForecastContext") -> str:
        """Build a simplified forecast prompt."""
        return self._SIMPLE_TEMPLATE.format(
            utility_name=context.utility_name,
            current_date=context.current_date,
            day_of_week=context.day_of_week,
            current_load=float(context.current_load),
            mean_load=context.stats.mean,
            min_load=context.stats.min_val,
            max_load=context.stats.max_val,
            forecast_start=context.forecast_start,
            min_bound=context.min_bound,
            max_bound=context.max_bound,
        )
