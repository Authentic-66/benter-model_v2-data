"""Model runs that are not records, and the built-after-post test. Read-only helpers for tracking scripts.

``excluded_runs.csv`` (date, track, run_time, reason, added) lists logged runs in
``logs/predictions.jsonl`` that are never a card's record: ``run_time`` is the run's
``generated_at`` exactly as logged. Scripts that take "the latest run per race" as the
record skip these rows first, then take the latest of what is left.

``built_after_post``: a record run generated on a later calendar date than the card
was built after the races. Its picks are not picks before post, so scripts that need
those (ticket replay, bet-type hits) leave the model's card out; accuracy-only
scripts still use it.
"""
from __future__ import annotations

import csv
from pathlib import Path

EXCLUDED_CSV = Path(__file__).resolve().parent / "excluded_runs.csv"


def load_excluded(path: str | Path = EXCLUDED_CSV) -> set[tuple[str, str, str]]:
    """``{(track, race_date, generated_at)}`` for every row of excluded_runs.csv."""
    with open(path, encoding="utf-8", newline="") as fh:
        return {(r["track"].strip(), r["date"].strip(), r["run_time"].strip()) for r in csv.DictReader(fh)}


EXCLUDED = load_excluded()


def is_excluded(row: dict, excluded: set = EXCLUDED) -> bool:
    """True if a predictions.jsonl row belongs to a run listed in excluded_runs.csv."""
    return (row["track"], row["race_date"], row["generated_at"]) in excluded


def built_after_post(race_date: str, generated_at: str) -> bool:
    """True if the run was generated on a later date than the races (so after post)."""
    return generated_at[:10] > race_date
