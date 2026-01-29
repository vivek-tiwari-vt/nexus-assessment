"""
Forecast Response Parser - Robust JSON extraction from LLM output.

LLM responses can be messy. This parser handles:
- Direct JSON
- JSON in markdown code blocks
- JSON with surrounding text
- DeepSeek thinking blocks (<think>...</think>)
- Various formatting issues

Implements ResponseParserProtocol for dependency injection.

Guardrails:
- Minimum/maximum value validation
- Confidence bounds checking
- Fallback to lenient parsing
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from src.application.protocols import ParseError, ResponseParserProtocol
from src.domain.value_objects import (
    Confidence,
    ForecastWindow,
    HourlyForecast,
    LoadMW,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ParserGuardrails:
    """Guardrails for parsing validation.
    
    Single Responsibility: Only defines parsing thresholds.
    """
    
    min_load_mw: float = 0.0
    max_load_mw: float = 200_000.0
    default_confidence: int = 75
    min_valid_forecasts: int = 12  # Minimum to attempt salvage
    enable_lenient_fallback: bool = True


class ForecastResponseParser(ResponseParserProtocol):
    """Parses LLM response into ForecastWindow.
    
    Single Responsibility: Only parses responses, doesn't generate them.
    
    Robust parsing handles various LLM output formats:
    1. Direct JSON
    2. JSON in ```json code blocks
    3. JSON with surrounding text
    4. DeepSeek thinking blocks
    5. Partial or malformed JSON (best effort)
    
    Includes guardrails for:
    - Load value bounds checking
    - Confidence validation
    - Fallback to lenient parsing
    """
    
    def __init__(self, guardrails: ParserGuardrails | None = None):
        """Initialize parser with guardrails.
        
        Args:
            guardrails: Parsing validation guardrails
        """
        self._guardrails = guardrails or ParserGuardrails()
    
    def parse(self, response: str, start_timestamp: datetime) -> ForecastWindow:
        """Parse LLM response into ForecastWindow.
        
        Args:
            response: Raw response text from LLM
            start_timestamp: Expected start time for forecasts
            
        Returns:
            Validated ForecastWindow with 24 hourly forecasts
            
        Raises:
            ParseError: If response cannot be parsed or validated
        """
        # Log first part of response for debugging
        if response:
            preview = response[:500].replace('\n', ' ')
            logger.debug(f"Parsing response (first 500 chars): {preview}")
        
        # Pre-process response (remove thinking blocks, etc.)
        cleaned_response = self._preprocess_response(response)
        
        try:
            # Extract JSON from response
            json_data = self._extract_json(cleaned_response)
            
            # Validate structure
            self._validate_structure(json_data)
            
            # Parse forecasts
            forecasts = self._parse_forecasts(json_data, start_timestamp)
            
            # Extract reasoning
            reasoning = json_data.get("reasoning", {})
            
            return ForecastWindow(
                forecasts=forecasts,
                reasoning=reasoning,
            )
            
        except ParseError as e:
            # Try lenient parsing as fallback
            if self._guardrails.enable_lenient_fallback:
                # Only log once, not repeatedly
                logger.warning(f"Primary parsing failed, trying lenient parser: {e}")
                logger.debug(f"Response that failed parsing (first 1000 chars): {cleaned_response[:1000]}")
                return self._lenient_parse(cleaned_response, start_timestamp)
            raise
    
    def _preprocess_response(self, response: str) -> str:
        """Pre-process response to remove non-JSON content.
        
        Args:
            response: Raw response text
            
        Returns:
            Cleaned response text
        """
        if not response:
            return ""
        
        # Remove DeepSeek thinking blocks
        cleaned = re.sub(r'<think>.*?</think>', '', response, flags=re.DOTALL)
        
        # Remove other common non-JSON prefixes
        prefixes_to_remove = [
            r'^.*?(?=\{)',  # Everything before first {
            r'^.*?```json',  # Everything before ```json
        ]
        
        # Just return cleaned response, let extract_json handle the rest
        return cleaned.strip()
    
    def _extract_json(self, response: str) -> dict[str, Any]:
        """Extract JSON from LLM response.
        
        Tries multiple strategies in order:
        1. Direct parse (response is pure JSON)
        2. Extract from markdown code block
        3. Find JSON object in text
        4. Construct from patterns
        5. Extract from markdown tables (Gemini format)
        6. Extract numbers from structured text
        """
        if not response:
            raise ParseError("Empty response", raw_response="")
        
        # Strategy 1: Direct parse
        try:
            return json.loads(response.strip())
        except json.JSONDecodeError:
            pass
        
        # Strategy 2: Extract from markdown code block (handle various formats)
        code_block_patterns = [
            r'```json\s*\n?(.*?)\n?```',
            r'```\s*\n?(.*?)\n?```',
            r'`{1,3}(.*?)`{1,3}',
        ]
        for pattern in code_block_patterns:
            json_match = re.search(pattern, response, re.DOTALL | re.IGNORECASE)
            if json_match:
                try:
                    content = json_match.group(1).strip()
                    if content.startswith('{') or content.startswith('['):
                        return json.loads(content)
                except json.JSONDecodeError:
                    pass
        
        # Strategy 3: Find JSON object containing 'forecasts'
        json_match = re.search(
            r'\{[^{}]*"forecasts"\s*:\s*\[.*?\]\s*[^{}]*\}',
            response,
            re.DOTALL,
        )
        if json_match:
            try:
                return json.loads(json_match.group(0))
            except json.JSONDecodeError:
                pass
        
        # Strategy 4: Find any JSON object and try to extract forecasts
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            try:
                data = json.loads(json_match.group(0))
                if "forecasts" in data:
                    return data
            except json.JSONDecodeError:
                pass
        
        # Strategy 5: Try to find array of forecasts directly
        array_match = re.search(r'\[\s*\{.*?\}\s*\]', response, re.DOTALL)
        if array_match:
            try:
                forecasts_array = json.loads(array_match.group(0))
                if isinstance(forecasts_array, list) and len(forecasts_array) >= self._guardrails.min_valid_forecasts:
                    return {"forecasts": forecasts_array}
            except json.JSONDecodeError:
                pass
        
        # Strategy 6: Extract individual forecast objects
        forecast_objects = re.findall(
            r'\{[^{}]*"(?:load_mw|load|forecast)"[^{}]*\}',
            response
        )
        if len(forecast_objects) >= self._guardrails.min_valid_forecasts:
            try:
                forecasts = [json.loads(obj) for obj in forecast_objects[:24]]
                return {"forecasts": forecasts}
            except json.JSONDecodeError:
                pass
        
        # Strategy 7: Parse Gemini markdown table format
        # Gemini often returns tables like: | Hour | Load (MW) | Confidence |
        table_forecasts = self._parse_markdown_table(response)
        if len(table_forecasts) >= self._guardrails.min_valid_forecasts:
            return {"forecasts": table_forecasts}
        
        # Strategy 8: Extract numeric values from structured text
        # Handle formats like "Hour 1: 10500 MW" or "01:00 - 10500"
        text_forecasts = self._parse_text_forecasts(response)
        if len(text_forecasts) >= self._guardrails.min_valid_forecasts:
            return {"forecasts": text_forecasts}
        
        raise ParseError(
            "Could not extract valid JSON from response",
            raw_response=response[:1000],
        )
    
    def _parse_markdown_table(self, response: str) -> list[dict[str, Any]]:
        """Parse markdown table format commonly used by Gemini.
        
        Handles tables like:
        | Hour | Load (MW) | Confidence |
        |------|-----------|------------|
        | 1    | 10500     | 80         |
        """
        forecasts = []
        
        # Find table rows (skip header and separator)
        table_pattern = r'\|[^|]+\|[^|]+\|[^|\n]*\|'
        rows = re.findall(table_pattern, response)
        
        # Skip header rows (those containing 'Hour', 'Load', '---', etc.)
        data_rows = []
        for row in rows:
            row_lower = row.lower()
            if 'hour' in row_lower or 'load' in row_lower or '---' in row or '===' in row:
                continue
            data_rows.append(row)
        
        for i, row in enumerate(data_rows[:24]):
            cells = [c.strip() for c in row.split('|') if c.strip()]
            if len(cells) >= 2:
                try:
                    # Try to extract load value from cells
                    load_val = None
                    confidence = self._guardrails.default_confidence
                    
                    for cell in cells:
                        # Extract numeric values
                        numbers = re.findall(r'[\d,]+\.?\d*', cell.replace(',', ''))
                        for num_str in numbers:
                            try:
                                num = float(num_str)
                                if 1000 <= num <= 200000:  # Likely a load value
                                    load_val = num
                                elif 0 <= num <= 100:  # Likely confidence
                                    confidence = int(num)
                            except ValueError:
                                continue
                    
                    if load_val is not None:
                        forecasts.append({
                            "load_mw": load_val,
                            "confidence": confidence,
                        })
                except (ValueError, IndexError):
                    continue
        
        return forecasts
    
    def _parse_text_forecasts(self, response: str) -> list[dict[str, Any]]:
        """Parse forecasts from structured text formats.
        
        Handles formats like:
        - "Hour 1: 10500 MW"
        - "01:00 - 10500"  
        - "1. 10500 MW (confidence: 80%)"
        """
        forecasts = []
        
        # Pattern for "Hour X: VALUE MW" or similar
        patterns = [
            r'(?:hour|hr|h)?\s*(\d+)[:\s]+(\d[\d,]*\.?\d*)\s*(?:MW)?',
            r'(\d{1,2}):?00\s*[-:]\s*(\d[\d,]*\.?\d*)',
            r'(\d+)\.\s*(\d[\d,]*\.?\d*)\s*(?:MW)?',
            r'(?:load|forecast)[:\s]+(\d[\d,]*\.?\d*)',
        ]
        
        seen_values = set()
        for pattern in patterns:
            matches = re.findall(pattern, response, re.IGNORECASE)
            for match in matches:
                try:
                    if isinstance(match, tuple) and len(match) >= 2:
                        load_str = match[1] if len(match) > 1 else match[0]
                    else:
                        load_str = match
                    
                    load_val = float(str(load_str).replace(',', ''))
                    
                    # Validate it looks like a load value
                    if 1000 <= load_val <= 200000 and load_val not in seen_values:
                        seen_values.add(load_val)
                        forecasts.append({
                            "load_mw": load_val,
                            "confidence": self._guardrails.default_confidence,
                        })
                        
                        if len(forecasts) >= 24:
                            break
                except (ValueError, IndexError):
                    continue
            
            if len(forecasts) >= 24:
                break
        
        return forecasts[:24]
    
    def _lenient_parse(self, response: str, start_timestamp: datetime) -> ForecastWindow:
        """Lenient parsing as fallback.
        
        Args:
            response: Cleaned response text
            start_timestamp: Start timestamp
            
        Returns:
            ForecastWindow with possibly interpolated values
        """
        lenient = LenientParser(self._guardrails)
        return lenient.parse(response, start_timestamp)
    
    def _validate_structure(self, data: dict[str, Any]) -> None:
        """Validate the JSON structure has required fields."""
        if "forecasts" not in data:
            raise ParseError(
                "Missing 'forecasts' key in response",
                raw_response=str(data)[:500],
            )
        
        forecasts = data["forecasts"]
        
        if not isinstance(forecasts, list):
            raise ParseError(
                f"'forecasts' must be a list, got {type(forecasts).__name__}",
                raw_response=str(data)[:500],
            )
        
        if len(forecasts) < self._guardrails.min_valid_forecasts:
            raise ParseError(
                f"Need at least {self._guardrails.min_valid_forecasts} forecasts, got {len(forecasts)}",
                raw_response=str(data)[:500],
            )
        
        # Warn if not exactly 24 but continue
        if len(forecasts) != 24:
            logger.warning(f"Expected 24 forecasts, got {len(forecasts)} - will pad/truncate")
    
    def _parse_forecasts(
        self,
        data: dict[str, Any],
        start_timestamp: datetime,
    ) -> tuple[HourlyForecast, ...]:
        """Parse the forecasts array into HourlyForecast objects."""
        forecasts = []
        raw_forecasts = data["forecasts"]
        
        # Parse available forecasts (up to 24)
        for i, fc in enumerate(raw_forecasts[:24]):
            try:
                forecast = self._parse_single_forecast(fc, start_timestamp, i)
                forecasts.append(forecast)
            except Exception as e:
                logger.warning(f"Failed to parse forecast {i + 1}: {e}")
                # Try to create a placeholder
                if forecasts:
                    # Use average of parsed forecasts so far
                    avg_load = sum(float(f.load) for f in forecasts) / len(forecasts)
                else:
                    avg_load = 10000.0  # Fallback default
                
                forecasts.append(HourlyForecast(
                    hour=i + 1,
                    timestamp=start_timestamp + timedelta(hours=i),
                    load=LoadMW(avg_load),
                    confidence=Confidence(50),
                    rationale="Fallback value due to parse error",
                ))
        
        # Pad to 24 if needed
        while len(forecasts) < 24:
            i = len(forecasts)
            if forecasts:
                # Use average of parsed forecasts
                avg_load = sum(float(f.load) for f in forecasts) / len(forecasts)
            else:
                avg_load = 10000.0
            
            forecasts.append(HourlyForecast(
                hour=i + 1,
                timestamp=start_timestamp + timedelta(hours=i),
                load=LoadMW(avg_load),
                confidence=Confidence(50),
                rationale="Padded value - original response incomplete",
            ))
        
        return tuple(forecasts)
    
    def _parse_single_forecast(
        self,
        fc: dict[str, Any],
        start_timestamp: datetime,
        index: int,
    ) -> HourlyForecast:
        """Parse a single forecast entry."""
        # Extract load value
        load_mw = self._extract_load(fc)
        
        # Extract confidence
        confidence = self._extract_confidence(fc)
        
        # Calculate timestamp
        timestamp = start_timestamp + timedelta(hours=index)
        
        # Extract rationale
        rationale = fc.get("rationale", fc.get("explanation", ""))
        
        return HourlyForecast(
            hour=index + 1,
            timestamp=timestamp,
            load=LoadMW(load_mw),
            confidence=Confidence(confidence),
            rationale=str(rationale),
        )
    
    def _extract_load(self, fc: dict[str, Any]) -> float:
        """Extract load value from forecast entry with guardrails."""
        # Try common key names
        for key in ("load_mw", "load", "value", "forecast", "prediction", "mw"):
            if key in fc:
                value = fc[key]
                if isinstance(value, (int, float)):
                    extracted = float(value)
                else:
                    # Try to parse string
                    try:
                        extracted = float(str(value).replace(",", "").strip())
                    except ValueError:
                        continue
                
                # Apply guardrails - clip to valid range
                if extracted < self._guardrails.min_load_mw:
                    logger.warning(f"Load {extracted} below minimum, clipping to {self._guardrails.min_load_mw}")
                    extracted = self._guardrails.min_load_mw
                elif extracted > self._guardrails.max_load_mw:
                    logger.warning(f"Load {extracted} above maximum, clipping to {self._guardrails.max_load_mw}")
                    extracted = self._guardrails.max_load_mw
                
                return extracted
        
        raise ValueError(f"No valid load value found in: {fc}")
    
    def _extract_confidence(self, fc: dict[str, Any]) -> int:
        """Extract confidence value from forecast entry."""
        for key in ("confidence", "conf", "certainty"):
            if key in fc:
                value = fc[key]
                if isinstance(value, (int, float)):
                    return max(0, min(100, int(value)))
        
        # Default confidence if not provided
        return 75


class LenientParser(ForecastResponseParser):
    """More lenient parser that fills in missing data.
    
    Use when the primary parser fails and we need to salvage partial data.
    Does NOT call lenient fallback again to prevent infinite recursion.
    """
    
    def __init__(self, guardrails: ParserGuardrails | None = None):
        """Initialize lenient parser with guardrails.
        
        Args:
            guardrails: Parsing validation guardrails
        """
        # Create guardrails with lenient fallback DISABLED to prevent recursion
        if guardrails:
            # Create a new guardrails object with enable_lenient_fallback=False
            safe_guardrails = ParserGuardrails(
                min_load_mw=guardrails.min_load_mw,
                max_load_mw=guardrails.max_load_mw,
                default_confidence=guardrails.default_confidence,
                min_valid_forecasts=guardrails.min_valid_forecasts,
                enable_lenient_fallback=False,  # Prevent recursion
            )
        else:
            safe_guardrails = ParserGuardrails(enable_lenient_fallback=False)
        super().__init__(safe_guardrails)
    
    def _validate_structure(self, data: dict[str, Any]) -> None:
        """Lenient validation - only requires some forecasts."""
        if "forecasts" not in data:
            raise ParseError(
                "Missing 'forecasts' key in response",
                raw_response=str(data)[:500],
            )
        
        forecasts = data["forecasts"]
        min_required = max(1, self._guardrails.min_valid_forecasts // 2)  # Even more lenient
        
        if not isinstance(forecasts, list) or len(forecasts) < min_required:
            raise ParseError(
                f"Need at least {min_required} forecasts, got {len(forecasts) if isinstance(forecasts, list) else 0}",
                raw_response=str(data)[:500],
            )
    
    def _parse_forecasts(
        self,
        data: dict[str, Any],
        start_timestamp: datetime,
    ) -> tuple[HourlyForecast, ...]:
        """Parse forecasts with interpolation for missing hours."""
        raw_forecasts = data["forecasts"]
        
        # Parse what we can
        parsed = {}
        for i, fc in enumerate(raw_forecasts[:24]):
            try:
                forecast = self._parse_single_forecast(fc, start_timestamp, i)
                parsed[i] = forecast
            except Exception as e:
                logger.warning(f"Lenient parser: Failed to parse forecast {i}: {e}")
        
        if not parsed:
            raise ParseError(
                "Could not parse any valid forecasts",
                raw_response=str(raw_forecasts)[:500],
            )
        
        # Fill in missing hours with interpolation
        forecasts = []
        for i in range(24):
            if i in parsed:
                forecasts.append(parsed[i])
            else:
                # Interpolate from neighbors
                load = self._interpolate_load(parsed, i)
                timestamp = start_timestamp + timedelta(hours=i)
                forecasts.append(HourlyForecast(
                    hour=i + 1,
                    timestamp=timestamp,
                    load=LoadMW(load),
                    confidence=Confidence(40),  # Lower confidence for interpolated
                    rationale="Interpolated from neighboring forecasts",
                ))
        
        logger.info(f"Lenient parser: Recovered {len(parsed)}/24 forecasts, interpolated {24 - len(parsed)}")
        return tuple(forecasts)
    
    def _interpolate_load(self, parsed: dict[int, HourlyForecast], index: int) -> float:
        """Interpolate load for missing hour."""
        # Find nearest parsed values
        before = None
        after = None
        
        for i in range(index - 1, -1, -1):
            if i in parsed:
                before = (i, float(parsed[i].load))
                break
        
        for i in range(index + 1, 24):
            if i in parsed:
                after = (i, float(parsed[i].load))
                break
        
        if before and after:
            # Linear interpolation
            ratio = (index - before[0]) / (after[0] - before[0])
            return before[1] + ratio * (after[1] - before[1])
        elif before:
            return before[1]
        elif after:
            return after[1]
        else:
            # Use average of all parsed
            return sum(float(f.load) for f in parsed.values()) / len(parsed)


# Export all classes
__all__ = [
    "ForecastResponseParser",
    "LenientParser",
    "ParserGuardrails",
]
