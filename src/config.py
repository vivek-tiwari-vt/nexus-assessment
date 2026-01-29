"""
Configuration - Environment and application settings.

Loads configuration from environment variables and provides
centralized access to all settings.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Config:
    """Application configuration.
    
    Immutable configuration object with all settings.
    """
    
    # Data paths
    data_dir: Path
    output_dir: Path
    
    # API keys
    openrouter_api_key: str | None
    gemini_api_key: str | None
    
    # Forecasting settings
    context_hours: int
    forecast_hours: int
    
    # Validation settings
    max_validation_windows: int | None
    
    # Logging
    log_level: str
    
    def has_openrouter(self) -> bool:
        """Check if OpenRouter API key is configured."""
        return bool(self.openrouter_api_key)
    
    def has_gemini(self) -> bool:
        """Check if Gemini API key is configured."""
        return bool(self.gemini_api_key)
    
    def has_any_llm(self) -> bool:
        """Check if any LLM is configured."""
        return self.has_openrouter() or self.has_gemini()


def load_config(env_file: str | Path | None = None) -> Config:
    """Load configuration from environment.
    
    Args:
        env_file: Optional path to .env file (default: workspace root)
        
    Returns:
        Config object with all settings
    """
    # Load .env file if present
    if env_file:
        load_dotenv(env_file)
    else:
        load_dotenv()
    
    # Determine workspace root
    workspace_root = Path(__file__).parent.parent
    
    return Config(
        # Data paths
        data_dir=Path(os.getenv("DATA_DIR", workspace_root / "data")),
        output_dir=Path(os.getenv("OUTPUT_DIR", workspace_root / "outputs")),
        
        # API keys
        openrouter_api_key=os.getenv("OPENROUTER_API_KEY"),
        gemini_api_key=os.getenv("GEMINI_API_KEY"),
        
        # Forecasting settings
        context_hours=int(os.getenv("CONTEXT_HOURS", "168")),  # 7 days
        forecast_hours=int(os.getenv("FORECAST_HOURS", "24")),  # 1 day
        
        # Validation settings
        max_validation_windows=int(os.getenv("MAX_WINDOWS", "0")) or None,
        
        # Logging
        log_level=os.getenv("LOG_LEVEL", "INFO"),
    )


# Default configuration (loaded on import)
_config: Config | None = None


def get_config() -> Config:
    """Get the global configuration.
    
    Lazily loads configuration on first access.
    """
    global _config
    if _config is None:
        _config = load_config()
    return _config
