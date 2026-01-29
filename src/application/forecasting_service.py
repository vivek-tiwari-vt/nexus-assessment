"""
Forecasting Service - Main orchestrator for the forecasting pipeline.

Following the Coordinator pattern: orchestrates the workflow without doing the work.
Each step is delegated to specialized components via protocols.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from src.application.protocols import (
    DataPreparerProtocol,
    LLMClientProtocol,
    LLMError,
    ParseError,
    PostProcessorProtocol,
    PromptBuilderProtocol,
    ResponseParserProtocol,
)
from src.domain.value_objects import ForecastWindow

if TYPE_CHECKING:
    from src.domain.forecast_context import ForecastContext

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ForecastResult:
    """Result of a forecast operation.
    
    Contains both raw and processed forecasts, plus context.
    """
    
    raw_window: ForecastWindow  # Original LLM output
    processed_loads: np.ndarray  # After bias correction
    context: "ForecastContext"  # Input context used
    
    @property
    def final_loads(self) -> np.ndarray:
        """Get the final processed load values."""
        return self.processed_loads


class ForecastingService:
    """Orchestrates the complete forecasting pipeline.
    
    Follows Tell-Don't-Ask: Commands components, doesn't query and decide.
    Follows DIP: Depends on abstractions (protocols), not concrete implementations.
    
    The service has ONE reason to change: if the pipeline steps change.
    Each step's implementation is delegated to injected dependencies.
    """
    
    def __init__(
        self,
        data_preparer: DataPreparerProtocol,
        prompt_builder: PromptBuilderProtocol,
        llm_client: LLMClientProtocol,
        response_parser: ResponseParserProtocol,
        post_processor: PostProcessorProtocol,
    ):
        """Initialize with all required dependencies.
        
        All dependencies are injected, allowing easy testing and swapping.
        """
        self._data_preparer = data_preparer
        self._prompt_builder = prompt_builder
        self._llm_client = llm_client
        self._response_parser = response_parser
        self._post_processor = post_processor
    
    def forecast(
        self,
        historical_data: pd.DataFrame,
        target_timestamp: datetime,
        utility_name: str,
    ) -> ForecastResult:
        """Generate 24-hour forecast for the given timestamp.
        
        This is the main entry point for forecasting. It orchestrates:
        1. Data preparation (statistical summaries)
        2. Prompt building
        3. LLM inference
        4. Response parsing
        5. Post-processing (bias correction, calibration)
        
        Args:
            historical_data: DataFrame with 'timestamp' and 'load' columns
            target_timestamp: Start time for the 24-hour forecast
            utility_name: Name of the utility being forecasted
            
        Returns:
            ForecastResult with raw and processed forecasts
            
        Raises:
            LLMError: If LLM call fails after retries
            ParseError: If response cannot be parsed
        """
        # Step 1: Prepare context (statistical summaries)
        logger.info(f"Preparing forecast context for {utility_name} at {target_timestamp}")
        context = self._data_preparer.prepare(
            historical_data, target_timestamp, utility_name
        )
        
        # Step 2: Build prompt
        logger.debug("Building prompt from context")
        prompt = self._prompt_builder.build(context)
        
        # Step 3: Call LLM
        logger.info(f"Calling LLM: {self._llm_client.model_name}")
        response = self._llm_client.generate(prompt)
        
        # Step 4: Parse response
        logger.debug("Parsing LLM response")
        raw_window = self._response_parser.parse(response, target_timestamp)
        
        # Step 5: Post-process
        logger.debug("Applying post-processing")
        historical_loads = historical_data["load"].tail(168).values
        processed_loads = self._post_processor.process(
            raw_window.load_values, historical_loads
        )
        
        logger.info(
            f"Forecast complete: {len(processed_loads)} hours, "
            f"mean={np.mean(processed_loads):,.0f} MW"
        )
        
        return ForecastResult(
            raw_window=raw_window,
            processed_loads=processed_loads,
            context=context,
        )
    
    def forecast_with_retry(
        self,
        historical_data: pd.DataFrame,
        target_timestamp: datetime,
        utility_name: str,
        max_retries: int = 3,
    ) -> ForecastResult:
        """Forecast with automatic retry on failure.
        
        Implements exponential backoff for transient errors.
        """
        import time
        
        last_error: Exception | None = None
        
        for attempt in range(max_retries):
            try:
                return self.forecast(historical_data, target_timestamp, utility_name)
            except (LLMError, ParseError) as e:
                last_error = e
                wait_time = 2 ** attempt
                logger.warning(
                    f"Attempt {attempt + 1}/{max_retries} failed: {e}. "
                    f"Retrying in {wait_time}s..."
                )
                time.sleep(wait_time)
        
        raise LLMError(
            f"All {max_retries} forecast attempts failed",
            model_name=self._llm_client.model_name,
            cause=last_error,
        )
