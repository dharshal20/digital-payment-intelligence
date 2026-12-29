import warnings
import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.statespace.sarimax import SARIMAX

warnings.filterwarnings('ignore')


def naive(y, h):
    return np.repeat(y.iloc[-1], h)


def seasonal_naive(y, h):
    last = y.iloc[-12:].values
    return np.array([last[i % 12] for i in range(h)])


def drift_12m(y, h):
    step = (y.iloc[-1] - y.iloc[-13]) / 12
    return y.iloc[-1] + step * np.arange(1, h + 1)


def linear_24m(y, h):
    seg = y.iloc[-24:].values
    x = np.arange(len(seg))
    slope, intercept = np.polyfit(x, seg, 1)
    return intercept + slope * np.arange(len(seg), len(seg) + h)


def holt_damped(y, h):
    return ExponentialSmoothing(y, trend='add', damped_trend=True).fit().forecast(h).values


def holt_winters(y, h):
    m = ExponentialSmoothing(y, trend='add', damped_trend=True, seasonal='mul', seasonal_periods=12)
    return m.fit().forecast(h).values


def arima_drift(y, h):
    return SARIMAX(y, order=(1, 1, 1), trend='t').fit(disp=False).forecast(h).values


def sarima(y, h):
    m = SARIMAX(y, order=(0, 1, 1), seasonal_order=(0, 1, 1, 12))
    return m.fit(disp=False).forecast(h).values


MODELS = {
    'Naive': naive,
    'Seasonal naive': seasonal_naive,
    'Drift (last 12m)': drift_12m,
    'Linear trend (last 24m)': linear_24m,
    'Holt damped': holt_damped,
    'Holt-Winters (mult.)': holt_winters,
    'ARIMA(1,1,1)+drift': arima_drift,
    'SARIMA(0,1,1)(0,1,1,12)': sarima,
}


def mape(actual, pred):
    actual, pred = np.asarray(actual), np.asarray(pred)
    return float(np.mean(np.abs((actual - pred) / actual)) * 100)


def rolling_origin(y, h=8, min_train=36, step=3):
    rows = []
    for end in range(min_train, len(y) - h + 1, step):
        train, test = y.iloc[:end], y.iloc[end:end + h]
        for name, fn in MODELS.items():
            try:
                rows.append({'origin': y.index[end - 1], 'model': name, 'mape': mape(test, fn(train, h))})
            except Exception:
                rows.append({'origin': y.index[end - 1], 'model': name, 'mape': np.nan})
    return pd.DataFrame(rows)
