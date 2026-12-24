"""4-week night demand forecast by city. Method: average of the same weekday over the last 4 weeks."""
import numpy as np
import pandas as pd


def daily_night_orders(orders):
    """One row per night since launch, one column per city."""
    night = orders[orders.hour_band == "00-04 (night)"]
    return night.groupby([night.ts_ist.dt.normalize(), "city"]).size().unstack(fill_value=0)


def weekday_average(history, days=28):
    """Forecast the next `days` nights from the last 28 nights of history."""
    recent = history.tail(28)
    by_weekday = recent.groupby(recent.index.dayofweek).mean()
    future = pd.date_range(history.index.max() + pd.Timedelta(days=1), periods=days)
    result = by_weekday.loc[future.dayofweek]
    result.index = future
    return result


def backtest(history, holdout=14):
    """Hide the last `holdout` nights, forecast them, and return the average % error."""
    train, test = history.iloc[:-holdout], history.iloc[-holdout:]
    predicted = weekday_average(train, holdout)
    return 100 * (np.abs(predicted - test).sum() / test.sum())


if __name__ == "__main__":
    history = daily_night_orders(pd.read_parquet("data/dashboard.parquet"))
    forecast = weekday_average(history)
    print("Backtest error % (last 14 nights):\n", backtest(history).round(1))
    print("\nWeekly forecast:\n", forecast.resample("7D").sum().round(0))
    print("\nLast 4 weeks actual, total:\n", history.tail(28).sum())
