"""1.4 candidate: resolve a PP horse to a DB horse id, with the flagged suffix fallback.

Approved by Doug 2026-11-27. Candidate only (not wired into any loader; that is step 5).

Normal path: the suffix-aware key (``normalize_name(pp horse_name)``, e.g. "Restore (FR)"
-> "restorefr") must match ``horses.normalized_name`` exactly.

Fallback, used ONLY when the normal key finds nothing AND the PP name carries no country
suffix (the suffix was missed, e.g. a breeder line cut off before the code):
  * the bare key must find no suffix-free horse (it found nothing above), and
  * exactly one horse must exist whose key is the bare key + its own country code
    ("restore" + "fr"), and
  * where both sires are known, the PP sire must match that horse's sire
    (``sires.normalized_name``; the PP drops the sire's suffix, and so does that key).
A sire mismatch, two or more suffixed twins, or none -> no match (new horse), flagged.
Every fallback decision (used or refused) is returned as a log record; callers write it.
"""
from __future__ import annotations

import re


def _norm(s: str | None) -> str:
    return re.sub(r"[^a-z0-9]+", "", (s or "").lower())


def resolve(db, horse_name: str, horse_country: str | None, pp_sire: str | None):
    """Return (horse_id or None, method, log_record or None)."""
    key = _norm(horse_name)
    r = db.execute("SELECT id FROM horses WHERE normalized_name=?", (key,)).fetchone()
    if r:
        return r[0], "exact", None
    if horse_country:          # the suffix was read: no fallback, it is a new horse
        return None, "new", None
    twins = db.execute(
        """SELECT h.id, h.name, h.country, s.normalized_name
           FROM horses h LEFT JOIN sires s ON s.id = h.sire_id
           WHERE h.country IS NOT NULL AND h.normalized_name = ? || lower(h.country)""", (key,)).fetchall()
    rec = dict(method="suffix_fallback", pp_name=horse_name, bare_key=key, pp_sire=pp_sire,
               candidates=[f"{t[0]} {t[1]}" for t in twins])
    if not twins:              # nothing to fall back to: a new horse, not a refusal
        return None, "new", None
    if len(twins) > 1:
        rec.update(decision="refused: %d suffixed twins" % len(twins), matched_id=None)
        return None, "suffix_fallback_refused", rec
    hid, name, cc, db_sire = twins[0]
    ps = _norm(re.sub(r"\s*\([^)]*\)\s*$", "", pp_sire or ""))
    if ps and db_sire and ps != db_sire:
        rec.update(decision=f"refused: sire mismatch (PP {pp_sire!r} vs DB {db_sire!r})", matched_id=None)
        return None, "suffix_fallback_refused", rec
    rec.update(decision="used" + ("" if (ps and db_sire) else " (sire unchecked: not known on both sides)"),
               matched_id=hid, matched_name=name, db_sire=db_sire)
    return hid, "suffix_fallback", rec
