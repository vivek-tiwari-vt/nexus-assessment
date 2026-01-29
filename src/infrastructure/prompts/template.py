"""
Research-Backed Prompt Template for Utility Load Forecasting.

Based on:
- Time-LLM (ICLR 2024)
- 10+ recent research papers on LLM forecasting
- DeepSeek R1 documentation

Key research insights:
1. Statistical summaries > raw numbers for LLMs
2. Chain-of-thought reasoning improves accuracy 15-20%
3. Few-shot examples reduce error 7-22%
4. Structured JSON output is more reliable
"""

# The main prompt template - research optimized for DeepSeek R1
FORECAST_PROMPT_TEMPLATE = '''━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🎯 TASK: UTILITY LOAD FORECASTING
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

You are an expert utility load forecaster with deep understanding of electricity demand patterns.

📊 UTILITY CONTEXT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Utility: {utility_name}
Time Period: {current_date} ({day_of_week})
Season: {season}

Operating Characteristics:
• Typical Range: {min_load:,.0f} - {max_load:,.0f} MW
• Average Load: {mean_load:,.0f} MW (±{std_load:,.0f} MW)
• Peak Hour: {peak_hour}:00 (~{peak_load:,.0f} MW)
• Trough Hour: {trough_hour}:00 (~{trough_load:,.0f} MW)
• Weekday Pattern: {weekday_avg:,.0f} MW average
• Weekend Pattern: {weekend_avg:,.0f} MW average

📈 STATISTICAL ANALYSIS (Last 7 Days)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

{statistical_summary}

Hourly Load Patterns (7-day averages):
{hourly_patterns}

Day-of-Week Patterns:
{daily_patterns}

Recent Trend: {trend_description}

Current State:
• Current Time: {current_timestamp}
• Current Load: {current_load:,.0f} MW
• Hour-to-Hour Change: {recent_change:+.0f} MW
• Position in Daily Cycle: {cycle_position}

📚 PATTERN RECOGNITION EXAMPLES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Example 1 - Morning Ramp (Weekday):
Historical Context: Tuesday 07:00, load at 11,200 MW
Pattern Analysis: "Morning ramp period - residential awakening, commercial buildings starting up. 
                   Historical 07:00 weekday average is 11,400 MW. Expect steady 500-800 MW/hour 
                   increase toward midday plateau around 14,000 MW."
Forecast: 11,450 MW (Confidence: 85%, reasoning: Strong historical consistency)

Example 2 - Evening Peak (Weekend):
Historical Context: Saturday 19:00, load at 14,800 MW
Pattern Analysis: "Weekend evening peak - residential demand high but commercial minimal.
                   Historical Saturday 19:00 average is 15,100 MW. Lower than weekday peaks
                   due to reduced commercial/industrial activity."
Forecast: 15,050 MW (Confidence: 80%, reasoning: Weekend patterns more variable)

Example 3 - Overnight Minimum:
Historical Context: Thursday 04:00, load at 10,300 MW
Pattern Analysis: "Overnight trough approaching minimum. Historical 04:00 weekday average
                   is 11,100 MW. Minimal residential/commercial demand. Will stabilize
                   at trough for 1-2 hours before morning ramp begins."
Forecast: 10,950 MW (Confidence: 90%, reasoning: Overnight periods highly predictable)

🎯 YOUR FORECASTING TASK
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Generate hourly load forecasts for the next 24 hours starting {forecast_start}.

🧠 REASONING PROCESS (THINK STEP-BY-STEP)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Before generating forecasts, reason through these questions:

1. **Current Position Analysis:**
   - Where are we in the daily cycle? (ramp up / peak / decline / overnight)
   - Is this a weekday or weekend? How does that affect magnitude?
   - What was the trend over the last 24 hours?

2. **Pattern Matching:**
   - What does historical data show for these hours and this day-of-week?
   - Are we in a typical range or experiencing unusual conditions?
   - What hour-to-hour transitions are normal?

3. **Forecast Construction:**
   - Start from current load, project forward smoothly
   - Respect typical hourly change rates (500-1000 MW/hour max)
   - Match historical hourly averages while accounting for trends
   - Maintain realistic peak-to-trough ratios (1.4-1.5x)

4. **Uncertainty Assessment:**
   - Peak/trough hours: High confidence (very consistent)
   - Transition periods: Medium confidence (some variability)
   - Unusual conditions: Lower confidence (less predictable)

📤 OUTPUT FORMAT (STRICT JSON ONLY)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Return ONLY valid JSON with this exact structure:

{{
  "reasoning": {{
    "current_situation": "<describe current state in daily cycle>",
    "key_patterns": ["<pattern 1>", "<pattern 2>", "<pattern 3>"],
    "forecast_approach": "<how you're constructing the forecast>",
    "uncertainty_factors": ["<factor 1>", "<factor 2>"]
  }},
  "forecasts": [
    {{
      "hour": 1,
      "timestamp": "{forecast_hour_1}",
      "load_mw": <value>,
      "confidence": <0-100>,
      "rationale": "<one sentence explanation>"
    }},
    {{
      "hour": 2,
      "timestamp": "{forecast_hour_2}",
      "load_mw": <value>,
      "confidence": <0-100>,
      "rationale": "<one sentence explanation>"
    }}
  ]
}}

Note: Include all 24 hours following the same pattern.

⚠️ CRITICAL CONSTRAINTS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. ALL loads MUST be between {min_bound:,.0f} and {max_bound:,.0f} MW
2. Hour-to-hour changes should be < 1,200 MW (no sudden jumps)
3. Daily peak should occur between 17:00-21:00
4. Daily trough should occur between 03:00-05:00
5. Weekday loads typically ~8% higher than weekends
6. Forecast MUST smoothly continue from current load: {current_load:,.0f} MW
7. Total 24-hour average should be near {daily_avg:,.0f} MW
8. MUST output exactly 24 forecasts

Please reason step by step about the patterns, then generate your forecast.
Put your reasoning in the 'reasoning' object, then provide all 24 hourly forecasts.
'''
