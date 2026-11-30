"""1.4 bundle items 1, 3 and 5 (registered 11/08, 11/09; built 2026-11-30). CANDIDATE ONLY.

Each item has an OFF switch: with an item off, nothing here runs and the live code path
(feature_builder_dpv1, speed_figures_dpv1, scripts/feature_builder) is used unchanged, so
OFF reproduces 1.3.2. Nothing in the live pipeline is edited; the candidate builder
(feature_builder_targets.py --bundle) and pit_pars.py (build-cum) call these functions.

Item 1  PP-date recency (PHASE_6D 1.4 item 1). Where a starter's PP (pp_entries_raw, matched
        by track, date, race and resolved horse: match_item1) shows a last race NEWER than its last race in the DB, i.e.
        pp_days_off < the DB's days since last race (or the DB has none), the two days-off
        features (days_since_last_race, last_race_days_ago) take pp_days_off. Every other
        last-race feature is unchanged.

Item 3  Total lengths behind the winner (cumulative margins), rules (Doug 2026-11-30):
        * entries.beaten_lengths is each horse's margin over the NEXT horse to cross; the
          winner's margin over 2nd is entries.winning_margin_text (beaten_lengths is 0.0).
        * Summed in CROSSING order (finish_pos), from the horse that crossed first. The
          official order (official_finish_pos) still decides placings, ITM and payouts;
          it is not used here.
        * Crossing first (finish_pos 1): 0.0.
        * Dead heats: horses sharing a crossing position share one total; that position's
          margin over the next is counted ONCE for the horses behind. The next position
          must be p + (number of horses at p); a dead-heated pair whose margins disagree
          counts as a missing margin.
        * Missing margins: if the margin of any position ahead is unknown (NULL, or the
          winner's margin text does not parse), every horse behind that point gets NULL.
          A horse's own margin is never needed (so last-placed horses now get a total).
        * Gaps: if crossing positions skip (an unparsed finisher), NULL from the gap on.
          No horse at crossing position 1 -> NULL for the whole race.
        * Did not finish / no finish_pos: NULL.
        Used for (a) the speed figure: horse time = race's recorded final time + total
        lengths x SEC_PER_LENGTH (pars unchanged: they use the race's final time only), and
        (b) last_race_beaten_lengths (= the previous race's total lengths behind the winner).

Item 5  Same-day connection features as of start of day (PHASE_6D 1.4 item 5):
        days_since_trainer_last_win / days_since_jockey_last_win count only wins on dates
        STRICTLY BEFORE the race date. The live helper (scripts/feature_builder
        _prior_days_to_event) lets an earlier entry id on the same day reset the clock,
        which leaks the race's own result (stablemate) into training rows.
"""
from __future__ import annotations

import re
import sqlite3
from contextlib import contextmanager

import numpy as np
from pathlib import Path
import pandas as pd

ITEMS = ("1", "3", "5")


def parse_items(s: str | None) -> set[str]:
    if not s or s.lower() in ("off", "none"):
        return set()
    got = {x.strip() for x in s.split(",") if x.strip()}
    bad = got - set(ITEMS)
    if bad:
        raise SystemExit(f"unknown bundle items {sorted(bad)} (known: {ITEMS})")
    return got


# ----------------------------------------------------------------------------- item 3
def margin_to_lengths(margin):
    """Copy of scripts/equibase_pdf_parser.margin_to_lengths (the live parser's rule).
    proof_item3 checks it reproduces entries.beaten_lengths for every non-winner."""
    if margin is None or (isinstance(margin, float) and np.isnan(margin)) or margin == "":
        return None
    m = margin.lower().strip()
    fixed = {"head": 0.1, "neck": 0.25, "nose": 0.05}
    if m in fixed:
        return fixed[m]
    mat = re.match(r"^(\d+)?(\d/\d)?$", margin)
    if mat:
        whole = int(mat.group(1) or 0)
        frac = 0.0
        if mat.group(2):
            a, b = mat.group(2).split("/")
            frac = int(a) / int(b)
        return whole + frac
    mat = re.match(r"^(\d+?)(\d+)/(\d+)$", margin)
    if mat:
        return int(mat.group(1)) + int(mat.group(2)) / int(mat.group(3))
    return None


def load_margins(conn) -> pd.DataFrame:
    return pd.read_sql_query(
        "SELECT id AS entry_id, race_id, finish_pos, beaten_lengths, winning_margin_text "
        "FROM entries", conn)


def cumulative_lengths(m: pd.DataFrame) -> pd.Series:
    """Total lengths behind the horse that crossed first, indexed by entry_id (rules above)."""
    m = m.copy()
    m["own"] = np.where(m["finish_pos"] == 1,
                        m["winning_margin_text"].map(margin_to_lengths).astype(float),
                        m["beaten_lengths"].astype(float))
    out = pd.Series(np.nan, index=m["entry_id"].to_numpy(), dtype=float)
    f = m[m["finish_pos"].notna()].sort_values(["race_id", "finish_pos", "entry_id"])
    rid = f["race_id"].to_numpy(); pos = f["finish_pos"].to_numpy(int)
    own = f["own"].to_numpy(float); eid = f["entry_id"].to_numpy()
    res = np.full(len(f), np.nan)
    n = len(f); i = 0
    while i < n:
        j = i
        while j < n and rid[j] == rid[i]:
            j += 1
        # positions in this race: groups of equal pos
        k = i
        cum = 0.0 if pos[i] == 1 else np.nan
        expect = 1
        while k < j:
            g = k
            while g < j and pos[g] == pos[k]:
                g += 1
            if pos[k] != expect:
                cum = np.nan                 # gap (or no crossing winner): NULL from here on
            res[k:g] = cum
            margins = own[k:g]
            if np.isnan(margins).any() or (len(margins) > 1 and np.ptp(margins) != 0):
                mg = np.nan                  # unknown, or dead-heated pair disagrees
            else:
                mg = margins[0]
            cum = cum + mg
            expect = pos[k] + (g - k)
            k = g
        i = j
    out.loc[eid] = res
    return out


# ----------------------------------------------------------------------------- item 5
def prior_days_to_event_sod(df, entity_col, event_mask_col, prefix):
    """Start-of-day twin of scripts/feature_builder._prior_days_to_event: days since the
    entity's most recent event on a date strictly before this row's date. Same sort,
    same output columns and row order (merged on entry_id by the caller)."""
    d = df[["entry_id", entity_col, "race_date_dt", event_mask_col]].reset_index(drop=True)
    d = d.sort_values([entity_col, "race_date_dt", "entry_id"])
    ent = d[entity_col].to_numpy(); dates = d["race_date_dt"].to_numpy()
    ev = d[event_mask_col].to_numpy()
    res = np.full(len(d), np.nan)
    n = len(d); s = 0
    while s < n:
        e = s + 1
        while e < n and ent[e] == ent[s]:
            e += 1
        last = None
        i = s
        while i < e:                      # one calendar day of this entity at a time
            k = i
            while k < e and dates[k] == dates[i]:
                k += 1
            if last is not None:
                res[i:k] = (dates[i] - last) / np.timedelta64(1, "D")
            if (ev[i:k] == 1).any():
                last = dates[i]
            i = k
        s = e
    return pd.DataFrame({"entry_id": d["entry_id"].to_numpy(),
                         f"days_since_{prefix}": res})


@contextmanager
def item5_patched():
    """Swap the helper inside aggregate_features (its only DPv1 caller) for the build."""
    import feature_builder_dpv1 as fb      # the module object the builder actually calls
    af = fb.aggregate_features
    old = af._prior_days_to_event
    af._prior_days_to_event = prior_days_to_event_sod
    try:
        yield
    finally:
        af._prior_days_to_event = old


# ----------------------------------------------------------------------------- item 1
ITEM1_COLS = ("days_since_last_race", "last_race_days_ago")


def match_item1(conn) -> pd.DataFrame:
    """One row per pp_entries_raw row: status (matched / no_race / no_horse / horse_not_in_race /
    ambiguous) and matched eid. Rule registered 2026-11-30 (PHASE_6D_ROADMAP 1.4, item 1)."""
    from horse_resolve_cand import resolve
    pp = pd.read_sql_query("SELECT id AS ppid, source_pdf, track, race_date, race_num, program_num, horse_name, "
                           "pp_sire, entry_id AS old_eid, pp_days_off FROM pp_entries_raw ORDER BY id", conn)
    pp["stored_days_off"] = pp["pp_days_off"]
    cor = pd.read_csv(Path(__file__).resolve().parent / "registered" / "item1_pp_corrections.csv")
    norm = pp.horse_name.str.lower().str.replace("[^a-z0-9]", "", regex=True)
    for x in cor.itertuples():   # registered 2026-11-30; exactly one row, stored value as registered
        hit = pp.index[(pp.track == x.track) & (pp.race_date == x.race_date) & (pp.race_num == x.race_num)
                       & (pp.program_num.astype(str) == str(x.program_num)) & (norm == x.horse_norm)]
        if len(hit) != 1 or pp.at[hit[0], "stored_days_off"] != x.stored_days_off:
            raise RuntimeError(f"item 1 correction does not fit the stored PP rows: {x}")
        pp.loc[hit, "pp_days_off"] = float(x.corrected_days_off)
    e = pd.read_sql_query(
        "SELECT e.id AS eid, e.horse_id, t.code AS track, rd.race_date, r.race_num FROM entries e "
        "JOIN races r ON r.id=e.race_id JOIN race_days rd ON rd.id=r.race_day_id JOIN tracks t ON t.id=rd.track_id "
        "WHERE rd.race_date >= ?", conn, params=(pp.race_date.min(),))
    races, by_horse = set(), {}
    for r in e.itertuples():
        k = (r.track, r.race_date, int(r.race_num))
        races.add(k)
        if pd.notna(r.horse_id):
            by_horse.setdefault(k + (int(r.horse_id),), []).append(int(r.eid))
    st, eid, how = [], [], []
    for p in pp.itertuples():
        k = (p.track, p.race_date, int(p.race_num))
        hid, meth, _ = resolve(conn, p.horse_name, None, p.pp_sire)
        hits = by_horse.get(k + (hid,), []) if hid is not None else []
        st.append("no_race" if k not in races else "no_horse" if hid is None else "horse_not_in_race" if not hits
                  else "ambiguous" if len(hits) > 1 else "matched")
        eid.append(hits[0] if len(hits) == 1 else None); how.append(meth)
    pp["status"], pp["eid"], pp["method"] = st, pd.array(eid, dtype="Int64"), how
    dup = pp["eid"].notna() & pp["eid"].duplicated(keep=False)
    pp.loc[dup, "status"] = "ambiguous"
    pp.loc[pp.status != "matched", "eid"] = pd.NA
    bad = pp[pp.old_eid.notna() & pp.eid.notna() & (pp.old_eid != pp.eid)]
    if len(bad):
        raise RuntimeError(f"item 1: {len(bad)} PP rows match a different entry than pp_entries_raw.entry_id")
    return pp


def apply_item1(conn, out: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    pp = match_item1(conn)
    m = pp[pp.status == "matched"].set_index("eid")["pp_days_off"]
    s = out["entry_id"].map(m).to_numpy(float)
    changed = 0
    for c in ITEM1_COLS:
        if c not in out.columns:
            continue
        db = out[c].to_numpy(float)
        # pp_days_off 0 = no earlier race in the PP (debut): not a last race, as pp_feature_bridge (> 0)
        newer = (s > 0) & (np.isnan(db) | (s < db))
        out[c] = np.where(newer, s, db)
        changed = max(changed, int(newer.sum()))
    return out, changed
