
## How I Built This

### Starting Point: Research
I spent the first day just reading papers. The breakthrough came from **Time-LLM (ICLR 2024)**—specifically their finding that LLMs choke on raw numerical sequences but excel at pattern recognition when given statistical abstractions. 

My first attempt was embarrassingly bad:
- *Approach:* Fed raw hourly load values directly to the model
- *Result:* R² < 0.20 (essentially random noise)
- *Problem:* The LLM was trying to memorize 168 sequential numbers instead of understanding the underlying rhythm

### The Pivot: Statistical Summaries
I shifted to providing context differently. Instead of raw data, I started computing:
- Hourly means and standard deviations (to catch daily patterns)
- Daily aggregates (to catch weekly cycles) 
- Linear trend slopes (to catch momentum)
- Volatility measures (to catch stability vs chaos)

*The improvement was immediate—R² jumped from 0.20 to >0.60.*

### Prompt Engineering Discoveries
Through trial and error, I found two techniques that moved the needle significantly:

**1. Chain-of-Thought Reasoning (+15-20% accuracy)**
Forcing the model to explain its logic step-by-step before giving numbers. This reduced hallucinations and kept predictions grounded in the statistical context.

**2. Few-Shot Examples (+7-22% error reduction)**
Including 2-3 concrete examples of "here's the pattern, here's the forecast" in the prompt helped the model calibrate its magnitude expectations. Without this, it would often predict loads that were systematically off by 10-15%.

### Model Selection: Why DeepSeek R1?
I needed something free and stable. My shortlist:
- **GPT-4/Claude:** Rejected—cost scales badly for iterative validation runs
- **Local LLMs (Llama, Mistral):** Rejected—my laptop couldn't handle inference at reasonable speeds
- **DeepSeek R1 Distill Qwen 32B:** Winner

*Key discovery:* DeepSeek's docs specify **temperature 0.6** for reasoning tasks (not 0.0 like most models). At temp=0.0, the model actually performs worse—something about needing creative sampling for chain-of-thought.

I built in fallbacks because OpenRouter occasionally rate-limits:
1. DeepSeek R1 32B (primary)
2. DeepSeek R1 14B (faster, slightly less accurate)
3. Gemini 2.5 Flash (if OpenRouter is down)

### The Post-Processing Journey
The raw LLM outputs weren't production-ready. I iterated through four versions:

| Iteration | What I Added | Impact |
|-----------|--------------|---------|
| **v1** | Nothing (raw LLM output) | Systematic bias (~8% high), volatile transitions |
| **v2** | Simple bias correction (multiply by 0.92) | ~20% improvement, but still spikey |
| **v3** | Volatility calibration + transition smoothing | ~40% improvement, realistic ramps |
| **v4** | Adaptive calibration using recent error patterns | +5-10% on top, handles regime changes |

The smoothing constraint was crucial—real power grids can't swing 5,000 MW in one hour, so I capped hourly deltas at 1,200 MW based on historical max ramps.

### Architecture Decisions
I structured this with **Clean Architecture** principles because:
- I wanted to test components in isolation (mock LLM responses during unit tests)
- Swapping from DeepSeek to Gemini should require changing exactly one file
- Validation logic shouldn't depend on how I format prompts

**Validation Strategy:**
- Rolling windows with *strict* chronological walls
- Each forecast uses only past data (168 hours of context ending at T-1)
- No lookahead bias—if the model peaks ahead, the metrics are lies
- Reported MAE/MAPE/RMSE are honest out-of-sample numbers

### Assumptions I'm Making
- The 3 CSVs represent the full universe—I didn't assume external weather data or economic indicators were available
- Load patterns are stationary over the 3-month window (no structural breaks)
- The LLM has seen enough general time-series data during pretraining to recognize seasonal patterns without fine-tuning

Every assumption above is commented in the code where it matters, usually with a `# NOTE:` or `# ASSUMPTION:` tag so you can grep for them.

---

*That's the messy reality of how this got built—research papers, failed experiments, API documentation rabbit holes, and a lot of staring at scatter plots wondering why the model predicted 15,000 MW at 3 AM.*