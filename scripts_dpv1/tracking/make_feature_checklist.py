"""Write the one-page plain-English checklist of the live model's features.

Read-only: loads dpv1.pkl only to read its feature list, and refuses to write
if the groups below do not cover exactly that list. Writes the page to
D:/Benter Model_v2 Data/feature_checklist.html and a copy beside this script.

    python scripts_dpv1/tracking/make_feature_checklist.py
"""
from __future__ import annotations

import html
import pickle
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DPV1 = HERE.parent
sys.path.insert(0, str(DPV1))
OUT_MAIN = Path("D:/Benter Model_v2 Data/feature_checklist.html")
OUT_COPY = HERE / "feature_checklist.html"

# Filled in on race night from the PP file when the horse has no chart history
# (pp_feature_bridge.BRIDGEABLE). They still train on chart history.
PP_FILLED = {
    "career_starts", "days_since_last_race", "last_race_days_ago",
    "last_race_beaten_lengths", "last_race_speed_figure",
    "running_style_last_3", "historical_surface_winrate_shrunk",
    "surface_specialist_flag", "distance_specialist_flag",
    "blinkers_change_flag", "is_first_time_blinkers", "is_first_time_lasix",
    "lasix_first_time", "equipment_change_flag",
    "weight_change_from_last_race", "weight_lbs", "class_change_from_last",
    "distance_change_from_last_race", "distance_change_bucket",
    "surface_change_from_last_race",
}

GROUPS: list[tuple[str, list[tuple[str, str]]]] = [
    ("Recent form", [
        ("last_race_finish_pos", "Where he finished last time"),
        ("last_race_won", "Won last time out (yes/no)"),
        ("last_race_beaten_lengths", "Lengths beaten last time (0 if he won)"),
        ("last_race_field_size", "How many ran last time (puts the finish in context)"),
        ("last_3_avg_finish", "Average finish over his last 3 starts"),
        ("last_race_was_maiden", "Last race was a maiden race"),
        ("last_race_troubled_trip", "Chart comment shows trouble last time"),
        ("last_str_gain", "Lengths gained or lost from stretch call to wire last time"),
        ("last_str_gain_rank_pct", "How that stretch run ranked in its field (best to worst)"),
        ("career_starts", "Career starts"),
        ("career_wins", "Career wins"),
        ("career_win_pct_shrunk", "Career win %"),
        ("career_itm_pct_shrunk", "Career in-the-money %"),
    ]),
    ("Class", [
        ("race_type", "Kind of race: maiden, claiming, allowance, stakes"),
        ("claiming_price", "Claiming price (blank if not a claimer)"),
        ("class_score", "Today's level on our class ladder"),
        ("class_change_from_last", "Up, same or down in class from last race"),
        ("class_score_change_from_last", "How big that class move is"),
        ("purse_change_from_last", "Purse today vs last race, as a % change"),
    ]),
    ("Speed figures", [
        ("last_race_speed_figure", "Our own speed figure from his last race"),
        ("speed_trajectory_3_races", "Figures improving or declining over last 3"),
        ("track_distance_par_time_sec", "Par time for this track, distance and surface"),
        ("track_dirt_bias_90d", "Dirt running fast or slow vs par, last 90 days"),
        ("track_turf_bias_90d", "Turf running fast or slow vs par, last 90 days"),
    ]),
    ("Pace and running style", [
        ("early_pace_position_projected", "Projected early position: front, press or off the pace"),
        ("pace_pressure_in_race", "Expected pace of the race: hot, moderate or slow"),
        ("pace_type_last_race", "Style last time: front, stalk, mid-pack, closer"),
        ("pace_progression_last_race", "Positions gained or lost from early call to finish last time"),
        ("running_style_last_3", "Usual running style over last 3"),
        ("gate_break_avg_last_3", "How sharply he breaks (average start position, last 3)"),
        ("track_bias_running_style", "Which style the track is favoring lately"),
    ]),
    ("Jockey", [
        ("jockey_30d_winrate_shrunk", "Jockey win %, last 30 days"),
        ("jockey_90d_winrate_shrunk", "Jockey win %, last 90 days"),
        ("jockey_365d_winrate_shrunk", "Jockey win %, last year"),
        ("jockey_at_track_winrate_shrunk", "Jockey win % at this track"),
        ("jockey_at_surface_winrate_shrunk", "Jockey win % on this surface"),
        ("jockey_at_distance_winrate_shrunk", "Jockey win % at sprints or routes (whichever today is)"),
        ("jockey_at_other_tracks_winrate", "Jockey win % at other tracks"),
        ("jockey_at_other_tracks_starts", "How many rides that other-track % is based on"),
        ("jockey_home_track", "Track he rides at most"),
        ("is_at_jockey_home_track", "Riding at his home track today"),
        ("jockey_starts_30d", "How busy he is: rides in last 30 days"),
        ("days_since_jockey_last_win", "Days since his last win"),
    ]),
    ("Trainer", [
        ("trainer_30d_winrate_shrunk", "Trainer win %, last 30 days"),
        ("trainer_90d_winrate_shrunk", "Trainer win %, last 90 days"),
        ("trainer_365d_winrate_shrunk", "Trainer win %, last year"),
        ("trainer_recent_form_trend", "Barn heating up or cooling off"),
        ("trainer_at_track_winrate_shrunk", "Trainer win % at this track"),
        ("trainer_at_surface_winrate_shrunk", "Trainer win % on this surface"),
        ("trainer_at_distance_winrate_shrunk", "Trainer win % at sprints or routes"),
        ("trainer_at_other_tracks_winrate", "Trainer win % at other tracks"),
        ("trainer_at_other_tracks_starts", "How many starters that other-track % is based on"),
        ("trainer_home_track", "Track the barn runs at most"),
        ("is_at_trainer_home_track", "Running at the barn's home track today"),
        ("trainer_starts_30d", "How busy the barn is: starters in last 30 days"),
        ("days_since_trainer_last_win", "Days since the barn's last win"),
        ("trainer_dropping_class_win_pct", "Trainer win % when dropping in class"),
        ("trainer_rising_class_win_pct", "Trainer win % when moving up in class"),
        ("trainer_off_layoff_win_pct", "Trainer win % off a layoff (60+ days)"),
        ("trainer_first_time_starters_win_pct", "Trainer win % with first-time starters"),
        ("new_trainer_flag", "Different trainer than last race"),
    ]),
    ("Layoff and fitness", [
        ("days_since_last_race", "Days since his last race"),
        ("last_race_days_ago", "Same as the line above (kept under a second name)"),
        ("second_race_back_pattern", "Second start back off a layoff (bounce risk)"),
    ]),
    ("Distance and surface", [
        ("distance_furlongs", "Today's distance in furlongs"),
        ("distance_yards", "Same distance in yards (duplicate of the line above)"),
        ("distance_change_from_last_race", "Longer or shorter than last time, and by how much"),
        ("distance_change_bucket", "Sprint to route, route to sprint, or same type"),
        ("distance_specialist_flag", "Has won more than once at this distance"),
        ("surface", "Dirt, turf or synthetic"),
        ("surface_change_from_last_race", "Different surface than last time"),
        ("surface_specialist_flag", "Has won more than once on this surface"),
        ("historical_surface_winrate_shrunk", "His win % on this surface"),
        ("track_condition", "Fast, sloppy, muddy, firm, yielding, etc."),
        ("condition_change_from_last_race", "Different track condition than last time"),
        ("historical_condition_winrate_shrunk", "His win % on this track condition"),
        ("is_sealed_track", "Track sealed (wet dirt)"),
    ]),
    ("Post and field", [
        ("post_position", "Post position"),
        ("field_size", "Number of starters after scratches"),
        ("rail_bias_flag", "Rail has been an advantage lately"),
        ("outside_bias_flag", "Outside posts have been an advantage lately"),
    ]),
    ("Other", [
        ("track_code", "Which track (lets each track have its own baseline)"),
        ("starts_at_track", "His starts at this track"),
        ("wins_at_track", "His wins at this track"),
        ("track_specialist_flag", "Has won more than once at this track"),
        ("is_shipping_today", "Shipping in: last race was at a different track"),
        ("horse_shipping_success_rate", "His in-the-money % when he ships"),
        ("horse_shipping_starts", "How many shipping starts that % is based on"),
        ("weight_lbs", "Weight carried"),
        ("weight_change_from_last_race", "Weight up or down from last race"),
        ("blinkers_change_flag", "Blinkers on or off today"),
        ("is_first_time_blinkers", "First time blinkers"),
        ("equipment_change_flag", "Any equipment change"),
        ("is_first_time_lasix", "First time Lasix"),
        ("lasix_first_time", "First time Lasix (second version of the line above)"),
        ("lasix_off", "Lasix taken off today"),
    ]),
]

# (factor, history status, detail)
NOT_IN_MODEL = [
    ("Workouts (number, bullets, days since last work, work times)", "PP only",
     "Not in result charts. PP files from May 2026 only (92 cards)."),
    ("Brisnet speed figures", "PP only",
     "Our own figures (in the 96) go back years; Brisnet's are only in the PP files."),
    ("Brisnet pace figures (E1, E2, Late)", "PP only",
     "Charts give call positions and fractions, but not pace figures."),
    ("Prime Power", "PP only", "Brisnet's rating, only in the PP files."),
    ("Brisnet trainer angles and jockey angles", "PP only",
     "e.g. trainer % off layoff or first time turf, as printed in the PP."),
    ("Brisnet J/T combo % (60 days) and hot-combo flag", "PP only", ""),
    ("QuickPlay positive / negative comments", "PP only", ""),
    ("Morning line", "PP only", "Charts carry final odds, never the morning line."),
    ("Lifetime record at distance / surface (PP header)", "PP only",
     "The 96 count only races in our charts, so starts at other tracks are missed."),
    ("Final odds / favorite", "Yes",
     "In every chart. Kept out on purpose: the market is blended in separately."),
    ("Jockey change from last race", "Yes", "From charts; built but not used."),
    ("Trainer + jockey combo win %", "Yes", "From charts; built but not used."),
    ("Horse age and sex", "Partial", "About 75% of 2023-25 starters have a foaling date and sex on file."),
    ("Pedigree: sire / dam-sire on turf, wet, distance, first-timers", "Partial",
     "About 75% of 2023-25 starters have a sire on file."),
    ("Your v10 sire / trainer / jockey bet-or-fade flags", "Yes",
     "Stored for about 116,000 starters."),
    ("Class context: average class last 5, steady finishes, true drop",
     "Yes", "Built and tested in 2026; runs in shadow only."),
    ("Purse in dollars (not just the change)", "Yes", "In every chart."),
    ("How green the field is (debut and lightly raced share)", "Yes", "Built and tested in 2026; not in 1.3.2."),
    ("Trip comments beyond \"trouble\" (e.g. wide, steadied, rank)", "Yes",
     "Comment text is in every chart; only the trouble flag is used."),
    ("Track variant for the day", "Yes", "From charts; built but not used."),
    ("Post position win % at this track", "Yes", "From charts; built but not used."),
    ("Owner form", "Yes", "Owner is in the charts; not built."),
    ("Weather and temperature", "Yes", "In the charts; not used."),
    ("Turf rail setting", "Partial", "Charted in about 12% of 2023-25 starts."),
    ("Time of year / day of the meet", "Yes", "Can be worked out from dates; not used."),
]


def build() -> str:
    import train_dpv1  # noqa: F401  (needed to unpickle)
    fund = list(pickle.load(open(DPV1 / "dpv1.pkl", "rb")).fund_cols)
    listed = [c for _, rows in GROUPS for c, _ in rows]
    if sorted(listed) != sorted(fund) or len(listed) != len(set(listed)):
        missing = set(fund) - set(listed)
        extra = set(listed) - set(fund)
        raise SystemExit(f"group list != model features. missing={missing} extra={extra}")

    e = html.escape
    parts = []
    n = 0
    for title, rows in GROUPS:
        parts.append(f'<h2>{e(title)} <span class="ct">({len(rows)})</span></h2><ul>')
        for code, text in rows:
            n += 1
            tag = ' <span class="pp" title="Filled from the PP on race night when the horse has no chart history">PP fill</span>' if code in PP_FILLED else ""
            parts.append(
                f'<li><label><input type="checkbox" data-k="{e(code)}" data-n="{e(text)}">'
                f'<span class="t">{e(text)}{tag}</span></label></li>')
        parts.append("</ul>")
    assert n == 96

    extra_rows = "".join(
        f'<li><label><input type="checkbox" data-k="x{i}" data-n="{e(f)}"><span class="t">{e(f)} '
        f'<span class="h h-{e(s.split()[0].lower())}">{e(s)}</span>'
        f'{"<br><span class=d>" + e(d) + "</span>" if d else ""}</span></label></li>'
        for i, (f, s, d) in enumerate(NOT_IN_MODEL))

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Model 1.3.2 feature checklist</title>
<style>
body{{font:16px/1.4 -apple-system,Segoe UI,Roboto,sans-serif;margin:0 auto;max-width:720px;padding:12px 14px 40px;color:#1d1d1f;background:#fff}}
h1{{font-size:1.3em;margin:.2em 0}}
h2{{font-size:1.05em;margin:1.1em 0 .3em;padding-bottom:3px;border-bottom:2px solid #ddd}}
.ct{{color:#777;font-weight:normal}}
ul{{list-style:none;padding:0;margin:0}}
li{{border-bottom:1px solid #eee}}
label{{display:flex;gap:10px;align-items:flex-start;padding:7px 2px;cursor:pointer}}
input{{width:22px;height:22px;flex:none;margin:0}}
input:checked+.t{{font-weight:600}}
.pp{{font-size:.72em;background:#e8f0fe;color:#1a4fa0;border-radius:4px;padding:1px 5px;white-space:nowrap}}
.h{{font-size:.72em;border-radius:4px;padding:1px 5px;white-space:nowrap}}
.h-pp{{background:#fdecea;color:#a12}} .h-yes{{background:#e6f4ea;color:#17652f}} .h-partial{{background:#fef3e0;color:#8a5300}}
.d{{font-size:.85em;color:#666;font-weight:normal}}
.note{{font-size:.9em;color:#444;background:#f6f6f6;border-radius:6px;padding:8px 10px;margin:8px 0}}
#bar{{position:sticky;top:0;background:#fff;padding:6px 0;border-bottom:1px solid #ddd;display:flex;justify-content:space-between;align-items:center;z-index:1}}
button{{font-size:.9em;padding:4px 10px;margin-left:6px}}
#copied{{font-size:.85em;color:#17652f}}
#copybox{{display:none;width:100%;height:10em;margin:6px 0;font:14px monospace}}
</style></head><body>
<h1>Model 1.3.2: the 96 features</h1>
<div id="bar"><span id="count">0 of 96 ticked</span><span><span id="copied"></span><button id="cp">Copy my ticks</button><button id="clr">Clear</button></span></div>
<textarea id="copybox" readonly></textarea>
<div class="note"><b>PP-only check (item 2):</b> none of the 96 is PP-only. All of them are
worked out from Equibase result charts, so all can be trained on 2023-25 history.
The <span class="pp">PP fill</span> tag marks 20 that are also filled in from the PP file
on race night, only for a horse we have no charts for (a shipper from another circuit).<br>
"Win %" lines are smoothed toward average when the sample is small. Ticks are saved on this
phone/browser only.</div>
{''.join(parts)}
<h2>Not among the 96 <span class="ct">({len(NOT_IN_MODEL)})</span></h2>
<div class="note"><span class="h h-yes">Yes</span> history in our 2023-25 charts &nbsp;
<span class="h h-partial">Partial</span> some history &nbsp;
<span class="h h-pp">PP only</span> PP files only (May 2026 on; Delta Downs from 10/10/2026), no 2023-25 history</div>
<ul>{extra_rows}</ul>
<p class="d">Source: dpv1.pkl (dpv1.3.2-5track-stretch, sha256 33bfb329...). Generated by
scripts_dpv1/tracking/make_feature_checklist.py. Read-only; no model change.</p>
<script>
const K='fc132:', bx=[...document.querySelectorAll('input[type=checkbox]')];
function upd(){{document.getElementById('count').textContent=
  bx.filter(b=>b.checked&&!b.dataset.k.match(/^x\\d/)).length+' of 96 ticked';}}
bx.forEach(b=>{{try{{b.checked=localStorage.getItem(K+b.dataset.k)==='1'}}catch(e){{}}
  b.addEventListener('change',()=>{{try{{localStorage.setItem(K+b.dataset.k,b.checked?'1':'0')}}catch(e){{}}upd();}});}});
document.getElementById('clr').onclick=()=>{{bx.forEach(b=>{{b.checked=false;try{{localStorage.removeItem(K+b.dataset.k)}}catch(e){{}}}});upd();}};
function ticks(){{return bx.filter(b=>b.checked).map(b=>b.dataset.n).join(String.fromCharCode(10));}}
function said(m){{const c=document.getElementById('copied');c.textContent=m;setTimeout(()=>c.textContent='',3000);}}
function fallback(t){{const ta=document.getElementById('copybox');ta.value=t;ta.style.display='block';ta.focus();ta.select();
  let ok=false;try{{ok=document.execCommand('copy')}}catch(e){{}}
  said(ok?'Copied':'Select all in the box and copy');}}
document.getElementById('cp').onclick=()=>{{const t=ticks();
  if(!t){{said('Nothing ticked');return;}}
  const n=t.split(String.fromCharCode(10)).length;
  if(navigator.clipboard&&window.isSecureContext){{navigator.clipboard.writeText(t).then(()=>said('Copied '+n),()=>fallback(t));}}
  else fallback(t);}};
upd();
</script></body></html>
"""


if __name__ == "__main__":
    page = build()
    for p in (OUT_MAIN, OUT_COPY):
        p.write_text(page, encoding="utf-8")
        print("wrote", p)
