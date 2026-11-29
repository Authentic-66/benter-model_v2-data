"""Build the 2026-11-29 resume job files (no network). Writes batches/resume_20261129_test.csv (10)
and batches/resume_20261129_day1.csv (490), plus the full priority list to scratch."""
import csv, glob, json, os, sys
from collections import Counter, defaultdict
from datetime import date, timedelta
sys.stdout.reconfigure(encoding='utf-8')
R = r"D:\Benter Model_v2 Data\benter-model_v2-data"; CA = R + r"\scripts_dpv1\tracking\chart_archive"
S = os.path.dirname(os.path.abspath(__file__))
inv = json.load(open(S + r"\inv_all.json"))
disk = {(r['track'], r['date']) for r in inv if not r['bad'] and r['pdf']}
st = json.load(open(S + r"\status.json")); last = {tuple(k.split('|')): v for k, v in st['last'].items()}
kg = {(r['track'], r['date']) for r in csv.DictReader(open(CA + r"\known_gaps.csv", encoding='utf-8'))}
tr = {r['track_code']: r for r in csv.DictReader(open(CA + r"\tracks.csv", encoding='utf-8'))}
lr = json.load(open(CA + r"\build\inputs\lastrace.json"))
lines = Counter(dict(lr['all_lines']))
xml = json.load(open(CA + r"\build\inputs\xml2023.json"))
tb = defaultdict(set)
for x in xml:
    if x['breeds'].get('TB'): tb[x['code']].add(date.fromisoformat(x['date']))
def asked(k): return k in disk or last.get(k) in ('ok', 'none') or k in kg
# existing jobs, in file order, with their folder/country
jobs = {}
for f in sorted(glob.glob(CA + r"\batches\*.csv")):
    b = os.path.basename(f)
    if b in ('batch_index.csv',) or b.startswith('dropped_') or b.startswith('resume_'): continue
    for r in csv.DictReader(open(f, encoding='utf-8')):
        k = (r['track'], r['date'])
        if k not in jobs: jobs[k] = dict(track=r['track'], country=r['country'], folder=r['folder'], date=r['date'], src=b)
rem = {k: v for k, v in jobs.items() if not asked(k)}
# a. the 10 feeders: open jobs + 2026-11-15..11-28 by the 2023 window rule, cut to weekdays raced Oct-Nov 2026
F10 = ['RP', 'PRM', 'LS', 'OP', 'CBY', 'HOU', 'ARP', 'CD', 'GIL', 'IND']
def win(code, d0, d1):
    days = sorted(tb[code]); wd = {d.weekday() for d in days}; near = {d + timedelta(days=k) for d in days for k in range(-14, 15)}
    out = []; d = d0
    while d <= d1:
        if d.weekday() in wd and d.replace(year=2023) in near: out.append(d)
        d += timedelta(days=1)
    return out
A = []; notes = {}
for c in F10:
    wd26 = {date.fromisoformat(d).weekday() for t, d in disk if t == c and '2026-10-01' <= d <= '2026-11-14'}
    new = [d for d in win(c, date(2026, 11, 15), date(2026, 11, 28)) if d.weekday() in wd26 and not asked((c, d.isoformat()))]
    old = sorted(v for k, v in rem.items() if k[0] == c)
    A += [dict(track=v['track'], country=v['country'], folder=v['folder'], date=v['date'], why=f"open job ({v['src']})") for v in sorted(old, key=lambda v: v['date'])]
    A += [dict(track=c, country='usa', folder=tr[c]['folder'], date=d.isoformat(), why='after plan END 11/14; 2023 window, weekdays raced Oct-Nov 2026') for d in new]
    notes[c] = (len(old), len(new), sorted('MonTueWedThuFriSatSun'[i*3:i*3+3] for i in wd26))
# b. DED: PP-known race date never asked
B = [dict(track='DED', country='usa', folder=tr['DED']['folder'], date=d, why='PP running-line date, not on disk, never asked')
     for t, d in sorted({tuple(p) for p in lr['pairs']}) if t == 'DED' and not asked((t, d))]
B += [dict(track=v['track'], country=v['country'], folder=v['folder'], date=v['date'], why=f"open job ({v['src']})") for k, v in sorted(rem.items()) if k[0] == 'DED']
# c. everything else: last-race shippers, then all DED PP lines, then the plan's rank; oldest date first in a track
done = {(x['track'], x['date']) for x in A + B}
rest = [v for k, v in rem.items() if k not in done]
def key(v):
    t = tr.get(v['track'], {}); grp = t.get('priority_group', 'c'); rk = int(t.get('priority_rank') or 999)
    if v['track'] == 'FP': t = tr.get('FAN', {}); rk = int(t.get('priority_rank') or 999)   # FP = Fairmount after the FAN->FP rename
    return (-int(t.get('ded_pp_last_race_count') or 0), -lines[v['track']] - (lines['FPK'] if v['track'] in ('FP', 'FAN') else 0), grp, rk, v['track'], v['date'])
rest.sort(key=key)
C = [dict(track=v['track'], country=v['country'], folder=v['folder'], date=v['date'], why=f"open job ({v['src']})") for v in rest]
ALL = [dict(x, group='a') for x in A] + [dict(x, group='b') for x in B] + [dict(x, group='c') for x in C]
assert len({(x['track'], x['date']) for x in ALL}) == len(ALL)
with open(S + r"\priority_all.csv", 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['n', 'group', 'track', 'country', 'folder', 'date', 'why']); w.writeheader()
    for i, x in enumerate(ALL, 1): w.writerow(dict(n=i, **x))
def write(name, rows):
    with open(CA + r"\batches\\" + name, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n'); w.writerow(['track', 'country', 'folder', 'date'])
        for x in rows: w.writerow([x['track'], x['country'], x['folder'], x['date']])
write('resume_20261129_test.csv', ALL[:10]); write('resume_20261129_day1.csv', ALL[10:500])
print('feeders (open jobs, new dates, weekdays raced Oct-Nov 2026):', notes)
print('a', len(A), 'b', len(B), 'c', len(C), 'total', len(ALL))
print('test:', [(x['track'], x['date']) for x in ALL[:10]])
d1 = ALL[10:500]; print('day1 by track:', list(Counter(x['track'] for x in d1).items()))
print('day1 last row:', d1[-1]['track'], d1[-1]['date'])
order = []; [order.append(x['track']) for x in C if x['track'] not in order]
print('group c track order:', ' '.join(f"{t}({lines[t]})" for t in order))
print('remaining after today by year:', dict(sorted(Counter(x['date'][:4] for x in ALL[500:]).items())), len(ALL) - 500)
