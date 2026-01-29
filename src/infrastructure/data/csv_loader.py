"""
CSV Data Loader - Loads utility load data from CSV files.

Implements DataLoaderProtocol for data access abstraction.
"""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from src.application.protocols import DataLoadError, DataLoaderProtocol

logger = logging.getLogger(__name__)


class CSVDataLoader(DataLoaderProtocol):
    """Loads utility data from CSV files.
    
    Expects files named 'Utility_{id}_data.csv' in the data directory.
    Implements DataLoaderProtocol for dependency injection.
    """
    
    def __init__(self, data_dir: str | Path):
        """Initialize with data directory path.
        
        Args:
            data_dir: Path to directory containing CSV files
        """
        self._data_dir = Path(data_dir)
        if not self._data_dir.exists():
            raise DataLoadError(f"Data directory not found: {self._data_dir}")
    
    def load(self, utility_id: int) -> pd.DataFrame:
        """Load historical data for a utility.
        
        Args:
            utility_id: Utility identifier (1, 2, or 3)
            
        Returns:
            DataFrame with 'timestamp' and 'load' columns, sorted by timestamp
            
        Raises:
            DataLoadError: If file not found or invalid format
        """
        file_path = self._data_dir / f"Utility_{utility_id}_data.csv"
        
        if not file_path.exists():
            raise DataLoadError(
                f"Data file not found: {file_path}",
                utility_id=utility_id,
            )
        
        logger.info(f"Loading data from {file_path}")
        
        try:
            df = pd.read_csv(file_path)
        except Exception as e:
            raise DataLoadError(
                f"Failed to read CSV: {e}",
                utility_id=utility_id,
            ) from e
        
        # Validate required columns
        df = self._validate_and_normalize(df, utility_id)
        
        logger.info(
            f"Loaded {len(df)} rows for Utility {utility_id}: "
            f"{df['timestamp'].min()} to {df['timestamp'].max()}"
        )
        
        return df
    
    def _validate_and_normalize(self, df: pd.DataFrame, utility_id: int) -> pd.DataFrame:
        """Validate and normalize the DataFrame format.
        
        Handles various column naming conventions and ensures consistent output.
        """
        # Find timestamp column
        timestamp_cols = [c for c in df.columns if "time" in c.lower() or "date" in c.lower()]
        if not timestamp_cols:
            raise DataLoadError(
                f"No timestamp column found in: {list(df.columns)}",
                utility_id=utility_id,
            )
        
        # Find load column
        load_cols = [c for c in df.columns if "load" in c.lower() or "mw" in c.lower()]
        if not load_cols:
            raise DataLoadError(
                f"No load column found in: {list(df.columns)}",
                utility_id=utility_id,
            )
        
        # Normalize column names
        result = pd.DataFrame({
            "timestamp": pd.to_datetime(df[timestamp_cols[0]]),
            "load": pd.to_numeric(df[load_cols[0]], errors="coerce"),
        })
        
        # Add utility name
        result["utility_name"] = f"Utility_{utility_id}"
        
        # Sort by timestamp
        result = result.sort_values("timestamp").reset_index(drop=True)
        
        # Remove any NaN values
        initial_len = len(result)
        result = result.dropna()
        if len(result) < initial_len:
            logger.warning(
                f"Dropped {initial_len - len(result)} rows with NaN values"
            )
        
        return result
    
    def get_available_utilities(self) -> list[int]:
        """Return list of available utility IDs.
        
        Scans data directory for Utility_*_data.csv files.
        """
        utilities = []
        for f in self._data_dir.glob("Utility_*_data.csv"):
            try:
                utility_id = int(f.stem.split("_")[1])
                utilities.append(utility_id)
            except (IndexError, ValueError):
                continue
        
        return sorted(utilities)
