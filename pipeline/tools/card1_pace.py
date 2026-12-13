r"""Card-1 heat pacing (JAY-168, 12 Dec 2026): keep a card-1 job under the owner's 100 C stop while card 0 trains.
Suspends the job's process tree when GPU-Z Memory Temperature >= --hot and resumes it at <= --cool. No driver or system
setting is changed. card1_guard.py (100 C kill, owner card 348f6007) must run as well; this does not replace it.
A missing temperature reading counts as hot. The tree is always resumed on exit. Ends with the job, or kills it at --until.
    D:\studio_media\envs\comfy\python.exe -I card1_pace.py <pid> <log.jsonl> [--hot 90] [--cool 82] [--until HH:MM]"""
import argparse, datetime, json, os, sys, time
import psutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gpuz_read import open_map, snap  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument('pid', type=int); ap.add_argument('log')
ap.add_argument('--hot', type=float, default=90.0); ap.add_argument('--cool', type=float, default=82.0)
ap.add_argument('--until', default=''); a = ap.parse_args()
end = None
if a.until:
    n = datetime.datetime.now(); hh, mm = map(int, a.until.split(':'))
    end = n.replace(hour=hh, minute=mm, second=0)
    if end < n:
        end += datetime.timedelta(days=1)
root = psutil.Process(a.pid)


def tree(op):
    for p in [root] + root.children(recursive=True):
        try:
            getattr(p, op)()
        except psutil.NoSuchProcess:
            pass


m = open_map(60); frozen = False; run = held = 0; peak = 0.0; last = time.time()
with open(a.log, 'a', encoding='utf-8') as f:
    def w(**k):
        f.write(json.dumps({'ts': time.strftime('%Y-%m-%d %H:%M:%S'), **k}) + '\n'); f.flush()
    try:
        if 'ASUS' not in str(snap(m)[0].get('Subvendor', '')):
            w(kind='STOP', why='GPU-Z is not on the ASUS card'); root.kill(); sys.exit(2)
        w(kind='start', pid=a.pid, hot=a.hot, cool=a.cool, until=a.until)
        while root.is_running():
            _, s = snap(m)
            t = next((v for k, v in s.items() if k.startswith('Memory Temperature')), None)
            t = None if t is None or t != t else t
            now = time.time()
            if frozen: held += now - last
            else: run += now - last
            last = now; peak = max(peak, t or 0)
            if not frozen and (t is None or t >= a.hot):
                tree('suspend'); frozen = True; w(kind='hold', mem_c=t)
            elif frozen and t is not None and t <= a.cool:
                tree('resume'); frozen = False; w(kind='go', mem_c=t)
            if end and datetime.datetime.now() >= end:
                w(kind='STOP', why='time limit'); tree('kill'); break
            time.sleep(0.5)
    except psutil.NoSuchProcess:
        pass
    finally:
        if frozen:
            try: tree('resume')
            except psutil.NoSuchProcess: pass
        w(kind='end', peak=peak, run_s=round(run), held_s=round(held))
