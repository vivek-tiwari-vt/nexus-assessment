"""
Forecast Context - Data structures for LLM prompt generation.

These value objects represent the statistical context that gets
formatted into the prompt. Research shows: statistical summaries
outperform raw numbers for LLM forecasting.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Sequence

from src.domain.value_objects import LoadMW


@dataclass(frozen=True)
class StatisticalSummary:
    """Statistical summary of historical load data.
    
    Research insight: LLMs understand patterns better than raw numbers.
    This encapsulates the key statistics needed for forecasting.
    """
    
    mean: float
    std: float
    min_val: float
    max_val: float
    median: float
    
    def __post_init__(self) -> None:
        if self.std < 0:
            raise ValueError("Standard deviation cannot be negative")
        if self.min_val > self.max_val:
            raise ValueError("Min cannot exceed max")
    
    @property
    def coeff_variation(self) -> float:
        """Coefficient of variation as percentage."""
        if self.mean == 0:
            return 0.0
        return (self.std / self.mean) * 100
    
    @property
    def range(self) -> float:
        """Range of load values."""
        return self.max_val - self.min_val
    
    def format_text(self) -> str:
        """Format as human-readable text for prompt."""
        return f"""Mean Load:         {self.mean:>12,.2f} MW
Median Load:       {self.median:>12,.2f} MW
Std Deviation:     {self.std:>12,.2f} MW
Min Load:          {self.min_val:>12,.2f} MW
Max Load:          {self.max_val:>12,.2f} MW
Range:             {self.range:>12,.2f} MW
Coeff. Variation:  {self.coeff_variation:>11.1f}%"""


@dataclass(frozen=True)
class HourlyPattern:
    """Pattern statistics for a specific hour of day.
    
    Captures the typical behavior at each hour based on historical data.
    """
    
    hour: int  # 0-23
    avg_load: float
    std_load: float
    min_load: float
    max_load: float
    
    def __post_init__(self) -> None:
        if not 0 <= self.hour <= 23:
            raise ValueError(f"Hour must be 0-23, got {self.hour}")
    
    def format_text(self) -> str:
        """Format as single line for prompt."""
        return (
            f"  {self.hour:02d}:00 → Avg: {self.avg_load:>8,.0f} MW "
            f"(Range: {self.min_load:>8,.0f} - {self.max_load:>8,.0f} MW)"
        )


@dataclass(frozen=True)
class DailyPattern:
    """Pattern statistics for a day of week.
    
    Captures weekday vs weekend differences.
    """
    
    day_of_week: int  # 0=Monday, 6=Sunday
    day_name: str
    avg_load: float
    
    _DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
    
    def __post_init__(self) -> None:
        if not 0 <= self.day_of_week <= 6:
            raise ValueError(f"Day of week must be 0-6, got {self.day_of_week}")
    
    @classmethod
    def create(cls, day_of_week: int, avg_load: float) -> "DailyPattern":
        """Factory method that automatically sets day name."""
        return cls(
            day_of_week=day_of_week,
            day_name=cls._DAYS[day_of_week],
            avg_load=avg_load,
        )
    
    def format_text(self) -> str:
        """Format as single line for prompt."""
        return f"  {self.day_name}: {self.avg_load:>8,.0f} MW"


@dataclass(frozen=True)
class ForecastContext:
    """Complete context for generating a forecast prompt.
    
    This is the primary input to the prompt builder.
    Contains all statistical and contextual information needed.
    """
    
    # Identity
    utility_name: str
    target_timestamp: datetime
    
    # Current state
    current_load: LoadMW
    recent_change: float  # MW change from previous hour
    cycle_position: str  # e.g., "Morning ramp-up", "Evening peak"
    
    # Statistical context
    stats: StatisticalSummary
    hourly_patterns: tuple[HourlyPattern, ...]
    daily_patterns: tuple[DailyPattern, ...]
    
    # Trend analysis
    trend_description: str
    
    # Temporal context
    season: str  # "Winter", "Spring", "Summer", "Fall"
    
    # Peak/trough identification
    peak_hour: int
    peak_load: float
    trough_hour: int
    trough_load: float
    
    # Weekday/weekend averages
    weekday_avg: float
    weekend_avg: float
    
    def __post_init__(self) -> None:
        if len(self.hourly_patterns) != 24:
            raise ValueError(
                f"Must have 24 hourly patterns, got {len(self.hourly_patterns)}"
            )
    
    @property
    def min_bound(self) -> float:
        """Lower forecast bound (85% of historical min)."""
        return self.stats.min_val * 0.85
    
    @property
    def max_bound(self) -> float:
        """Upper forecast bound (115% of historical max)."""
        return self.stats.max_val * 1.15
    
    @property
    def current_date(self) -> str:
        """Formatted date string."""
        return self.target_timestamp.strftime("%Y-%m-%d")
    
    @property
    def day_of_week(self) -> str:
        """Day name (e.g., "Monday")."""
        return self.target_timestamp.strftime("%A")
    
    @property
    def is_weekend(self) -> bool:
        """True if Saturday or Sunday."""
        return self.target_timestamp.weekday() >= 5
    
    @property
    def forecast_start(self) -> str:
        """Formatted forecast start timestamp."""
        return self.target_timestamp.strftime("%Y-%m-%d %H:%M")
    
    def format_hourly_patterns(self) -> str:
        """Format all hourly patterns for prompt."""
        return "\n".join(p.format_text() for p in self.hourly_patterns)
    
    def format_daily_patterns(self) -> str:
        """Format all daily patterns for prompt."""
        return "\n".join(p.format_text() for p in self.daily_patterns)
    
    @staticmethod
    def detect_season(timestamp: datetime) -> str:
        """Detect season from timestamp."""
        month = timestamp.month
        if month in (12, 1, 2):
            return "Winter"
        if month in (3, 4, 5):
            return "Spring"
        if month in (6, 7, 8):
            return "Summer"
        return "Fall"
    
    @staticmethod
    def detect_cycle_position(hour: int) -> str:
        """Detect position in daily load cycle."""
        if 4 <= hour < 9:
            return "Morning ramp-up"
        if 9 <= hour < 17:
            return "Midday plateau"
        if 17 <= hour < 22:
            return "Evening peak period"
        return "Overnight trough"
