# Time Series & Forecasting — Reference

Use when implementing splits, metrics, features, or baselines. See [SKILL.md](SKILL.md) for principles and when to apply.

## Rolling-Window Validation

```python
def rolling_window_validation(
    df: pd.DataFrame,
    context_window: int = 168,
    forecast_horizon: int = 24,
    step_size: int = 24,
) -> List[Tuple[pd.DataFrame, pd.DataFrame]]:
    splits = []
    for i in range(context_window, len(df) - forecast_horizon + 1, step_size):
        context = df.iloc[i - context_window:i].copy()
        target = df.iloc[i:i + forecast_horizon].copy()
        assert context['timestamp'].max() < target['timestamp'].min()
        splits.append((context, target))
    return splits
```

## Metrics (MAE, MAPE, RMSE, R²)

```python
errors = predictions - actuals
abs_errors = np.abs(errors)
# MAE
metrics['mae'] = float(np.mean(abs_errors))
# MAPE: mask actuals != 0, then mean(|err|/|actual|)*100
# RMSE
metrics['rmse'] = float(np.sqrt(np.mean(errors**2)))
# R²: 1 - ss_res/ss_tot, ss_res=sum(errors**2), ss_tot=sum((actuals-mean(actuals))**2)
```

## Temporal + Lag Features

```python
# Temporal (no look-ahead)
df['hour'] = df[timestamp_col].dt.hour
df['day_of_week'] = df[timestamp_col].dt.dayofweek
df['hour_sin'] = np.sin(2*np.pi*df['hour']/24)
df['hour_cos'] = np.cos(2*np.pi*df['hour']/24)
df['is_weekend'] = df['day_of_week'].isin([5,6]).astype(int)

# Lags (no look-ahead)
for lag in [24, 48, 168]:
    df[f'{value_col}_lag{lag}'] = df[value_col].shift(lag)
df[f'{value_col}_rolling_mean_24'] = df[value_col].shift(1).rolling(24).mean()
```

## Baselines

- **Naive persistence**: `context['load'].tail(horizon).values`
- **Seasonal naive**: `context['load'].tail(season).values[-horizon:]`
- **Rolling mean**: mean of last N hours, scale by hourly pattern from history.

## Autocorrelation

```python
from statsmodels.tsa.stattools import acf, pacf
acf_vals = acf(series, nlags=max_lag, alpha=0.05)
significant_lags = np.where(np.abs(acf_vals[0]) > 2/np.sqrt(len(series)))[0]
```
