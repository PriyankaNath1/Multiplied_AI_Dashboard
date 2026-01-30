import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# -----------------------------
# Function: Load and clean dataset
def load_and_clean_data(path: str) -> pd.DataFrame:
    df = pd.read_json(path)

    # Convert timestamp if present
    if "incident_date" in df.columns:
        df["incident_date"] = pd.to_datetime(df["incident_date"], unit="ms", errors="coerce")
        df["year"] = df["incident_date"].dt.year
        df["month"] = df["incident_date"].dt.month
        df["week"] = df["incident_date"].dt.isocalendar().week.astype("Int64")
    else:
        df["incident_date"] = pd.NaT
        df["year"] = "Unknown"
        df["month"] = "Unknown"
        df["week"] = "Unknown"

    # Fill missing values (keep dates as NaT; fill others)
    for col in df.columns:
        if col != "incident_date":
            df[col] = df[col].fillna("Unknown")

    # Convert unhashable columns to string
    for col in df.columns:
        df[col] = df[col].apply(lambda x: str(x) if isinstance(x, (dict, list)) else x)

    return df

# -----------------------------
# Function: Plot + return matplotlib figure
def plot_bar(series: pd.Series, title: str, xlabel: str, ylabel: str):
    fig, ax = plt.subplots(figsize=(7, 4))
    sns.barplot(x=series.index.astype(str), y=series.values, ax=ax)
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.tick_params(axis="x", rotation=45)
    plt.tight_layout()
    return fig

# -----------------------------
# Optional: keep a lightweight generate_insight (no transformers dependency)
def generate_insight(series: pd.Series, plot_name: str, context: str) -> str:
    total = int(series.sum()) if hasattr(series, "sum") else 0
    top_items = series.sort_values(ascending=False).head(3) if hasattr(series, "sort_values") else []
    top_str = ", ".join([f"{idx}: {val}" for idx, val in getattr(top_items, "items", lambda: [])()])
    return f"{plot_name}: total={total}. Top contributors: {top_str}."
