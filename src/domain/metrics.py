"""
Forecast Metrics - Value objects for accuracy measurement.

Following time-series forecasting best practices:
- MAE: Mean Absolute Error (interpretable in MW)
- MAPE: Mean Absolute Percentage Error (relative accuracy)
- RMSE: Root Mean Squared Error (penalizes large errors)
- R²: Coefficient of determination (explained variance)
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class ForecastMetrics:
    """Immutable forecast accuracy metrics.
    
    All metrics are calculated on the same actual vs predicted pair.
    """
    
    mae: float   # Mean Absolute Error (MW)
    mape: float  # Mean Absolute Percentage Error (0-1 scale)
    rmse: float  # Root Mean Squared Error (MW)
    r_squared: float  # Coefficient of determination
    n_samples: int  # Number of forecast hours evaluated
    
    def __post_init__(self) -> None:
        if self.mae < 0:
            raise ValueError("MAE cannot be negative")
        if self.mape < 0:
            raise ValueError("MAPE cannot be negative")
        if self.rmse < 0:
            raise ValueError("RMSE cannot be negative")
        if self.n_samples < 1:
            raise ValueError("Must have at least 1 sample")
    
    def __str__(self) -> str:
        """Human-readable summary."""
        return (
            f"MAE: {self.mae:,.2f} MW | "
            f"MAPE: {self.mape:.2%} | "
            f"RMSE: {self.rmse:,.2f} MW | "
            f"R²: {self.r_squared:.4f}"
        )
    
    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "mae": self.mae,
            "mape": self.mape,
            "rmse": self.rmse,
            "r_squared": self.r_squared,
            "n_samples": self.n_samples,
        }
    
    @property
    def mape_percent(self) -> float:
        """MAPE as percentage (0-100)."""
        return self.mape * 100
    
    @property
    def is_excellent(self) -> bool:
        """MAPE < 5% is considered excellent."""
        return self.mape < 0.05
    
    @property
    def is_good(self) -> bool:
        """MAPE < 10% is considered good."""
        return self.mape < 0.10
    
    @property
    def is_acceptable(self) -> bool:
        """MAPE < 15% is considered acceptable."""
        return self.mape < 0.15


class MetricsCalculator:
    """Calculates forecast accuracy metrics.
    
    Stateless calculator following Single Responsibility Principle.
    """
    
    @staticmethod
    def calculate(actual: np.ndarray, predicted: np.ndarray) -> ForecastMetrics:
        """Calculate all metrics from actual vs predicted arrays.
        
        Args:
            actual: Array of actual load values (MW)
            predicted: Array of predicted load values (MW)
            
        Returns:
            ForecastMetrics with all calculated values
            
        Raises:
            ValueError: If arrays are empty or different lengths
        """
        if len(actual) == 0:
            raise ValueError("Cannot calculate metrics on empty arrays")
        if len(actual) != len(predicted):
            raise ValueError(
                f"Arrays must be same length: actual={len(actual)}, "
                f"predicted={len(predicted)}"
            )
        
        # Ensure numpy arrays
        actual = np.asarray(actual)
        predicted = np.asarray(predicted)
        
        # MAE
        mae = float(np.mean(np.abs(actual - predicted)))
        
        # MAPE (handle division by zero)
        with np.errstate(divide="ignore", invalid="ignore"):
            ape = np.abs((actual - predicted) / actual)
            ape = np.where(np.isfinite(ape), ape, 0)
            mape = float(np.mean(ape))
        
        # RMSE
        rmse = float(np.sqrt(np.mean((actual - predicted) ** 2)))
        
        # R² (coefficient of determination)
        ss_res = np.sum((actual - predicted) ** 2)
        ss_tot = np.sum((actual - np.mean(actual)) ** 2)
        r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0.0
        
        return ForecastMetrics(
            mae=mae,
            mape=mape,
            rmse=rmse,
            r_squared=float(r_squared),
            n_samples=len(actual),
        )
    
    @staticmethod
    def aggregate(metrics_list: list[ForecastMetrics]) -> ForecastMetrics:
        """Aggregate multiple metrics into weighted average.
        
        Weights by number of samples in each.
        """
        if not metrics_list:
            raise ValueError("Cannot aggregate empty metrics list")
        
        total_samples = sum(m.n_samples for m in metrics_list)
        
        # Weighted averages
        mae = sum(m.mae * m.n_samples for m in metrics_list) / total_samples
        mape = sum(m.mape * m.n_samples for m in metrics_list) / total_samples
        rmse = sum(m.rmse * m.n_samples for m in metrics_list) / total_samples
        r_squared = sum(m.r_squared * m.n_samples for m in metrics_list) / total_samples
        
        return ForecastMetrics(
            mae=mae,
            mape=mape,
            rmse=rmse,
            r_squared=r_squared,
            n_samples=total_samples,
        )
