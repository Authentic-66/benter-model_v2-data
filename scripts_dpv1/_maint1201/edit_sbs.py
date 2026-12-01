import csv, json
from datetime import datetime, timezone
p='incremental_side_by_side.py'; raw=open(p,encoding='utf-8',newline='').read(); nl='\r\n' if '\r\n' in raw else '\n'; s=raw.replace('\r\n','\n')
def sub(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a); s=s.replace(a,b)
sub('''        if "DIFF" in res:
            n = 0
''','''        if "DIFF" in res or "reset" in res:
            n = 0
''')
sub('''    """Clean incremental nights in a row (module docstring)."""
''','''    """Clean incremental nights in a row (module docstring). A ``reset`` row
    (a live input change; not a run) restarts the count at 0."""
''')
sub('''    last = rows[-1]
    print(f"{len(rows)} runs;''','''    rows = [r for r in rows if r["result"] != "reset"]
    last = rows[-1]
    print(f"{len(rows)} runs;''')
sub('''logged but neither count nor reset (unless they differ).''','''logged but neither count nor reset (unless they differ). A row with result
``reset`` is not a run: it records a live input change that restarts the count.''')
open(p,'w',encoding='utf-8',newline='').write(s.replace('\n',nl))
import incremental_side_by_side as m
before=m.streak(m.read_log())
m.append_row(dict(run_at=datetime.now(timezone.utc).isoformat(timespec='seconds'),night='2026-12-01',track='DED',step='note',side_mode='',reason='live maintenance release 2026-12-01 (PP speed reader fix + reload of 88 PP cards); restart at 0 from the next card (Doug)',result='reset',streak=0))
print('streak',before,'->',m.streak(m.read_log())); m.status()
