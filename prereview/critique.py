"""예보를 만든 모델과 다른 모델(Codex)에 반박을 맡긴다."""
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from .store import ROOT, Problem, now

VERDICTS = ("keep", "revise", "drop")
ROLE = ROOT / ".claude" / "skills" / "prereview" / "roles" / "critic.md"


def prompt(ws, draft_id, items):
    crit = {c["id"]: c["text"] for c in ws.criteria()}
    title, _ = ws.draft(draft_id)
    data = {"title": title, "sentences": ws.sentences(draft_id), "criteria": crit,
            "items": items}
    return ROLE.read_text(encoding="utf-8") + "\n\n# 입력\n\n```json\n" + json.dumps(data, ensure_ascii=False, indent=1) + "\n```\n"


def parse(text, ids):
    m = re.search(r"\{.*\}", text, re.S)
    try:
        items = json.loads(m.group(0))["items"] if m else None
        ok = {x["id"] for x in items} == set(ids) and all(x["verdict"] in VERDICTS and x.get("reason") for x in items)
    except (json.JSONDecodeError, KeyError, TypeError):
        ok = False
    if not ok:
        raise Problem("반박 결과의 형식이 맞지 않습니다. 다시 실행해 주세요.")
    return [{"id": x["id"], "verdict": x["verdict"], "reason": x["reason"]} for x in items]


def combine(old, new, ids):
    """고친 예보만 다시 판정했을 때 나머지 판정은 그대로 둔다."""
    verdicts = {x["id"]: x for x in old + new}
    return [verdicts[i] for i in ids if i in verdicts]


def judge(ws, draft_id, items, timeout=600):
    if not shutil.which("codex"):
        raise Problem("codex 명령이 없습니다. 스킬 안내에 따라 새 Claude 서브에이전트에 반박을 맡기세요.")
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "answer.md"
        p = subprocess.run(["codex", "exec", "--skip-git-repo-check", "--ephemeral", "-s", "read-only", "-C", tmp,
                            "-o", str(out), "-"], input=prompt(ws, draft_id, items), text=True, capture_output=True, timeout=timeout)
        if p.returncode or not out.exists():
            raise Problem(f"Codex 실행에 실패했습니다: {p.stderr.strip()[-300:]}")
        return parse(out.read_text(encoding="utf-8"), [x["id"] for x in items])


def run(ws, draft_id, only=(), timeout=600):
    ws.approved_run(draft_id)
    cand = ws.load(draft_id, "forecast.draft")
    if cand is None:
        raise Problem("forecast.draft.json이 없습니다.")
    ids = [x["id"] for x in cand["items"]]
    old = (ws.load(draft_id, "critique") or {"items": []})["items"] if only else []
    if only and (set(only) - set(ids) or set(ids) - set(only) - {x["id"] for x in old}):
        raise Problem("--only는 전체 반박을 한 번 끝낸 뒤, 고친 예보에만 쓸 수 있습니다.")
    items = combine(old, judge(ws, draft_id, [x for x in cand["items"] if not only or x["id"] in only], timeout), ids)
    ws.save(draft_id, "critique", {"by": "Codex", "at": now(), "items": items})
    return items
