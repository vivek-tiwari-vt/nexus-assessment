"""
Protocols (Interfaces) for Dependency Inversion.

Following DIP: High-level modules depend on abstractions, not concrete implementations.
These protocols define contracts that infrastructure components must implement.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

import numpy as np
import pandas as pd

if TYPE_CHECKING:
    from datetime import datetime
    
    from src.domain.forecast_context import ForecastContext
    from src.domain.value_objects import ForecastWindow


@runtime_checkable
class LLMClientProtocol(Protocol):
    """Protocol for LLM API clients.
    
    Any LLM client (DeepSeek, Gemini, etc.) must implement this interface.
    This allows swapping implementations without changing service code.
    """
    
    def generate(self, prompt: str) -> str:
        """Generate response from prompt.
        
        Args:
            prompt: The complete prompt to send to the LLM
            
        Returns:
            Raw response text from the LLM
            
        Raises:
            LLMError: If the API call fails
        """
        ...
    
    @property
    def model_name(self) -> str:
        """Return the name of the model being used."""
        ...


@runtime_checkable
class DataLoaderProtocol(Protocol):
    """Protocol for loading utility data.
    
    Abstracts data source (CSV, database, API, etc.).
    """
    
    def load(self, utility_id: int) -> pd.DataFrame:
        """Load historical data for a utility.
        
        Args:
            utility_id: Utility identifier (1, 2, or 3)
            
        Returns:
            DataFrame with 'timestamp' and 'load' columns
            
        Raises:
            DataLoadError: If data cannot be loaded
        """
        ...
    
    def get_available_utilities(self) -> list[int]:
        """Return list of available utility IDs."""
        ...


@runtime_checkable
class PromptBuilderProtocol(Protocol):
    """Protocol for building forecast prompts.
    
    Transforms ForecastContext into an LLM-ready prompt string.
    """
    
    def build(self, context: "ForecastContext") -> str:
        """Build the forecast prompt from context.
        
        Args:
            context: Complete forecast context with statistical summaries
            
        Returns:
            Formatted prompt string ready for LLM
        """
        ...


@runtime_checkable
class ResponseParserProtocol(Protocol):
    """Protocol for parsing LLM responses.
    
    Extracts structured forecast data from raw LLM output.
    """
    
    def parse(self, response: str, start_timestamp: "datetime") -> "ForecastWindow":
        """Parse LLM response into ForecastWindow.
        
        Args:
            response: Raw response text from LLM
            start_timestamp: Expected start time for forecasts
            
        Returns:
            Validated ForecastWindow
            
        Raises:
            ParseError: If response cannot be parsed
        """
        ...


@runtime_checkable
class PostProcessorProtocol(Protocol):
    """Protocol for post-processing forecasts.
    
    Applies bias correction, calibration, and smoothing.
    """
    
    def process(
        self,
        raw_forecast: np.ndarray,
        historical_data: np.ndarray,
    ) -> np.ndarray:
        """Post-process raw forecast values.
        
        Args:
            raw_forecast: 24-element array of raw LLM forecasts (MW)
            historical_data: Historical load data for calibration
            
        Returns:
            Processed forecast array with bias correction and smoothing
        """
        ...


@runtime_checkable
class DataPreparerProtocol(Protocol):
    """Protocol for preparing forecast context from raw data.
    
    Transforms raw DataFrame into ForecastContext with statistical summaries.
    """
    
    def prepare(
        self,
        df: pd.DataFrame,
        target_timestamp: "datetime",
        utility_name: str,
    ) -> "ForecastContext":
        """Prepare forecast context from historical data.
        
        Args:
            df: Historical data with 'timestamp' and 'load' columns
            target_timestamp: Target forecast start time
            utility_name: Name of the utility
            
        Returns:
            ForecastContext ready for prompt building
        """
        ...


class LLMError(Exception):
    """Raised when LLM API call fails."""
    
    def __init__(self, message: str, model_name: str = "", cause: Exception | None = None):
        super().__init__(message)
        self.model_name = model_name
        self.cause = cause


class DataLoadError(Exception):
    """Raised when data cannot be loaded."""
    
    def __init__(self, message: str, utility_id: int | None = None):
        super().__init__(message)
        self.utility_id = utility_id


class ParseError(Exception):
    """Raised when LLM response cannot be parsed."""
    
    def __init__(self, message: str, raw_response: str = ""):
        super().__init__(message)
        self.raw_response = raw_response[:500] if raw_response else ""
