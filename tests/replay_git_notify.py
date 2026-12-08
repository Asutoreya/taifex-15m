"""用 git 歷史上真正由 intraday-loop 寫出的 data/intraday.json（含盤中未走完K的格式）回放 notify.evaluate。
用法：python tests/replay_git_notify.py"""
import json, os, subprocess, sys
from datetime import datetime, timedelta, timezone
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import notify

def git(*a):
    return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True, check=True).stdout

shas = [ln.split() for ln in git("log", "--reverse", "--format=%h %at", "--", "data/intraday.json").splitlines()]
scores, state, shown, nfire, nrun = notify.load_scores(), {}, 0, 0, 0
for sha, at in shas:
    try:
        snap = json.loads(git("show", f"{sha}:data/intraday.json"))
    except Exception:
        continue
    try:
        nq = json.loads(git("show", f"{sha}:data/nq.json"))
    except Exception:
        nq = None
    now = datetime.fromtimestamp(int(at), timezone.utc).replace(tzinfo=None) + timedelta(hours=8)
    r = notify.evaluate(snap, nq, None, now, scores, state)
    nrun += 1
    if r["fire"]:
        nfire += 1
        state = notify.apply_state(state, r["fire"], now, False)
        if shown < 3:
            shown += 1
            print(f"[{now:%m-%d %H:%M}] {r['fire']['title']}\n{r['fire']['message']}\n")
print(f"git 版本 {nrun} 個（{shas[0][0]}…{shas[-1][0]}），會通知 {nfire} 則")
