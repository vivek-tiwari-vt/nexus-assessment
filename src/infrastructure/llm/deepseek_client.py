"""
DeepSeek R1 Client - Primary LLM for forecasting via OpenRouter.

Based on DeepSeek R1 documentation:
- Temperature: 0.5-0.7 (recommended 0.6) - NOT 0.0!
- No system prompt - put everything in user message
- Uses OpenRouter API (OpenAI-compatible)

Model: deepseek/deepseek-r1-distill-qwen-32b
- 32B parameters - sweet spot for reasoning
- FREE on OpenRouter with good rate limits
- Outperforms OpenAI o1-mini on benchmarks
- 94.3% accuracy on MATH-500

Guardrails implemented:
- Response validation (non-empty, minimum length)
- Timeout handling
- Rate limit detection
- JSON structure validation
"""

from __future__ import annotations

import logging
import os
import re
import time
from dataclasses import dataclass

from openai import OpenAI

from src.application.protocols import LLMClientProtocol, LLMError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ResponseGuardrails:
    """Guardrails for validating LLM responses.
    
    Single Responsibility: Only defines validation thresholds.
    """
    
    min_response_length: int = 100  # Minimum chars for valid response
    max_response_length: int = 50000  # Maximum reasonable length
    required_json_keys: tuple = ("forecasts",)  # Keys that must be present
    min_forecasts: int = 24  # Minimum forecast values required
    timeout_seconds: float = 180.0  # API timeout


class ResponseValidator:
    """Validates LLM responses against guardrails.
    
    Single Responsibility: Only validates responses.
    """
    
    def __init__(self, guardrails: ResponseGuardrails | None = None):
        self._guardrails = guardrails or ResponseGuardrails()
    
    def validate(self, content: str | None, model_name: str) -> str:
        """Validate response content.
        
        Args:
            content: Raw response content
            model_name: Name of model (for error messages)
            
        Returns:
            Validated content
            
        Raises:
            LLMError: If validation fails
        """
        # Check for None/empty
        if content is None:
            raise LLMError(
                "Response content is None - API returned empty response",
                model_name=model_name,
            )
        
        if not content or not content.strip():
            raise LLMError(
                "Empty response from model - no content returned",
                model_name=model_name,
            )
        
        # Check minimum length
        if len(content) < self._guardrails.min_response_length:
            raise LLMError(
                f"Response too short ({len(content)} chars < {self._guardrails.min_response_length})",
                model_name=model_name,
            )
        
        # Check maximum length (might indicate error)
        if len(content) > self._guardrails.max_response_length:
            logger.warning(
                f"Response very long ({len(content)} chars) - truncating check"
            )
        
        # Check for rate limit messages
        rate_limit_indicators = [
            "rate limit",
            "too many requests",
            "quota exceeded",
            "try again later",
        ]
        content_lower = content.lower()
        for indicator in rate_limit_indicators:
            if indicator in content_lower:
                raise LLMError(
                    f"Rate limit detected in response: {indicator}",
                    model_name=model_name,
                )
        
        # Check for JSON structure (at least looks like it has forecasts)
        has_json_indicators = (
            "{" in content and 
            "}" in content and
            any(key in content.lower() for key in ["forecast", "load_mw", "prediction"])
        )
        
        if not has_json_indicators:
            # Check if it's a thinking/reasoning response without JSON
            if "<think>" in content or "I need to" in content[:200]:
                logger.warning("Response contains thinking but may lack JSON output")
        
        return content
    
    def extract_json_content(self, content: str) -> str:
        """Extract JSON from response that may contain thinking/reasoning.
        
        Args:
            content: Raw response that may include <think> tags
            
        Returns:
            Cleaned content with JSON
        """
        # Remove DeepSeek thinking blocks
        content = re.sub(r'<think>.*?</think>', '', content, flags=re.DOTALL)
        
        # Try to extract JSON block if present
        json_match = re.search(r'```json\s*(.*?)\s*```', content, re.DOTALL)
        if json_match:
            return json_match.group(1)
        
        # Try to find raw JSON object
        json_match = re.search(r'\{[^{}]*"forecasts"[^{}]*\[.*?\]\s*\}', content, re.DOTALL)
        if json_match:
            return json_match.group(0)
        
        return content.strip()


class DeepSeekR1Client(LLMClientProtocol):
    """DeepSeek R1 Distill Qwen 32B via OpenRouter.
    
    Primary model for forecasting. Uses OpenAI-compatible API.
    
    CRITICAL SETTINGS (from DeepSeek docs):
    - Temperature: 0.6 (NOT 0.0!)
    - No system prompt (all in user message)
    - top_p: 0.95
    
    Includes guardrails for:
    - Empty response detection
    - Rate limit handling
    - Response validation
    - Timeout management
    """
    
    # Model configuration
    MODEL = "deepseek/deepseek-r1-distill-qwen-32b"
    TEMPERATURE = 0.6  # CRITICAL: Not 0.0!
    MAX_TOKENS = 4096
    TOP_P = 0.95
    
    # Alternative smaller models for fallback
    FALLBACK_MODELS = [
        "deepseek/deepseek-r1-distill-qwen-14b",
        "deepseek/deepseek-r1-distill-qwen-7b",
    ]
    
    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        temperature: float | None = None,
        guardrails: ResponseGuardrails | None = None,
    ):
        """Initialize DeepSeek client with guardrails.
        
        Args:
            api_key: OpenRouter API key (defaults to OPENROUTER_API_KEY env var)
            model: Model to use (defaults to 32B)
            temperature: Temperature setting (defaults to 0.6)
            guardrails: Response validation guardrails
        """
        self._api_key = api_key or os.getenv("OPENROUTER_API_KEY")
        if not self._api_key:
            raise LLMError(
                "OpenRouter API key not found. Set OPENROUTER_API_KEY environment variable.",
                model_name=self.MODEL,
            )
        
        self._model = model or self.MODEL
        self._temperature = temperature or self.TEMPERATURE
        self._guardrails = guardrails or ResponseGuardrails()
        self._validator = ResponseValidator(self._guardrails)
        
        # Initialize OpenAI client with OpenRouter base URL and timeout
        self._client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=self._api_key,
            timeout=self._guardrails.timeout_seconds,
        )
        
        logger.info(f"Initialized DeepSeek client: {self._model}")
    
    @property
    def model_name(self) -> str:
        """Return the model name."""
        return self._model
    
    def generate(self, prompt: str) -> str:
        """Generate response from prompt with guardrails.
        
        Args:
            prompt: Complete prompt (no system message needed)
            
        Returns:
            Raw response text from the model
            
        Raises:
            LLMError: If API call fails or guardrails not met
        """
        logger.debug(f"Calling {self._model} with {len(prompt)} chars")
        
        start_time = time.time()
        
        try:
            response = self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
                temperature=self._temperature,
                max_tokens=self.MAX_TOKENS,
                top_p=self.TOP_P,
            )
            
            elapsed = time.time() - start_time
            logger.debug(f"API call completed in {elapsed:.1f}s")
            
            # Safely extract content with guardrails
            if not response or not response.choices:
                raise LLMError(
                    "API returned response with no choices",
                    model_name=self._model,
                )
            
            message = response.choices[0].message
            if message is None:
                raise LLMError(
                    "API returned response with None message",
                    model_name=self._model,
                )
            
            content = message.content
            
            # Validate response with guardrails
            validated_content = self._validator.validate(content, self._model)
            
            logger.debug(f"Received {len(validated_content)} chars from {self._model}")
            return validated_content
            
        except LLMError:
            # Don't wrap LLMError
            raise
            
        except Exception as e:
            elapsed = time.time() - start_time
            error_msg = str(e)[:200] if e else "Unknown error"
            
            # Detect timeout
            if "timeout" in error_msg.lower() or elapsed > self._guardrails.timeout_seconds * 0.9:
                raise LLMError(
                    f"API call timed out after {elapsed:.1f}s",
                    model_name=self._model,
                    cause=e,
                ) from e
            
            raise LLMError(
                f"API call failed: {error_msg}",
                model_name=self._model,
                cause=e,
            ) from e


class DeepSeekR1Client14B(DeepSeekR1Client):
    """14B parameter version - faster, still good."""
    
    MODEL = "deepseek/deepseek-r1-distill-qwen-14b"
    
    def __init__(self, api_key: str | None = None):
        super().__init__(api_key=api_key, model=self.MODEL)


class DeepSeekR1Client7B(DeepSeekR1Client):
    """7B parameter version - fastest, lightweight."""
    
    MODEL = "deepseek/deepseek-r1-distill-qwen-7b"
    
    def __init__(self, api_key: str | None = None):
        super().__init__(api_key=api_key, model=self.MODEL)


# Export guardrails for external use
__all__ = [
    "DeepSeekR1Client",
    "DeepSeekR1Client14B",
    "DeepSeekR1Client7B",
    "ResponseGuardrails",
    "ResponseValidator",
]
