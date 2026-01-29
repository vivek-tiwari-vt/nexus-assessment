"""
Data Preparation Service - Transforms raw data into ForecastContext.

Research insight: Statistical summaries outperform raw numbers for LLM forecasting.
This service computes the statistical features needed for effective prompts.
"""

from __future__ import annotations

import logging
from datetime import datetime

import numpy as np
import pandas as pd

from src.application.protocols import DataPreparerProtocol
from src.domain.forecast_context import (
    DailyPattern,
    ForecastContext,
    HourlyPattern,
    StatisticalSummary,
)
from src.domain.value_objects import LoadMW

logger = logging.getLogger(__name__)


class DataPreparationService(DataPreparerProtocol):
    """Prepares statistical context for LLM forecasting.
    
    Transforms raw DataFrame into ForecastContext with:
    - Statistical summaries (mean, std, min, max)
    - Hourly patterns (typical load by hour)
    - Daily patterns (weekday vs weekend)
    - Trend analysis
    - Cycle position detection
    
    Single Responsibility: Only prepares data, doesn't forecast.
    """
    
    def __init__(self, context_hours: int = 168):
        """Initialize with context window size.
        
        Args:
            context_hours: Hours of historical data to use (default 168 = 7 days)
        """
        self._context_hours = context_hours
    
    def prepare(
        self,
        df: pd.DataFrame,
        target_timestamp: datetime,
        utility_name: str,
    ) -> ForecastContext:
        """Prepare forecast context from historical data.
        
        Args:
            df: Historical data with 'timestamp' and 'load' columns
            target_timestamp: Target forecast start time
            utility_name: Name of the utility
            
        Returns:
            Complete ForecastContext ready for prompt building
        """
        # Get context window (data before target timestamp)
        context = self._get_context_window(df, target_timestamp)
        
        # Compute statistics
        stats = self._compute_statistics(context)
        
        # Compute hourly patterns
        hourly_patterns = self._compute_hourly_patterns(context)
        
        # Compute daily patterns
        daily_patterns = self._compute_daily_patterns(context)
        
        # Analyze trend
        trend_description = self._analyze_trend(context)
        
        # Get current state
        current_load = LoadMW(float(context["load"].iloc[-1]))
        recent_change = float(
            context["load"].iloc[-1] - context["load"].iloc[-2]
        ) if len(context) > 1 else 0.0
        
        # Detect cycle position
        cycle_position = ForecastContext.detect_cycle_position(target_timestamp.hour)
        
        # Detect season
        season = ForecastContext.detect_season(target_timestamp)
        
        # Find peak and trough hours
        hourly_avg = context.groupby(context["timestamp"].dt.hour)["load"].mean()
        peak_hour = int(hourly_avg.idxmax())
        trough_hour = int(hourly_avg.idxmin())
        
        # Weekday/weekend averages
        context_with_dow = context.copy()
        context_with_dow["dow"] = context_with_dow["timestamp"].dt.dayofweek
        weekday_avg = float(context_with_dow[context_with_dow["dow"] < 5]["load"].mean())
        weekend_avg = float(context_with_dow[context_with_dow["dow"] >= 5]["load"].mean())
        
        # Handle case where no weekend data exists
        if np.isnan(weekend_avg):
            weekend_avg = weekday_avg * 0.92  # Typical weekend is ~8% lower
        
        return ForecastContext(
            utility_name=utility_name,
            target_timestamp=target_timestamp,
            current_load=current_load,
            recent_change=recent_change,
            cycle_position=cycle_position,
            stats=stats,
            hourly_patterns=hourly_patterns,
            daily_patterns=daily_patterns,
            trend_description=trend_description,
            season=season,
            peak_hour=peak_hour,
            peak_load=float(hourly_avg.max()),
            trough_hour=trough_hour,
            trough_load=float(hourly_avg.min()),
            weekday_avg=weekday_avg,
            weekend_avg=weekend_avg,
        )
    
    def _get_context_window(
        self,
        df: pd.DataFrame,
        target_timestamp: datetime,
    ) -> pd.DataFrame:
        """Extract the context window from historical data.
        
        Only uses data BEFORE target_timestamp to prevent data leakage.
        """
        df = df[df["timestamp"] < target_timestamp].copy()
        
        if len(df) < self._context_hours:
            logger.warning(
                f"Insufficient context: {len(df)} hours, expected {self._context_hours}"
            )
        
        return df.tail(self._context_hours)
    
    def _compute_statistics(self, context: pd.DataFrame) -> StatisticalSummary:
        """Compute statistical summary of the context window."""
        loads = context["load"]
        
        return StatisticalSummary(
            mean=float(loads.mean()),
            std=float(loads.std()),
            min_val=float(loads.min()),
            max_val=float(loads.max()),
            median=float(loads.median()),
        )
    
    def _compute_hourly_patterns(
        self,
        context: pd.DataFrame,
    ) -> tuple[HourlyPattern, ...]:
        """Compute hourly load patterns from context.
        
        Returns pattern for each hour 0-23.
        """
        context = context.copy()
        context["hour"] = context["timestamp"].dt.hour
        
        hourly_stats = context.groupby("hour")["load"].agg(["mean", "std", "min", "max"])
        
        patterns = []
        for hour in range(24):
            if hour in hourly_stats.index:
                row = hourly_stats.loc[hour]
                patterns.append(HourlyPattern(
                    hour=hour,
                    avg_load=float(row["mean"]),
                    std_load=float(row["std"]) if not np.isnan(row["std"]) else 0.0,
                    min_load=float(row["min"]),
                    max_load=float(row["max"]),
                ))
            else:
                # Fill missing hours with overall average
                mean_load = float(context["load"].mean())
                patterns.append(HourlyPattern(
                    hour=hour,
                    avg_load=mean_load,
                    std_load=0.0,
                    min_load=mean_load,
                    max_load=mean_load,
                ))
        
        return tuple(patterns)
    
    def _compute_daily_patterns(
        self,
        context: pd.DataFrame,
    ) -> tuple[DailyPattern, ...]:
        """Compute day-of-week patterns from context."""
        context = context.copy()
        context["dow"] = context["timestamp"].dt.dayofweek
        
        daily_stats = context.groupby("dow")["load"].mean()
        
        patterns = []
        for dow in range(7):
            avg_load = float(daily_stats.get(dow, context["load"].mean()))
            patterns.append(DailyPattern.create(dow, avg_load))
        
        return tuple(patterns)
    
    def _analyze_trend(self, context: pd.DataFrame) -> str:
        """Analyze the trend in the last 24 hours."""
        last_24h = context.tail(24)
        
        if len(last_24h) < 2:
            return "Insufficient data for trend analysis"
        
        # Linear regression slope
        x = np.arange(len(last_24h))
        y = last_24h["load"].values
        slope = np.polyfit(x, y, 1)[0]
        
        # Categorize trend
        if abs(slope) < 10:
            return "Stable - no significant trend"
        if slope > 50:
            return f"Strongly increasing (+{slope:.1f} MW/hour)"
        if slope > 0:
            return f"Slightly increasing (+{slope:.1f} MW/hour)"
        if slope < -50:
            return f"Strongly decreasing ({slope:.1f} MW/hour)"
        return f"Slightly decreasing ({slope:.1f} MW/hour)"
