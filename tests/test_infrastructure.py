"""Tests for infrastructure layer components."""

import json
from datetime import datetime

import numpy as np
import pytest

from src.infrastructure.parsing.response_parser import ForecastResponseParser
from src.infrastructure.post_processing.pipeline import (
    PostProcessingConfig,
    PostProcessingPipeline,
    BiasCorrector,
    VolatilityCalibrator,
    TransitionSmoother,
    BoundsClipper,
)
from src.application.protocols import ParseError


class TestForecastResponseParser:
    """Tests for response parsing."""
    
    @pytest.fixture
    def parser(self):
        return ForecastResponseParser()
    
    @pytest.fixture
    def valid_response(self):
        """Create a valid JSON response."""
        forecasts = [
            {
                "hour": i + 1,
                "load_mw": 15000 + i * 100,
                "confidence": 85,
                "rationale": f"Hour {i+1} forecast",
            }
            for i in range(24)
        ]
        return json.dumps({"forecasts": forecasts, "reasoning": {"test": "value"}})
    
    def test_parse_valid_json(self, parser, valid_response):
        """Parser handles clean JSON correctly."""
        result = parser.parse(valid_response, datetime(2024, 1, 1))
        
        assert len(result.forecasts) == 24
        assert result.forecasts[0].hour == 1
        assert float(result.forecasts[0].load) == 15000
    
    def test_parse_json_in_markdown(self, parser):
        """Parser extracts JSON from markdown code blocks."""
        forecasts = [
            {"hour": i + 1, "load_mw": 15000, "confidence": 85}
            for i in range(24)
        ]
        response = f"""Here is the forecast:
        
```json
{json.dumps({"forecasts": forecasts})}
```

That's my analysis."""
        
        result = parser.parse(response, datetime(2024, 1, 1))
        assert len(result.forecasts) == 24
    
    def test_reject_missing_forecasts(self, parser):
        """Parser rejects response without forecasts key."""
        with pytest.raises(ParseError, match="Missing 'forecasts'"):
            parser.parse('{"data": []}', datetime(2024, 1, 1))
    
    def test_reject_wrong_count(self, parser):
        """Parser rejects response with wrong forecast count."""
        forecasts = [
            {"hour": i + 1, "load_mw": 15000, "confidence": 85}
            for i in range(12)  # Only 12
        ]
        with pytest.raises(ParseError, match="Expected 24"):
            parser.parse(json.dumps({"forecasts": forecasts}), datetime(2024, 1, 1))


class TestPostProcessingPipeline:
    """Tests for post-processing components."""
    
    @pytest.fixture
    def config(self):
        return PostProcessingConfig()
    
    @pytest.fixture
    def reference_data(self):
        """Historical data with known statistics."""
        np.random.seed(42)
        return np.random.normal(15000, 1500, 168)  # 7 days
    
    def test_bias_correction(self, config, reference_data):
        """BiasCorrector reduces systematic bias."""
        corrector = BiasCorrector(config)
        
        # Forecast with +1000 MW bias
        biased_forecast = np.full(24, 16000.0)
        reference_mean = np.mean(reference_data)  # ~15000
        
        corrected = corrector.process(biased_forecast, reference_data)
        corrected_mean = np.mean(corrected)
        
        # Should be closer to reference mean
        assert abs(corrected_mean - reference_mean) < abs(16000 - reference_mean)
    
    def test_volatility_calibration(self, config, reference_data):
        """VolatilityCalibrator adjusts forecast std."""
        calibrator = VolatilityCalibrator(config)
        
        # Forecast with too little volatility
        flat_forecast = np.full(24, 15000.0)  # std = 0
        
        calibrated = calibrator.process(flat_forecast, reference_data)
        
        # Mean should be preserved
        assert np.isclose(np.mean(calibrated), 15000.0, rtol=0.01)
    
    def test_transition_smoother(self, config, reference_data):
        """TransitionSmoother limits hour-to-hour changes."""
        smoother = TransitionSmoother(config)
        
        # Forecast with unrealistic jump
        forecast = np.array([15000.0] * 12 + [20000.0] * 12)  # 5000 MW jump
        
        smoothed = smoother.process(forecast, reference_data)
        
        # Check that no single jump exceeds max
        changes = np.abs(np.diff(smoothed))
        assert np.all(changes <= config.max_hourly_change)
    
    def test_bounds_clipper(self, config, reference_data):
        """BoundsClipper keeps values in range."""
        clipper = BoundsClipper(config)
        
        # Forecast with extreme values
        forecast = np.array([5000.0] + [15000.0] * 22 + [30000.0])
        
        clipped = clipper.process(forecast, reference_data)
        
        # Calculate expected bounds
        mean = np.mean(reference_data)
        std = np.std(reference_data)
        min_bound = mean - config.bound_multiplier * std
        max_bound = mean + config.bound_multiplier * std
        
        assert np.all(clipped >= max(0, min_bound))
        assert np.all(clipped <= max_bound)
    
    def test_full_pipeline(self, reference_data):
        """Full pipeline applies all corrections."""
        pipeline = PostProcessingPipeline()
        
        # Bad forecast: biased, flat, with jumps
        bad_forecast = np.concatenate([
            np.full(12, 17000.0),  # Biased high
            np.full(12, 25000.0),  # Extreme jump
        ])
        
        processed = pipeline.process(bad_forecast, reference_data)
        
        # Should be closer to historical patterns
        assert len(processed) == 24
        assert np.std(processed) > 0  # Not flat
        
        # No extreme jumps
        changes = np.abs(np.diff(processed))
        assert np.all(changes <= 1200)


class TestPromptBuilder:
    """Tests for prompt builder."""
    
    def test_prompt_contains_utility_info(self):
        """Prompt includes utility name and context."""
        from src.infrastructure.prompts.builder import ForecastPromptBuilder
        from src.domain.forecast_context import ForecastContext, StatisticalSummary, HourlyPattern, DailyPattern
        from src.domain.value_objects import LoadMW
        
        builder = ForecastPromptBuilder()
        
        # Create minimal context
        context = ForecastContext(
            utility_name="Test_Utility",
            target_timestamp=datetime(2024, 1, 15, 12, 0),
            current_load=LoadMW(15000.0),
            recent_change=100.0,
            cycle_position="Midday plateau",
            stats=StatisticalSummary(
                mean=15000.0, std=1500.0,
                min_val=10000.0, max_val=20000.0,
                median=14800.0,
            ),
            hourly_patterns=tuple(
                HourlyPattern(h, 15000.0, 500.0, 14000.0, 16000.0)
                for h in range(24)
            ),
            daily_patterns=tuple(
                DailyPattern.create(d, 15000.0)
                for d in range(7)
            ),
            trend_description="Stable",
            season="Winter",
            peak_hour=18,
            peak_load=18000.0,
            trough_hour=4,
            trough_load=11000.0,
            weekday_avg=15500.0,
            weekend_avg=14200.0,
        )
        
        prompt = builder.build(context)
        
        assert "Test_Utility" in prompt
        assert "2024-01-15" in prompt
        assert "15,000" in prompt  # Current load
        assert "Winter" in prompt
        assert "JSON" in prompt  # Output format
