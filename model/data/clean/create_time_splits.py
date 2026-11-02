"""Split policy:
  * Train:      2022-2023
  * Validation: 2024
  * Test:       2025


Run Example:
    python create_time_splits.py \
      --flights upload/den-arrivals-cleaned.csv \
      --output-dir data_splits
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import pandas as pd


DATE_COLUMN = "Date (MM/DD/YYYY)"
DELAY_COLUMN = "Arrival Delay (Minutes)"
SPLIT_YEARS = {
    "train": {2022, 2023},
    "validation": {2024},
    "test": {2025},
}


def make_partitions(flights_path: Path) -> tuple[dict[str, pd.DataFrame], dict[str, Any]]:
    flights = pd.read_csv(flights_path, low_memory=False)
    if DATE_COLUMN not in flights.columns:
        raise ValueError(f"Flight CSV must contain {DATE_COLUMN!r}.")

    flights["Flight Date"] = pd.to_datetime(
        flights[DATE_COLUMN], format="%m/%d/%Y", errors="coerce"
    )
    invalid_date_count = int(flights["Flight Date"].isna().sum())
    flights = flights.dropna(subset=["Flight Date"]).copy()
    flights["Split"] = flights["Flight Date"].dt.year.map(
        lambda year: next((name for name, years in SPLIT_YEARS.items() if year in years), "excluded")
    )

    partitions: dict[str, pd.DataFrame] = {}
    for name in SPLIT_YEARS:
        partitions[name] = (
            flights.loc[flights["Split"].eq(name)]
            .sort_values(["Flight Date", "Scheduled Arrival Time"], kind="stable")
            .reset_index(drop=True)
        )

    excluded = flights.loc[flights["Split"].eq("excluded")]
    summary: dict[str, Any] = {
        "split_policy": {
            "train": "2022-2023",
            "validation": "2024",
            "test": "2025",
            "method": "chronological calendar-year split; no random shuffling",
        },
        "source_rows": int(len(pd.read_csv(flights_path, usecols=[DATE_COLUMN]))),
        "rows_with_invalid_date_excluded": invalid_date_count,
        "rows_outside_2022_2025_excluded": int(len(excluded)),
        "partitions": {},
    }
    for name, frame in partitions.items():
        stats: dict[str, Any] = {
            "rows": int(len(frame)),
            "first_flight_date": frame["Flight Date"].min().strftime("%Y-%m-%d") if len(frame) else None,
            "last_flight_date": frame["Flight Date"].max().strftime("%Y-%m-%d") if len(frame) else None,
        }
        if DELAY_COLUMN in frame.columns:
            delay = pd.to_numeric(frame[DELAY_COLUMN], errors="coerce")
            observed = delay.notna()
            stats["rows_with_delay_label"] = int(observed.sum())
            stats["delay_15_plus_rate"] = (
                float((delay[observed] >= 15).mean()) if observed.any() else None
            )
        summary["partitions"][name] = stats

    # Fail early if the expected period is incomplete; the validation/test result
    # should never silently become a random or partial-year split.
    empty_partitions = [name for name, frame in partitions.items() if frame.empty]
    if empty_partitions:
        raise ValueError(f"No rows found for expected split(s): {empty_partitions}")
    return partitions, summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--flights", type=Path, default=Path("upload/den-arrivals-cleaned.csv"))
    parser.add_argument("--output-dir", type=Path, default=Path("data_splits"))
    args = parser.parse_args()

    partitions, summary = make_partitions(args.flights)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, frame in partitions.items():
        frame.to_csv(args.output_dir / f"den_arrivals_{name}.csv", index=False)
    (args.output_dir / "split_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))
    print(f"\nWrote split files and summary to {args.output_dir}")


if __name__ == "__main__":
    main()