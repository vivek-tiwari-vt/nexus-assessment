# LLM-Based Utility Load Forecasting Report

**Generated:** 2026-01-28 21:43:27
**Model:** DeepSeek R1 Distill Qwen 32B
**Utilities:** Utility_1, Utility_2, Utility_3
**Validation Windows:** 8

---

## Executive Summary

### Overall Performance

| Metric | Average | Target | Status |
|--------|---------|--------|--------|
| MAE | 589.01 MW | < 1,200 MW | ✅ |
| MAPE | 5.70% | < 7% | ✅ |
| RMSE | 703.41 MW | - | - |
| R² | 0.5850 | > 0.70 | ⚠️ |

### Key Findings

- **Utilities Evaluated:** 3
- **Best Performing:** Utility_3
- **Average Accuracy:** 94.3% (based on MAPE)

### Performance Assessment

**GOOD:** Most target metrics achieved.

---

# Individual Utility Analysis

Each utility's detailed performance with visualizations.

---

## Utility_1 🟡

**Overall Assessment:** Good - Performance meets most target metrics with room for improvement.

### Performance Metrics

| Metric | Value | Target | Status |
|--------|-------|--------|--------|
| MAE | 613.22 MW | < 1,200 MW | ✅ |
| MAPE | 5.93% | < 7% | ✅ |
| RMSE | 731.94 MW | - | - |
| R² | 0.5242 | > 0.70 | ⚠️ |
| Windows Validated | 3 | - | - |

### Window-by-Window Performance

| Window | Start Date | MAE (MW) | MAPE (%) | R² |
|--------|------------|----------|----------|-----|
| 1 | 2022-05-08 | 502.16 | 5.29 | 0.5942 |
| 2 | 2022-05-09 | 820.21 | 7.64 | 0.2908 |
| 3 | 2022-05-10 | 517.28 | 4.86 | 0.6875 |

### Visualizations

#### **Forecast vs Actual Timeline**

Shows how the LLM forecasts track the actual load over the validation period. Closer alignment indicates better forecast accuracy.

![utility_1_timeline](plots/utility_1_timeline.png)

#### **24-Hour Forecast Sample**

A detailed view of a single 24-hour forecast window with confidence bands. Shows hourly prediction accuracy and uncertainty estimates.

![utility_1_forecast_sample](plots/utility_1_forecast_sample.png)

#### **Error Distribution Analysis**

Distribution of forecast errors showing bias and spread. A centered distribution near zero indicates unbiased forecasts.

![utility_1_error_analysis](plots/utility_1_error_analysis.png)

### Key Insights

- Moderate correlation; some patterns not fully captured
- Good accuracy within acceptable error margins
- Moderate absolute error; acceptable for most applications

---

## Utility_2 🟡

**Overall Assessment:** Good - Performance meets most target metrics with room for improvement.

### Performance Metrics

| Metric | Value | Target | Status |
|--------|-------|--------|--------|
| MAE | 650.03 MW | < 1,200 MW | ✅ |
| MAPE | 6.53% | < 7% | ✅ |
| RMSE | 776.19 MW | - | - |
| R² | 0.6018 | > 0.70 | ⚠️ |
| Windows Validated | 3 | - | - |

### Window-by-Window Performance

| Window | Start Date | MAE (MW) | MAPE (%) | R² |
|--------|------------|----------|----------|-----|
| 1 | 2023-05-08 | 643.64 | 6.15 | 0.6495 |
| 2 | 2023-05-09 | 618.04 | 6.24 | 0.5804 |
| 3 | 2023-05-10 | 688.41 | 7.21 | 0.5756 |

### Visualizations

#### **Forecast vs Actual Timeline**

Shows how the LLM forecasts track the actual load over the validation period. Closer alignment indicates better forecast accuracy.

![utility_2_timeline](plots/utility_2_timeline.png)

#### **24-Hour Forecast Sample**

A detailed view of a single 24-hour forecast window with confidence bands. Shows hourly prediction accuracy and uncertainty estimates.

![utility_2_forecast_sample](plots/utility_2_forecast_sample.png)

#### **Error Distribution Analysis**

Distribution of forecast errors showing bias and spread. A centered distribution near zero indicates unbiased forecasts.

![utility_2_error_analysis](plots/utility_2_error_analysis.png)

### Key Insights

- Moderate correlation; some patterns not fully captured
- Good accuracy within acceptable error margins
- Moderate absolute error; acceptable for most applications

---

## Utility_3 🟡

**Overall Assessment:** Good - Performance meets most target metrics with room for improvement.

### Performance Metrics

| Metric | Value | Target | Status |
|--------|-------|--------|--------|
| MAE | 503.78 MW | < 1,200 MW | ✅ |
| MAPE | 4.62% | < 7% | ✅ |
| RMSE | 602.09 MW | - | - |
| R² | 0.6291 | > 0.70 | ⚠️ |
| Windows Validated | 2 | - | - |

### Window-by-Window Performance

| Window | Start Date | MAE (MW) | MAPE (%) | R² |
|--------|------------|----------|----------|-----|
| 1 | 2024-05-09 | 424.94 | 3.83 | 0.6907 |
| 2 | 2024-05-10 | 582.62 | 5.42 | 0.5676 |

### Visualizations

#### **Forecast vs Actual Timeline**

Shows how the LLM forecasts track the actual load over the validation period. Closer alignment indicates better forecast accuracy.

![utility_3_timeline](plots/utility_3_timeline.png)

#### **24-Hour Forecast Sample**

A detailed view of a single 24-hour forecast window with confidence bands. Shows hourly prediction accuracy and uncertainty estimates.

![utility_3_forecast_sample](plots/utility_3_forecast_sample.png)

#### **Error Distribution Analysis**

Distribution of forecast errors showing bias and spread. A centered distribution near zero indicates unbiased forecasts.

![utility_3_error_analysis](plots/utility_3_error_analysis.png)

### Key Insights

- Moderate correlation; some patterns not fully captured
- Excellent accuracy with very low percentage error
- Moderate absolute error; acceptable for most applications



---

# Overall Summary

Aggregate performance across all utilities.

## Utility Comparison

| Utility | MAE (MW) | MAPE (%) | R² | Rank |
|---------|----------|----------|-----|------|
| Utility_3 | 503.78 | 4.62 | 0.6291 | 🥇 |
| Utility_2 | 650.03 | 6.53 | 0.6018 | 🥈 |
| Utility_1 | 613.22 | 5.93 | 0.5242 | 🥉 |

**Averages:** MAE=589.01 MW | MAPE=5.70% | R²=0.5850

## Summary Visualizations

### Metrics Comparison

Comparison of key metrics (MAE, MAPE, R²) across all utilities.

![metrics_summary](plots/metrics_summary.png)

## Target Assessment

| Metric | Value | Target | Status |
|--------|-------|--------|--------|
| MAE | 589.01 MW | < 1,200 MW | ✅ PASS |
| MAPE | 5.70% | < 7% | ✅ PASS |
| R² | 0.5850 | > 0.70 | ❌ FAIL |



## Performance Improvement Journey

This section shows how the model performance improved through iterative development.

| Version | MAE (MW) | MAPE (%) | R² | Improvement |
|---------|----------|----------|-----|-------------|
| Baseline (Initial) | 990.87 | 9.77 | -0.5000 | +0.0% |
| Priority Fixes | 843.49 | 8.33 | -0.0300 | +14.9% |
| R² Correction | 606.73 | 5.88 | 0.5700 | +38.8% |
| Quick Wins | 551.13 | 5.36 | 0.6300 | +44.4% |
| Current Run | 589.01 | 5.70 | 0.5850 | +40.6% |

![Improvement Journey](plots/improvement_journey.png)


## Technical Details

### Model Configuration

- **Primary Model:** DeepSeek R1 Distill Qwen 32B
- **Temperature:** 0.6
- **Max Tokens:** 4096

### Post-Processing Pipeline

1. **Adaptive Calibration:** Adjusts to recent mean and volatility
2. **Trend Adjustment:** Accounts for recent load trends
3. **Seasonal Naive Blending:** Conservative approach for edge cases
4. **Bias Correction:** Systematic bias detection and correction
5. **Volatility Calibration:** Matches forecast volatility to historical
6. **Pattern Alignment:** Aligns with hourly patterns
7. **Transition Smoothing:** Smooths abrupt transitions
8. **Bounds Clipping:** Enforces reasonable bounds

### Guardrails

- Empty response detection and retry
- Rate limit handling
- Response validation (minimum length, JSON structure)
- Timeout management (180s default)
- Emergency R² correction


## Recommendations

### Immediate Actions

- **Improve R²:** Consider increasing ensemble size or adjusting emergency correction threshold
- **Feature Engineering:** Add more contextual features to prompts

### Long-term Improvements

1. **Data Quality:** Ensure consistent data preprocessing
2. **Model Tuning:** Experiment with different temperature values
3. **Ensemble Methods:** Add more models to the fallback chain
4. **Feature Expansion:** Include weather data if available
5. **Monitoring:** Implement drift detection for production


## Conclusion

The system shows **strong performance** with most targets met.

### Final Metrics Summary

| Metric | Value | Target | Status |
|--------|-------|--------|--------|
| MAE | 589.01 MW | < 1,200 MW | ✅ |
| MAPE | 5.70% | < 7% | ✅ |
| R² | 0.5850 | > 0.70 | ❌ |

**System Status:** NEAR PRODUCTION

---

*Report generated by LLM-Based Utility Load Forecasting System*
