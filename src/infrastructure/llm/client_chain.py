"""
LLM Client Chain - Fallback chain with automatic retries.

Implements Chain of Responsibility pattern for LLM clients.
Tries each client in order until one succeeds.
"""

from __future__ import annotations

import logging
import time
from typing import Sequence

from src.application.protocols import LLMClientProtocol, LLMError

logger = logging.getLogger(__name__)


class LLMClientChain(LLMClientProtocol):
    """Chain of LLM clients with automatic fallback.
    
    Tries each client in order, with exponential backoff retries.
    If all clients fail, raises LLMError with the last error.
    
    Example:
        chain = LLMClientChain([
            DeepSeekR1Client(),
            DeepSeekR1Client14B(),
            GeminiClient(),
        ])
        response = chain.generate(prompt)
    """
    
    def __init__(
        self,
        clients: Sequence[LLMClientProtocol],
        max_retries_per_client: int = 2,
        initial_backoff: float = 1.0,
    ):
        """Initialize the client chain.
        
        Args:
            clients: Sequence of LLM clients in priority order
            max_retries_per_client: Max retries per client before moving to next
            initial_backoff: Initial backoff time in seconds
        """
        if not clients:
            raise ValueError("Must provide at least one client")
        
        self._clients = list(clients)
        self._max_retries = max_retries_per_client
        self._initial_backoff = initial_backoff
        self._last_successful_client: LLMClientProtocol | None = None
    
    @property
    def model_name(self) -> str:
        """Return the name of the primary (first) model."""
        if self._last_successful_client:
            return self._last_successful_client.model_name
        return self._clients[0].model_name
    
    def generate(self, prompt: str) -> str:
        """Generate response with automatic fallback.
        
        Tries each client in order, with retries and backoff.
        
        Args:
            prompt: The prompt to send
            
        Returns:
            Response from the first successful client
            
        Raises:
            LLMError: If all clients fail
        """
        errors: list[tuple[str, Exception]] = []
        
        for client in self._clients:
            for attempt in range(self._max_retries):
                try:
                    logger.info(
                        f"Trying {client.model_name} (attempt {attempt + 1}/{self._max_retries})"
                    )
                    
                    response = client.generate(prompt)
                    
                    # Success! Remember this client
                    self._last_successful_client = client
                    logger.info(f"Success with {client.model_name}")
                    
                    return response
                    
                except Exception as e:
                    errors.append((client.model_name, e))
                    
                    # Log the error
                    logger.warning(
                        f"{client.model_name} attempt {attempt + 1} failed: "
                        f"{str(e)[:100]}"
                    )
                    
                    # Backoff before retry (except on last attempt of last client)
                    is_last_attempt = (
                        client is self._clients[-1] and 
                        attempt == self._max_retries - 1
                    )
                    
                    if not is_last_attempt:
                        backoff = self._initial_backoff * (2 ** attempt)
                        logger.debug(f"Backing off for {backoff:.1f}s")
                        time.sleep(backoff)
        
        # All clients failed
        error_summary = "; ".join(
            f"{model}: {str(err)[:50]}" for model, err in errors[-3:]
        )
        
        raise LLMError(
            f"All LLM clients failed. Last errors: {error_summary}",
            model_name="chain",
            cause=errors[-1][1] if errors else None,
        )


def create_default_chain() -> LLMClientChain:
    """Create the default LLM client chain.
    
    Priority order:
    1. DeepSeek R1 32B (primary)
    2. DeepSeek R1 14B (faster alternative)
    3. Gemini 2.5 Flash (fallback)
    
    Returns:
        Configured LLMClientChain
    """
    from src.infrastructure.llm.deepseek_client import (
        DeepSeekR1Client,
        DeepSeekR1Client14B,
    )
    from src.infrastructure.llm.gemini_client import GeminiClient
    
    clients: list[LLMClientProtocol] = []
    
    # Try to add DeepSeek clients
    try:
        clients.append(DeepSeekR1Client())
    except LLMError as e:
        logger.warning(f"Could not initialize DeepSeek 32B: {e}")
    
    try:
        clients.append(DeepSeekR1Client14B())
    except LLMError as e:
        logger.warning(f"Could not initialize DeepSeek 14B: {e}")
    
    # Try to add Gemini client
    try:
        clients.append(GeminiClient())
    except LLMError as e:
        logger.warning(f"Could not initialize Gemini: {e}")
    
    if not clients:
        raise LLMError(
            "No LLM clients could be initialized. "
            "Set OPENROUTER_API_KEY or GEMINI_API_KEY environment variables.",
            model_name="none",
        )
    
    logger.info(f"Created LLM chain with {len(clients)} clients")
    return LLMClientChain(clients)
