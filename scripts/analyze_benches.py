
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

INPUT = ROOT / "data/processed/benches.clean.csv"
OUTPUT = ROOT / "data/analysis"

OUTPUT.mkdir(parents=True, exist_ok=True)

# Load cleaned dataset.
# Preserve ward codes such as "08" as strings.
df = pd.read_csv(INPUT, dtype={"ward": "string"})

print("=== RESTTO DATA ANALYSIS ===\n")

# 1. Basic overview
print("Total records:", len(df))
print("Existing benches:", (df["status"] == "Existing").sum())
print(
    "Temporarily removed:",
    (df["status"] == "Temporarily Removed").sum()
)

print("\nMissing values:")
print(df.isna().sum())

# 2. Bench types
print("\n=== BENCH TYPES ===")

bench_types = (
    df["assetType"]
    .fillna("Unknown")
    .value_counts()
    .rename_axis("assetType")
    .reset_index(name="count")
)

print(bench_types.to_string(index=False))

bench_types.to_csv(
    OUTPUT / "bench_types.csv",
    index=False
)

# 3. Distribution by ward
print("\n=== BENCHES BY WARD ===")

ward_counts = (
    df.groupby("ward", dropna=False)
    .agg(
        total=("id", "count"),
        existing=("status", lambda s: (s == "Existing").sum()),
        temporarily_removed=(
            "status",
            lambda s: (s == "Temporarily Removed").sum()
        )
    )
    .reset_index()
)

ward_counts["removed_percent"] = (
    ward_counts["temporarily_removed"]
    / ward_counts["total"]
    * 100
).round(1)

ward_counts = ward_counts.sort_values(
    "total",
    ascending=False
)

print(ward_counts.to_string(index=False))

ward_counts.to_csv(
    OUTPUT / "benches_by_ward.csv",
    index=False
)

# 4. Wards with highest removal percentages
print("\n=== HIGHEST TEMPORARY REMOVAL RATES ===")

print(
    ward_counts.sort_values(
        "removed_percent",
        ascending=False
    ).head(5).to_string(index=False)
)

print("\nAnalysis complete!")
print("Results saved to:", OUTPUT)
