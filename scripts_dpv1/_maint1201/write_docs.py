"""One-off: PHASE_6E entry, runbook standing rule, 6D approval note (12/01). Run once from scripts_dpv1."""


def rw(p, f):
    s = open(p, 'rb').read().decode('utf-8')
    crlf = '\r\n' in s
    s = f(s.replace('\r\n', '\n'))
    open(p, 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8'))


def once(s, a, b):
    assert s.count(a) == 1, a
    return s.replace(a, b)


ENTRY = open('_maint1201/phase_6e_entry.md', encoding='utf-8').read()
RULE = '''## Standing rule: scripts that write to the live DB (Doug, 2026-12-01)

Any script that writes to the live DB is proven on a scratch copy first,
before it touches live. The proof includes a **dry run that leaves the
file's sha256 unchanged** (and, for a one-transaction script, a deliberately
failed run that also leaves it unchanged). A printed "rolled back" is not
proof: compare the hash before and after. Why: PHASE_6E, "Live maintenance
release 2026-12-01" (a dry run committed 87 of 88 cards, because
`load_pp_card.stage_pp_entries` commits any open transaction). Scripts that
need an unchanged hash after a rollback also set `pragma cache_spill=off`.

'''
rw('PHASE_6E_LOGGING.md', lambda s: s.rstrip('\n') + '\n\n' + ENTRY)
rw('PHASE_6D_ROADMAP.md', lambda s: once(s, '(proposed wording, shown to Doug)', '(approved by Doug as written)'))
rw('../RUNBOOK_card_night.md', lambda s: once(s, '## If a check fails\n', RULE + '## If a check fails\n'))
