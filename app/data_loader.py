from functools import lru_cache
from pathlib import Path

import pandas as pd


DATA_DIR = Path(__file__).resolve().parent.parent / "data"


@lru_cache(maxsize=1)
def load_foods() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "foods.csv")


@lru_cache(maxsize=1)
def load_meal_templates() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "meal_templates.csv")
