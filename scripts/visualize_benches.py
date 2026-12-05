
import math
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]

DATA = ROOT / "data/processed/benches.clean.csv"
WARD_DATA = ROOT / "data/analysis/benches_by_ward.csv"
OUTPUT = ROOT / "data/analysis"

OUTPUT.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(DATA, dtype={"ward": str})

# ----------------------------------------
# Visualization 1: Geographic distribution
# ----------------------------------------

existing = df[df["status"] == "Existing"]
removed = df[df["status"] == "Temporarily Removed"]

fig, ax = plt.subplots(figsize=(10, 9))

ax.scatter(
    existing["longitude"],
    existing["latitude"],
    s=8,
    alpha=0.45,
    label="Existing"
)

ax.scatter(
    removed["longitude"],
    removed["latitude"],
    s=20,
    alpha=0.8,
    label="Temporarily Removed"
)

ax.set_title("Toronto Street Bench Locations")
ax.set_xlabel("Longitude")
ax.set_ylabel("Latitude")

# Adjust the axes to approximately preserve
# geographic distance proportions at Toronto's latitude.
ax.set_aspect(1 / math.cos(math.radians(43.7)))

ax.legend()
ax.grid(alpha=0.2)

plt.savefig(
    OUTPUT / "bench_locations.png",
    dpi=200,
    bbox_inches="tight"
)

plt.close()


# ----------------------------------------
# Visualization 2: Removal rates by ward
# ----------------------------------------

wards = pd.read_csv(WARD_DATA, dtype={"ward": str})

wards = wards.sort_values(
    "removed_percent",
    ascending=False
)

overall_rate = (
    (df["status"] == "Temporarily Removed").mean() * 100
)

fig, ax = plt.subplots(figsize=(12, 6))

ax.bar(
    wards["ward"],
    wards["removed_percent"]
)

ax.axhline(
    overall_rate,
    linestyle="--",
    label=f"Citywide dataset rate: {overall_rate:.1f}%"
)

ax.set_title("Temporary Bench Removal Rate by Ward")
ax.set_xlabel("Ward")
ax.set_ylabel("Temporarily removed (%)")
ax.legend()

plt.savefig(
    OUTPUT / "removal_rates_by_ward.png",
    dpi=200,
    bbox_inches="tight"
)

plt.close()

print("Visualizations generated successfully!")
print("Saved to:", OUTPUT)
