import pandas as pd
import numpy as np
from pathlib import Path

ROWS = 200
COLS = 30
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

rng = np.random.default_rng(42)

datasets = {
    "sensors_temperature": {
        "desc": "Показания температурных датчиков",
        "prefix": "temp_sensor",
        "unit": "°C",
        "base": 20.0,
        "noise": 5.0,
    },
    "sensors_pressure": {
        "desc": "Показания датчиков давления",
        "prefix": "pressure",
        "unit": "bar",
        "base": 1.0,
        "noise": 0.2,
    },
    "finance_portfolio": {
        "desc": "Котировки финансовых инструментов",
        "prefix": "asset",
        "unit": "USD",
        "base": 100.0,
        "noise": 10.0,
    },
    "vibration_accelerometer": {
        "desc": "Данные акселерометров (вибрация)",
        "prefix": "accel_ch",
        "unit": "m/s²",
        "base": 0.0,
        "noise": 2.0,
    },
    "power_grid": {
        "desc": "Параметры электросети",
        "prefix": "line",
        "unit": "kW",
        "base": 50.0,
        "noise": 15.0,
    },
}

timestamps = pd.date_range("2024-01-01 00:00:00", periods=ROWS, freq="5min")

for name, meta in datasets.items():
    cols = {"timestamp": timestamps}
    for i in range(1, COLS):
        trend = np.linspace(0, rng.uniform(-5, 5), ROWS)
        wave = meta["noise"] * np.sin(np.linspace(0, rng.uniform(1, 6) * np.pi, ROWS) + rng.uniform(0, np.pi))
        noise = rng.normal(0, meta["noise"] * 0.3, ROWS)
        cols[f"{meta['prefix']}_{i:02d}"] = meta["base"] + trend + wave + noise

    df = pd.DataFrame(cols)
    path = DATA_DIR / f"{name}.csv"
    df.to_csv(path, index=False)
    print(f"  {path}  ({ROWS} rows × {len(df.columns)} cols)")

print("Done.")
