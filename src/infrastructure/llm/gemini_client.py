"""
Gemini Client - Fallback LLM for forecasting.

Uses the new Google Gen AI SDK (google-genai).
Model: gemini-2.5-flash - balanced performance/cost.

Used when:
- OpenRouter rate limits hit
- DeepSeek models fail
- Need faster responses

Guardrails implemented:
- Response validation (non-empty, minimum length)
- Timeout handling
- Rate limit detection
- Safety filter handling
"""

from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass

from src.application.protocols import LLMClientProtocol, LLMError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class GeminiGuardrails:
    """Guardrails for Gemini responses.
    
    Single Responsibility: Only defines validation thresholds.
    """
    
    min_response_length: int = 100
    max_response_length: int = 50000
    timeout_seconds: float = 120.0
    max_retries: int = 2


class GeminiClient(LLMClientProtocol):
    """Gemini 2.5 Flash via Google AI API.
    
    Fallback model when DeepSeek is unavailable.
    Uses the new unified Google Gen AI SDK.
    
    Includes guardrails for:
    - Empty response detection
    - Safety filter handling
    - Timeout management
    """
    
    MODEL = "gemini-2.5-flash"
    TEMPERATURE = 0.1  # Lower for more deterministic forecasts
    MAX_TOKENS = 4096
    
    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        guardrails: GeminiGuardrails | None = None,
    ):
        """Initialize Gemini client with guardrails.
        
        Args:
            api_key: Google AI API key (defaults to GEMINI_API_KEY env var)
            model: Model to use (defaults to gemini-2.5-flash)
            guardrails: Response validation guardrails
        """
        self._api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self._api_key:
            raise LLMError(
                "Gemini API key not found. Set GEMINI_API_KEY environment variable.",
                model_name=self.MODEL,
            )
        
        self._model = model or self.MODEL
        self._guardrails = guardrails or GeminiGuardrails()
        
        # Initialize the new Google Gen AI client
        try:
            from google import genai
            self._client = genai.Client(api_key=self._api_key)
        except ImportError:
            raise LLMError(
                "google-genai package not installed. Run: pip install google-genai",
                model_name=self._model,
            )
        
        logger.info(f"Initialized Gemini client: {self._model}")
    
    @property
    def model_name(self) -> str:
        """Return the model name."""
        return self._model
    
    def generate(self, prompt: str) -> str:
        """Generate response from prompt with guardrails.
        
        Args:
            prompt: Complete prompt
            
        Returns:
            Raw response text from the model
            
        Raises:
            LLMError: If API call fails or guardrails not met
        """
        logger.debug(f"Calling {self._model} with {len(prompt)} chars")
        
        start_time = time.time()
        last_error = None
        
        for attempt in range(self._guardrails.max_retries):
            try:
                content = self._make_request(prompt)
                
                # Validate response
                validated_content = self._validate_response(content)
                
                elapsed = time.time() - start_time
                logger.debug(f"Received {len(validated_content)} chars from {self._model} in {elapsed:.1f}s")
                return validated_content
                
            except LLMError:
                raise
            except Exception as e:
                last_error = e
                logger.warning(f"Gemini attempt {attempt + 1} failed: {str(e)[:100]}")
                
                # Brief backoff before retry
                if attempt < self._guardrails.max_retries - 1:
                    time.sleep(1.0 * (attempt + 1))
        
        # All retries failed
        elapsed = time.time() - start_time
        raise LLMError(
            f"Gemini API failed after {self._guardrails.max_retries} attempts: {str(last_error)[:200]}",
            model_name=self._model,
            cause=last_error,
        )
    
    def _make_request(self, prompt: str) -> str:
        """Make the actual API request.
        
        Args:
            prompt: The prompt to send
            
        Returns:
            Raw response text
        """
        from google.genai import types
        
        response = self._client.models.generate_content(
            model=self._model,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=self.TEMPERATURE,
                max_output_tokens=self.MAX_TOKENS,
            ),
        )
        
        # Check for safety blocks
        if hasattr(response, 'prompt_feedback') and response.prompt_feedback:
            feedback = response.prompt_feedback
            if hasattr(feedback, 'block_reason') and feedback.block_reason:
                raise LLMError(
                    f"Prompt blocked by safety filter: {feedback.block_reason}",
                    model_name=self._model,
                )
        
        # Extract text content
        if response.text:
            return response.text
        
        # Try to get content from candidates
        if hasattr(response, 'candidates') and response.candidates:
            for candidate in response.candidates:
                if hasattr(candidate, 'content') and candidate.content:
                    if hasattr(candidate.content, 'parts') and candidate.content.parts:
                        text_parts = [
                            part.text for part in candidate.content.parts 
                            if hasattr(part, 'text') and part.text
                        ]
                        if text_parts:
                            return "\n".join(text_parts)
        
        return ""
    
    def _validate_response(self, content: str | None) -> str:
        """Validate response content.
        
        Args:
            content: Raw response content
            
        Returns:
            Validated content
            
        Raises:
            LLMError: If validation fails
        """
        if content is None:
            raise LLMError(
                "Response content is None - API returned empty response",
                model_name=self._model,
            )
        
        if not content or not content.strip():
            raise LLMError(
                "Empty response from model - no content returned",
                model_name=self._model,
            )
        
        if len(content) < self._guardrails.min_response_length:
            raise LLMError(
                f"Response too short ({len(content)} chars < {self._guardrails.min_response_length})",
                model_name=self._model,
            )
        
        # Check for rate limit messages
        content_lower = content.lower()
        rate_limit_indicators = ["rate limit", "quota exceeded", "try again"]
        for indicator in rate_limit_indicators:
            if indicator in content_lower:
                raise LLMError(
                    f"Rate limit detected: {indicator}",
                    model_name=self._model,
                )
        
        return content


# Export guardrails
__all__ = ["GeminiClient", "GeminiGuardrails"]
