# LLM-Based Utility Load Forecasting System

A research-backed implementation of electricity demand forecasting using Large Language Models, specifically designed for the Nexus Assessment challenge.

## Overview

This system uses **DeepSeek R1 Distill Qwen 32B** as the primary forecasting model, with automatic fallback to **Gemini 2.5 Flash**. It implements state-of-the-art prompt engineering techniques based on recent research to achieve accurate 24-hour load forecasts.

### Key Features

- **Research-Backed Methodology**: Based on Time-LLM (ICLR 2024) and 10+ recent papers
- **Optimized Prompt Engineering**: Statistical summaries, chain-of-thought reasoning, few-shot examples
- **Robust Post-Processing**: Bias correction, volatility calibration, transition smoothing
- **Clean Architecture**: SOLID principles, dependency injection, testable code
- **Production Ready**: Docker support, comprehensive logging, error handling

## How It Works

### Pipeline Overview

The forecasting pipeline follows a 5-step process:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          FORECASTING PIPELINE                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│   1. DATA PREPARATION                                                        │
│      └── Load CSV → Extract 168h context → Compute statistical summaries    │
│                                                                              │
│   2. PROMPT BUILDING                                                         │
│      └── Statistical context + patterns → Chain-of-thought prompt           │
│                                                                              │
│   3. LLM INFERENCE                                                           │
│      └── DeepSeek R1 32B → (fallback) 14B → (fallback) Gemini 2.5 Flash    │
│                                                                              │
│   4. RESPONSE PARSING                                                        │
│      └── Extract 24 hourly load values from LLM response                    │
│                                                                              │
│   5. POST-PROCESSING                                                         │
│      └── Bias correction → Volatility calibration → Transition smoothing    │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### LLM Fallback Chain

The system automatically tries multiple models in order:

| Priority | Model | Provider | Notes |
|----------|-------|----------|-------|
| 1 | DeepSeek R1 Distill Qwen 32B | OpenRouter | Best reasoning, FREE |
| 2 | DeepSeek R1 Distill Qwen 14B | OpenRouter | Faster, FREE |
| 3 | Gemini 2.5 Flash | Google | Very fast, FREE tier |

If a model fails, it automatically retries with exponential backoff before falling back to the next model.

### Output

The system produces:

- **24-hour forecasts**: Predicted electricity load (MW) for each hour
- **Validation metrics**: MAE, MAPE, RMSE, R² scores
- **Visualizations**: Timeline plots, error analysis, forecast samples
- **Report**: Markdown summary with all results

## Architecture

```
src/
├── domain/                    # Core business logic (no dependencies)
│   ├── value_objects.py       # LoadMW, Confidence, HourlyForecast, ForecastWindow
│   ├── forecast_context.py    # Statistical summaries and patterns
│   └── metrics.py             # MAE, MAPE, RMSE, R²
├── application/               # Use cases and orchestration
│   ├── protocols.py           # Abstract interfaces (DIP)
│   ├── forecasting_service.py # Main pipeline orchestrator
│   └── validation_service.py  # Rolling window validation
└── infrastructure/            # External dependencies
    ├── llm/                   # LLM clients
    │   ├── deepseek_client.py # DeepSeek R1 via OpenRouter
    │   ├── gemini_client.py   # Gemini 2.5 Flash fallback
    │   └── client_chain.py    # Automatic fallback chain
    ├── data/                  # Data loading and preparation
    ├── prompts/               # Prompt template and builder
    ├── parsing/               # Response parsing
    └── post_processing/       # Bias correction pipeline
```

---

## How to Run

### Prerequisites

- **Docker** (recommended) OR Python 3.11+
- **API Key**: At least one of:
  - OpenRouter API key (recommended, FREE): https://openrouter.ai/keys
  - Gemini API key (fallback, FREE): https://aistudio.google.com/apikey

---

### Option 1: Docker (Recommended)

#### Step 1: Build the Docker Image

```bash
# Navigate to the project directory
cd nexus-assessment

# Build the image (supports ARM64/AMD64)
# CONSTRAINT: Container must build on arm64 (per challenge requirements)
# When building on ARM64 (e.g., Apple Silicon), Docker automatically uses ARM64 images
docker build -t llm-forecaster .
```

Build takes ~2-3 minutes. The image uses a multi-stage build for efficiency (~500MB final size).

**ARM64 Compatibility**: The Dockerfile uses multi-arch base images (`python:3.11-slim`) that natively support ARM64. All Python dependencies (pandas, numpy, etc.) are ARM64-compatible. When building on an ARM64 machine, Docker will automatically build an ARM64 image.

#### Step 2: Run the Container

**Basic run (3 validation windows per utility):**

```bash
docker run -e OPENROUTER_API_KEY=your_api_key_here llm-forecaster
```

**Using Gemini instead:**

```bash
docker run -e GEMINI_API_KEY=your_gemini_key_here llm-forecaster
```

**Using both (with automatic fallback):**

```bash
docker run \
  -e OPENROUTER_API_KEY=your_openrouter_key \
  -e GEMINI_API_KEY=your_gemini_key \
  llm-forecaster
```

#### Step 3: Customize the Run

**Run specific utility:**

```bash
docker run -e OPENROUTER_API_KEY=your_key llm-forecaster --utility 1
```

**Change number of validation windows:**

```bash
docker run -e OPENROUTER_API_KEY=your_key llm-forecaster --windows 5
```

**Skip validation, only generate 24h forecasts (faster):**

```bash
docker run -e OPENROUTER_API_KEY=your_key llm-forecaster --forecast-only
```

**Enable verbose logging:**

```bash
docker run -e OPENROUTER_API_KEY=your_key llm-forecaster --verbose
```

#### Step 4: Save Outputs to Host

To persist the outputs (results, plots, reports) to your local machine:

```bash
docker run \
  -e OPENROUTER_API_KEY=your_key \
  -v $(pwd)/outputs:/app/outputs \
  llm-forecaster
```

#### Docker Command Quick Reference

| Use Case | Command |
|----------|---------|
| Basic run | `docker run -e OPENROUTER_API_KEY=key llm-forecaster` |
| Single utility | `docker run -e OPENROUTER_API_KEY=key llm-forecaster --utility 1` |
| Quick test (1 window) | `docker run -e OPENROUTER_API_KEY=key llm-forecaster --windows 1` |
| Forecast only (no validation) | `docker run -e OPENROUTER_API_KEY=key llm-forecaster --forecast-only` |
| Save outputs | `docker run -e OPENROUTER_API_KEY=key -v $(pwd)/outputs:/app/outputs llm-forecaster` |
| Verbose mode | `docker run -e OPENROUTER_API_KEY=key llm-forecaster --verbose` |

#### Expected Output

```
============================================================
LLM-Based Utility Load Forecasting System
============================================================

============================================================
Utility_1 - Validation Metrics:
MAE: 613.22 | MAPE: 5.9% | RMSE: 731.94

Utility_1 - Next 24h Forecast:
2024-05-08 01:00: 10500.5 MW
2024-05-08 02:00: 10234.2 MW
...

============================================================
Utility_2 - Validation Metrics:
MAE: 650.03 | MAPE: 6.5% | RMSE: 776.19
...

============================================================
Forecasting complete.
============================================================
```

---

### Option 2: Local Python Installation

#### Step 1: Set Up Environment

```bash
# Navigate to project
cd nexus-assessment

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

#### Step 2: Configure API Keys

Create a `.env` file:

```bash
cp .env.example .env
```

Edit `.env` with your API keys:

```bash
# Required: At least one of these
OPENROUTER_API_KEY=your_openrouter_key  # Primary (DeepSeek R1)
GEMINI_API_KEY=your_gemini_key          # Fallback

# Optional settings
LOG_LEVEL=INFO
MAX_WINDOWS=5  # Limit validation windows for testing
```

#### Step 3: Run Forecasting

```bash
# Run all utilities with full validation and report
python main.py

# Run specific utility
python main.py --utility 1

# Limit validation windows (faster for testing)
python main.py --windows 3

# Skip report generation
python main.py --no-report

# Verbose output
python main.py --verbose
```

#### Step 4: View Results

Results are saved to `outputs/`:

```
outputs/
├── results.json      # All metrics in JSON format
├── report.md         # Human-readable summary
├── pipeline.log      # Detailed execution log
└── plots/            # Visualization images
    ├── utility_1_timeline.png
    ├── utility_1_forecast_sample.png
    ├── utility_1_error_analysis.png
    ├── metrics_summary.png
    └── improvement_journey.png
```

---

### Environment Variables Reference

| Variable | Description | Default |
|----------|-------------|---------|
| `OPENROUTER_API_KEY` | OpenRouter API key for DeepSeek R1 | None (required if no Gemini) |
| `GEMINI_API_KEY` | Google Gemini API key | None (required if no OpenRouter) |
| `DATA_DIR` | Path to input CSV files | `./data` or `/app/data` |
| `OUTPUT_DIR` | Path for output files | `./outputs` or `/app/outputs` |
| `CONTEXT_HOURS` | Hours of historical context | `168` (7 days) |
| `FORECAST_HOURS` | Hours to forecast | `24` |
| `MAX_WINDOWS` | Max validation windows (0=all) | `0` |
| `LOG_LEVEL` | Logging verbosity | `INFO` |

---

### CLI Arguments Reference

**Docker entrypoint (`docker_entrypoint.py`):**

| Argument | Description |
|----------|-------------|
| `--utility, -u` | Run for specific utility (1, 2, or 3) |
| `--windows, -w` | Number of validation windows (default: 3) |
| `--data-dir, -d` | Data directory path |
| `--forecast-only` | Skip validation, only generate forecasts |
| `--verbose, -v` | Enable verbose logging |

**Main script (`main.py`):**

| Argument | Description |
|----------|-------------|
| `--utility, -u` | Run for specific utility (1, 2, or 3) |
| `--windows, -w` | Maximum validation windows per utility |
| `--output, -o` | Output file for results (JSON) |
| `--data-dir, -d` | Data directory path |
| `--report, -r` | Generate plots and markdown report |
| `--no-report` | Skip report generation |
| `--verbose, -v` | Enable verbose logging |

---

## Methodology

### Why This Approach Works

1. **Statistical Summaries > Raw Numbers**
   - LLMs understand patterns better than raw numerical data
   - We provide mean, std, hourly/daily patterns instead of raw values

2. **Chain-of-Thought Reasoning**
   - 15-20% accuracy improvement from explicit reasoning
   - Model explains its predictions step-by-step

3. **Few-Shot Examples**
   - 7-22% error reduction with proper examples
   - Examples show pattern recognition process

4. **DeepSeek R1 Optimization**
   - Temperature 0.6 (NOT 0.0!) per official docs
   - No system prompt - everything in user message
   - 32B parameter sweet spot for reasoning tasks

5. **Post-Processing Pipeline**
   - Bias correction (70% factor)
   - Volatility calibration
   - Transition smoothing (max 1200 MW/hour)
   - Bounds clipping (3.5 std)

### Model Priority

1. **DeepSeek R1 Distill Qwen 32B** (Primary)
   - Best reasoning capabilities
   - FREE on OpenRouter
   - 94.3% MATH-500 accuracy

2. **DeepSeek R1 Distill Qwen 14B** (Fallback)
   - Faster, still good reasoning
   - FREE on OpenRouter

3. **Gemini 2.5 Flash** (Final Fallback)
   - Very fast responses
   - FREE tier available
   - Used when OpenRouter is unavailable

### How I Arrived at This Solution

For a detailed account of the iterative process, design decisions, and key learnings that led to this solution, see [Methodology.md](Methodology.md).

## Expected Performance

Based on research and the winning strategy:

| Metric | Target | Notes |
|--------|--------|-------|
| MAE | < 1,500 MW | 40-50% improvement over baseline |
| MAPE | < 9% | 35-50% improvement |
| RMSE | < 2,000 MW | 35-45% improvement |
| R² | > 0.60 | vs 0.03-0.41 baseline |

## Project Structure

```
nexus-assessment/
├── main.py                # Local entry point (full validation + reports)
├── docker_entrypoint.py   # Docker entry point (clean output format)
├── src/
│   ├── config.py          # Configuration (env vars)
│   ├── domain/            # Business logic (no deps)
│   │   ├── value_objects.py
│   │   ├── forecast_context.py
│   │   └── metrics.py
│   ├── application/       # Use cases
│   │   ├── protocols.py
│   │   ├── forecasting_service.py
│   │   └── validation_service.py
│   └── infrastructure/    # External dependencies
│       ├── llm/           # LLM clients (DeepSeek, Gemini)
│       ├── data/          # CSV loading, data preparation
│       ├── prompts/       # Prompt templates
│       ├── parsing/       # Response parsing
│       ├── plotting/      # Visualization
│       └── post_processing/  # Bias correction
├── tests/                 # Unit tests
├── data/                  # Utility CSV files (Utility_1, 2, 3)
├── outputs/               # Results (JSON, plots, reports)
├── Dockerfile             # Multi-stage Docker build
├── requirements.txt       # Python dependencies
├── .env.example           # Environment template
└── README.md              # This file
```

## API Reference

### ForecastingService

```python
from src.application.forecasting_service import ForecastingService

service = create_forecasting_service()
result = service.forecast(
    historical_data=df,
    target_timestamp=datetime.now(),
    utility_name="Utility_1",
)

# Access results
print(result.processed_loads)  # 24-hour forecast
print(result.context.stats)    # Statistical summary
```

### ValidationService

```python
from src.application.validation_service import ValidationService

validator = ValidationService(context_hours=168, forecast_hours=24)
results = validator.run_validation(
    forecasting_service=service,
    df=data,
    utility_name="Utility_1",
    max_windows=5,
)

print(results.overall_metrics)  # Aggregated MAE, MAPE, RMSE, R²
```

## Testing

```bash
# Run all tests
pytest tests/

# Run with coverage
pytest tests/ --cov=src

# Run specific test file
pytest tests/test_domain.py -v
```

## Troubleshooting

### "No LLM API key configured"
Set at least one of:
- `OPENROUTER_API_KEY` for DeepSeek R1
- `GEMINI_API_KEY` for Gemini fallback

### "All LLM clients failed"
- Check API key validity
- Check rate limits (wait and retry)
- Check internet connectivity

### Low R² scores
- Ensure sufficient context data (168 hours recommended)
- Check for data quality issues
- Post-processing may need tuning for specific utilities

## Design Principles

This codebase follows:

- **SOLID Principles**: Single responsibility, dependency inversion
- **Clean Architecture**: Domain → Application → Infrastructure layers
- **TDD**: Tests drive design decisions
- **Immutability**: Value objects are frozen dataclasses
- **Tell, Don't Ask**: Services command, don't query


## Acknowledgments

- DeepSeek AI for the R1 model series
- Google for Gemini API
- OpenRouter for model access
- Time-LLM paper for methodology insights
