# LLM & Prompt Engineering — Reference

Use when implementing API clients, prompt templates, or response validation. See [SKILL.md](SKILL.md) for when to apply this skill.

## Full Prompt Template Example

```python
FORECAST_PROMPT_TEMPLATE = """You are an expert utility load forecaster.

TASK: Forecast hourly electricity load for the next {forecast_horizon} hours.

HISTORICAL CONTEXT (Last {context_days} days):
{historical_data}

STATISTICAL SUMMARY:
{statistics}

TEMPORAL CONTEXT:
- Current timestamp: {current_timestamp}
- Day of week: {day_of_week}
- Forecast period: {forecast_start} to {forecast_end}

PATTERN OBSERVATIONS:
{pattern_insights}

FEW-SHOT EXAMPLES:
{few_shot_examples}

OUTPUT FORMAT:
Return a JSON object with this exact structure:
{{
  "forecasts": [
    {{ "hour": 1, "timestamp": "YYYY-MM-DD HH:00:00", "load_mw": <float>, "confidence": <0-100>, "reasoning": "<brief>" }},
    ...
  ],
  "methodology": "<overall approach>",
  "uncertainty_factors": ["<factor1>", "<factor2>"]
}}

CONSTRAINTS:
- Generate exactly {forecast_horizon} forecasts
- Each forecast must include all fields
- load_mw must be positive, confidence 0-100
"""
```

## Gemini Client (Retry + JSON Parse)

```python
def generate(self, prompt: str, temperature: float = 0.0, max_tokens: int = 2048, **kwargs) -> LLMResponse:
    max_retries, retry_delay = 3, 2.0
    for attempt in range(max_retries):
        try:
            start = time.time()
            response = self.client.generate_content(prompt, generation_config={...})
            return LLMResponse(
                content=response.text,
                model=self.model,
                tokens_used=response.usage_metadata.total_token_count,
                latency_ms=(time.time() - start) * 1000,
                metadata={...}
            )
        except Exception as e:
            logger.warning(f"Attempt {attempt+1}/{max_retries} failed: {e}")
            if attempt < max_retries - 1:
                time.sleep(retry_delay * (attempt + 1))
            else:
                raise

def parse_json_response(self, response: LLMResponse) -> Dict[str, Any]:
    text = response.content.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    for pattern in [r'```json\s*(.*?)\s*```', r'\{.*\}', r'\[.*\]']:
        m = re.search(pattern, text, re.DOTALL)
        if m:
            try:
                return json.loads(m.group(1) if '```' in pattern else m.group(0))
            except json.JSONDecodeError:
                pass
    raise ValueError("Invalid JSON in LLM response")
```

## Pydantic Validation

```python
from pydantic import BaseModel, Field, validator

class ForecastPoint(BaseModel):
    hour: int = Field(..., ge=1, le=24)
    timestamp: str
    load_mw: float = Field(..., gt=0)
    confidence: float = Field(..., ge=0, le=100)
    reasoning: str = Field(..., min_length=10, max_length=200)

class ForecastResponse(BaseModel):
    forecasts: List[ForecastPoint]
    methodology: str
    uncertainty_factors: List[str]
```

## Formatting Data for LLMs

- Tabular: `f"{row['timestamp']:%Y-%m-%d %H:%M} | Load: {row['load']:>8.2f} MW | DoW: {row['timestamp']:%a} | Hour: {row['timestamp']:%H}"`
- Condensed: hourly averages by hour, then "Last 24 hours detail" with timestamp and load per row.
