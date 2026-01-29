"""
Value Objects for the forecasting domain.

Following clean code principles: Wrap primitives in domain objects.
These are immutable, validated at construction, and use domain language.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Sequence

import numpy as np


@dataclass(frozen=True)
class LoadMW:
    """Value object for electricity load in megawatts.
    
    Validates that load is within reasonable bounds.
    Immutable - once created, cannot be modified.
    """
    
    value: float
    
    # Domain constraints
    MIN_LOAD: float = 0.0
    MAX_LOAD: float = 200_000.0  # Maximum reasonable utility load
    
    def __post_init__(self) -> None:
        if self.value < self.MIN_LOAD:
            raise ValueError(f"Load cannot be negative: {self.value}")
        if self.value > self.MAX_LOAD:
            raise ValueError(f"Load {self.value} MW exceeds maximum {self.MAX_LOAD}")
    
    def __float__(self) -> float:
        return float(self.value)
    
    def __repr__(self) -> str:
        return f"LoadMW({self.value:,.2f})"


@dataclass(frozen=True)
class Confidence:
    """Confidence score between 0-100.
    
    Represents model's certainty in a forecast.
    """
    
    value: int
    
    def __post_init__(self) -> None:
        if not 0 <= self.value <= 100:
            raise ValueError(f"Confidence must be 0-100, got {self.value}")
    
    def __int__(self) -> int:
        return self.value
    
    @property
    def is_high(self) -> bool:
        """Confidence >= 80 is considered high."""
        return self.value >= 80
    
    @property
    def is_low(self) -> bool:
        """Confidence < 50 is considered low."""
        return self.value < 50


@dataclass(frozen=True)
class HourlyForecast:
    """Single hour forecast with metadata.
    
    Represents one data point in a 24-hour forecast window.
    """
    
    hour: int  # 1-24
    timestamp: datetime
    load: LoadMW
    confidence: Confidence
    rationale: str
    
    def __post_init__(self) -> None:
        if not 1 <= self.hour <= 24:
            raise ValueError(f"Hour must be 1-24, got {self.hour}")
    
    @property
    def load_value(self) -> float:
        """Get the raw load value for calculations."""
        return float(self.load)


@dataclass(frozen=True)
class ForecastWindow:
    """24-hour forecast collection.
    
    Immutable container for a complete forecast window.
    Validates that exactly 24 forecasts are provided.
    """
    
    forecasts: tuple[HourlyForecast, ...]
    reasoning: dict  # Chain-of-thought reasoning from LLM
    model_name: str = ""  # Which model generated this
    
    def __post_init__(self) -> None:
        if len(self.forecasts) != 24:
            raise ValueError(
                f"ForecastWindow must have exactly 24 forecasts, got {len(self.forecasts)}"
            )
        
        # Verify hours are sequential 1-24
        hours = [f.hour for f in self.forecasts]
        expected = list(range(1, 25))
        if hours != expected:
            raise ValueError(f"Hours must be 1-24 in sequence, got {hours}")
    
    @property
    def load_values(self) -> np.ndarray:
        """Get all load values as numpy array for calculations."""
        return np.array([f.load_value for f in self.forecasts])
    
    @property
    def confidence_values(self) -> np.ndarray:
        """Get all confidence values as numpy array."""
        return np.array([int(f.confidence) for f in self.forecasts])
    
    @property
    def mean_confidence(self) -> float:
        """Average confidence across all forecasts."""
        return float(np.mean(self.confidence_values))
    
    @property
    def start_timestamp(self) -> datetime:
        """Timestamp of first forecast hour."""
        return self.forecasts[0].timestamp
    
    @property
    def end_timestamp(self) -> datetime:
        """Timestamp of last forecast hour."""
        return self.forecasts[-1].timestamp
    
    @classmethod
    def from_loads(
        cls,
        loads: Sequence[float],
        start_timestamp: datetime,
        confidences: Sequence[int] | None = None,
        reasoning: dict | None = None,
        model_name: str = "",
    ) -> "ForecastWindow":
        """Factory method to create ForecastWindow from raw load values.
        
        Args:
            loads: 24 load values in MW
            start_timestamp: Timestamp for first forecast hour
            confidences: Optional 24 confidence values (default 75)
            reasoning: Optional chain-of-thought reasoning
            model_name: Name of model that generated forecast
        """
        from datetime import timedelta
        
        if len(loads) != 24:
            raise ValueError(f"Must provide exactly 24 loads, got {len(loads)}")
        
        if confidences is None:
            confidences = [75] * 24
        elif len(confidences) != 24:
            raise ValueError(f"Must provide exactly 24 confidences, got {len(confidences)}")
        
        forecasts = tuple(
            HourlyForecast(
                hour=i + 1,
                timestamp=start_timestamp + timedelta(hours=i),
                load=LoadMW(load),
                confidence=Confidence(conf),
                rationale="",
            )
            for i, (load, conf) in enumerate(zip(loads, confidences))
        )
        
        return cls(
            forecasts=forecasts,
            reasoning=reasoning or {},
            model_name=model_name,
        )
