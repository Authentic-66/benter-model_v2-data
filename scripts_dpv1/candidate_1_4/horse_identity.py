"""1.4 horse identity rule (Doug, 2026-11-23), shared by load_with_candidate.py and
rekey_horses.py.

The country-of-foaling suffix is part of a horse's identity: "Never Walk Alone"
(foaled in the USA, no suffix on the chart) and "Neverwalkalone (BRZ)" are two horses.
The live loader keys horses on normalize_name(name) with the suffix stripped, so
they shared one key. The candidate key is normalize_name(name + " (CC)").
"""
import re


def horse_name_with_country(name: str, country: str | None) -> str:
    if country and not name.rstrip().endswith(f"({country})"):
        return f"{name} ({country})"
    return name


def horse_key(name: str, country: str | None) -> str:
    # same as equibase_pdf_parser.normalize_name, applied to the suffixed name
    return re.sub(r"[^a-z0-9]+", "", horse_name_with_country(name, country).lower())
