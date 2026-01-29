"""Tests for domain layer value objects and metrics."""

from datetime import datetime, timedelta

import numpy as np
import pytest

from src.domain.value_objects import (
    LoadMW,
    Confidence,
    HourlyForecast,
    ForecastWindow,
)
from src.domain.forecast_context import (
    StatisticalSummary,
    HourlyPattern,
    DailyPattern,
    ForecastContext,
)
from src.domain.metrics import ForecastMetrics, MetricsCalculator


class TestLoadMW:
    """Tests for LoadMW value object."""
    
    def test_create_valid_load(self):
        """LoadMW accepts valid positive values."""
        load = LoadMW(15000.0)
        assert float(load) == 15000.0
    
    def test_reject_negative_load(self):
        """LoadMW rejects negative values."""
        with pytest.raises(ValueError, match="negative"):
            LoadMW(-100.0)
    
    def test_reject_excessive_load(self):
        """LoadMW rejects values exceeding maximum."""
        with pytest.raises(ValueError, match="exceeds maximum"):
            LoadMW(300_000.0)
    
    def test_load_is_immutable(self):
        """LoadMW is frozen and cannot be modified."""
        load = LoadMW(15000.0)
        with pytest.raises(AttributeError):
            load.value = 20000.0


class TestConfidence:
    """Tests for Confidence value object."""
    
    def test_create_valid_confidence(self):
        """Confidence accepts valid 0-100 values."""
        conf = Confidence(85)
        assert int(conf) == 85
    
    def test_reject_negative_confidence(self):
        """Confidence rejects negative values."""
        with pytest.raises(ValueError, match="0-100"):
            Confidence(-10)
    
    def test_reject_over_100(self):
        """Confidence rejects values over 100."""
        with pytest.raises(ValueError, match="0-100"):
            Confidence(150)
    
    def test_high_confidence_property(self):
        """is_high returns True for >= 80."""
        assert Confidence(85).is_high
        assert not Confidence(75).is_high
    
    def test_low_confidence_property(self):
        """is_low returns True for < 50."""
        assert Confidence(40).is_low
        assert not Confidence(60).is_low


class TestHourlyForecast:
    """Tests for HourlyForecast value object."""
    
    def test_create_valid_forecast(self):
        """HourlyForecast accepts valid parameters."""
        fc = HourlyForecast(
            hour=1,
            timestamp=datetime(2024, 1, 1, 0, 0),
            load=LoadMW(15000.0),
            confidence=Confidence(85),
            rationale="Morning ramp-up expected",
        )
        assert fc.hour == 1
        assert fc.load_value == 15000.0
    
    def test_reject_invalid_hour(self):
        """HourlyForecast rejects hours outside 1-24."""
        with pytest.raises(ValueError, match="1-24"):
            HourlyForecast(
                hour=0,
                timestamp=datetime(2024, 1, 1),
                load=LoadMW(15000.0),
                confidence=Confidence(85),
                rationale="",
            )


class TestForecastWindow:
    """Tests for ForecastWindow collection."""
    
    def test_create_from_loads(self):
        """ForecastWindow.from_loads creates valid window."""
        loads = list(range(10000, 10024))  # 24 values
        start = datetime(2024, 1, 1, 0, 0)
        
        window = ForecastWindow.from_loads(
            loads=loads,
            start_timestamp=start,
            reasoning={"test": "value"},
        )
        
        assert len(window.forecasts) == 24
        assert window.forecasts[0].hour == 1
        assert window.forecasts[23].hour == 24
        assert window.load_values[0] == 10000
    
    def test_reject_wrong_count(self):
        """ForecastWindow rejects non-24 forecast counts."""
        with pytest.raises(ValueError, match="24"):
            ForecastWindow.from_loads(
                loads=list(range(12)),  # Only 12
                start_timestamp=datetime(2024, 1, 1),
            )
    
    def test_load_values_property(self):
        """load_values returns numpy array."""
        window = ForecastWindow.from_loads(
            loads=[15000.0] * 24,
            start_timestamp=datetime(2024, 1, 1),
        )
        
        values = window.load_values
        assert isinstance(values, np.ndarray)
        assert len(values) == 24
        assert np.all(values == 15000.0)


class TestStatisticalSummary:
    """Tests for StatisticalSummary value object."""
    
    def test_create_valid_summary(self):
        """StatisticalSummary accepts valid statistics."""
        stats = StatisticalSummary(
            mean=15000.0,
            std=1500.0,
            min_val=10000.0,
            max_val=20000.0,
            median=14800.0,
        )
        
        assert stats.mean == 15000.0
        assert stats.coeff_variation == 10.0  # 1500/15000 * 100
        assert stats.range == 10000.0
    
    def test_reject_negative_std(self):
        """StatisticalSummary rejects negative std."""
        with pytest.raises(ValueError, match="negative"):
            StatisticalSummary(
                mean=15000.0,
                std=-100.0,
                min_val=10000.0,
                max_val=20000.0,
                median=14800.0,
            )


class TestMetricsCalculator:
    """Tests for MetricsCalculator."""
    
    def test_perfect_forecast(self):
        """Perfect forecast has zero errors and R²=1."""
        actual = np.array([100, 200, 300, 400, 500])
        predicted = actual.copy()
        
        metrics = MetricsCalculator.calculate(actual, predicted)
        
        assert metrics.mae == 0.0
        assert metrics.mape == 0.0
        assert metrics.rmse == 0.0
        assert metrics.r_squared == 1.0
    
    def test_constant_error(self):
        """Constant offset gives predictable MAE."""
        actual = np.array([100, 200, 300, 400, 500])
        predicted = actual + 10  # Constant offset
        
        metrics = MetricsCalculator.calculate(actual, predicted)
        
        assert metrics.mae == 10.0
        assert metrics.rmse == 10.0
    
    def test_r_squared_range(self):
        """R² should typically be between 0 and 1 for reasonable predictions."""
        actual = np.array([100, 200, 300, 400, 500])
        predicted = np.array([110, 190, 310, 390, 510])  # Close but not perfect
        
        metrics = MetricsCalculator.calculate(actual, predicted)
        
        assert 0 < metrics.r_squared < 1
    
    def test_aggregate_metrics(self):
        """Aggregation weights by sample count."""
        m1 = ForecastMetrics(mae=100, mape=0.1, rmse=120, r_squared=0.8, n_samples=24)
        m2 = ForecastMetrics(mae=200, mape=0.2, rmse=220, r_squared=0.6, n_samples=24)
        
        agg = MetricsCalculator.aggregate([m1, m2])
        
        assert agg.mae == 150.0  # Average
        assert agg.n_samples == 48


class TestDailyPattern:
    """Tests for DailyPattern value object."""
    
    def test_create_with_factory(self):
        """DailyPattern.create sets day name automatically."""
        pattern = DailyPattern.create(0, 15000.0)  # Monday
        
        assert pattern.day_of_week == 0
        assert pattern.day_name == "Monday"
        assert pattern.avg_load == 15000.0
    
    def test_reject_invalid_dow(self):
        """DailyPattern rejects invalid day of week."""
        with pytest.raises(ValueError, match="0-6"):
            DailyPattern(day_of_week=7, day_name="Invalid", avg_load=15000.0)
