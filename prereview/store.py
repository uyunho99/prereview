"""작업 폴더의 파일을 읽고 쓴다. 화면과 에이전트는 모두 이 파일들만 거쳐 이어진다."""
import datetime as dt
import json
import os
import re
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STEPS = [
    {"id": "match", "name": "기준집과 초안 문장 대조", "by": "Claude"},
    {"id": "refs", "name": "근거가 될 선행연구 검색", "by": "Claude, OpenAlex"},
    {"id": "check", "name": "인용과 숫자 확인", "by": "코드"},
    {"id": "critique", "name": "예보를 반박하고 약한 예보 제외", "by": "Codex"},
]
RUN_STATES = ("waiting", "approved", "running", "done")
STEP_STATES = ("waiting", "running", "done")
SCOPES = ("field", "lab")
ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,40}$")


class Problem(Exception):
    """사용자에게 그대로 보여 줄 수 있는 오류."""


def now():
    return dt.datetime.now().isoformat(timespec="minutes")


def default_workspace():
    if os.environ.get("PREREVIEW_WORKSPACE"):
        return Path(os.environ["PREREVIEW_WORKSPACE"]).resolve()
    private = ROOT / "private" / "lab"
    return private if private.exists() else ROOT / "examples" / "lab"


def read_json(path, default=None):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise Problem(f"{path.name}을 읽지 못했습니다: {e}") from e


def write_json(path, data):
    """쓰다가 멈춰도 파일이 깨지지 않게 임시 파일에 쓰고 바꾼다."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, path)


def parse_draft(text):
    """draft.md: `# 제목`, `## 소제목`, 나머지는 한 줄에 한 문장."""
    title, lines, no = "", [], 0
    for raw in text.splitlines():
        s = raw.strip()
        if not s:
            continue
        if s.startswith("## "):
            lines.append({"type": "heading", "text": s[3:].strip()})
        elif s.startswith("# "):
            title = s[2:].strip()
        else:
            no += 1
            lines.append({"type": "sentence", "no": no, "text": s})
    return title, lines


class Workspace:
    def __init__(self, path=None):
        self.path = Path(path).resolve() if path else default_workspace()
        if not (self.path / "criteria.json").exists():
            raise Problem(f"작업 폴더가 아닙니다: {self.path} (criteria.json이 없습니다)")

    # 기준집
    def criteria(self):
        return read_json(self.path / "criteria.json", {"criteria": []})["criteria"]

    def save_criteria(self, items):
        write_json(self.path / "criteria.json", {"criteria": items})

    # 초안
    def draft_ids(self):
        d = self.path / "drafts"
        return sorted(p.name for p in d.iterdir() if (p / "draft.md").exists()) if d.exists() else []

    def folder(self, draft_id):
        if not isinstance(draft_id, str) or not ID.match(draft_id) or draft_id not in self.draft_ids():
            raise Problem(f"초안을 찾지 못했습니다: {draft_id}")
        return self.path / "drafts" / draft_id

    def load(self, draft_id, name, default=None):
        return read_json(self.folder(draft_id) / f"{name}.json", default)

    def save(self, draft_id, name, data):
        write_json(self.folder(draft_id) / f"{name}.json", data)

    def draft(self, draft_id):
        return parse_draft((self.folder(draft_id) / "draft.md").read_text(encoding="utf-8"))

    def sentences(self, draft_id):
        return {x["no"]: x["text"] for x in self.draft(draft_id)[1] if x["type"] == "sentence"}

    def context(self, draft_id):
        """예보에 쓰는 자료. 미팅 결과나 예전 예보가 섞이면 채점이 무의미해지므로 여기 있는 것만 넘긴다."""
        return {"folder": str(self.folder(draft_id)), "title": self.draft(draft_id)[0],
                "sentences": self.sentences(draft_id),
                "criteria": [{"id": c["id"], "text": c["text"]} for c in self.criteria() if c["status"] == "active"]}

    # 실행 상태
    def run(self, draft_id):
        return self.load(draft_id, "run") or {
            "status": "waiting", "approved_at": None, "finished_at": None,
            "steps": [dict(s, status="waiting") for s in STEPS]}

    def approve(self, draft_id):
        run = self.run(draft_id)
        if run["status"] != "waiting":
            raise Problem("이미 승인한 계획입니다.")
        run.update(status="approved", approved_at=now())
        self.save(draft_id, "run", run)

    def approved_run(self, draft_id):
        run = self.run(draft_id)
        if run["status"] == "waiting":
            raise Problem("아직 승인하지 않은 계획입니다. 화면이나 `approve` 명령으로 먼저 승인하세요.")
        return run

    def step(self, draft_id, step_id, status):
        """사람이 계획을 승인하지 않았거나 앞 단계가 끝나지 않았으면 진행하지 않는다."""
        run = self.approved_run(draft_id)
        if status not in STEP_STATES:
            raise Problem(f"단계 상태는 {', '.join(STEP_STATES)} 중 하나여야 합니다.")
        ids = [s["id"] for s in run["steps"]]
        if step_id not in ids:
            raise Problem(f"단계는 {', '.join(ids)} 중 하나여야 합니다.")
        i = ids.index(step_id)
        if any(s["status"] != "done" for s in run["steps"][:i]):
            raise Problem("앞 단계가 끝나지 않았습니다.")
        run["steps"][i]["status"] = status
        if all(s["status"] == "done" for s in run["steps"]):
            if self.load(draft_id, "forecast") is None:
                raise Problem("forecast.json이 없습니다. `merge`를 먼저 실행하세요.")
            run.update(status="done", finished_at=now())
        else:
            run["status"] = "running"
        self.save(draft_id, "run", run)

    # 화면과 에이전트가 함께 보는 상태
    def items(self, draft_id):
        decisions = self.load(draft_id, "decisions", {})
        out = [dict(x, kind="comment") for x in (self.load(draft_id, "forecast") or {"items": []})["items"]]
        for n in (self.load(draft_id, "checks") or {}).get("numbers", []):
            if n["status"] == "mismatch":
                out.append({"id": n["id"], "kind": "number", "line": n["line"], "criterion": None,
                            "question": f"{n['name']}: 초안과 결과 파일이 다릅니다",
                            "reason": f"초안에는 {n['draft']}, 결과 파일에는 {n['value']}으로 되어 있습니다.",
                            "fix": n["fix"], "ref": None})
        for x in out:
            x["decision"] = decisions.get(x["id"])
        return sorted(out, key=lambda x: (x["line"], x["id"]))

    def state(self, mode):
        info = read_json(self.path / "workspace.json", {})
        drafts = []
        for i in self.draft_ids():
            title, lines = self.draft(i)
            run, meeting = self.run(i), self.load(i, "meeting")
            drafts.append({
                "id": i, "title": title, "lines": lines, "run": run,
                "updated": (self.load(i, "meta") or {}).get("updated"),
                "items": self.items(i) if run["status"] == "done" else [],
                "meeting": meeting, "has_sample": (self.folder(i) / "meeting.sample.json").exists()})
        return {"schema": 1, "mode": mode, "workspace": info.get("name", self.path.name),
                "fictional": bool(info.get("fictional")), "criteria": self.criteria(), "drafts": drafts}

    # 사람이 정하는 일
    def decide(self, draft_id, item_id, action, text=None):
        if item_id not in {x["id"] for x in self.items(draft_id)}:
            raise Problem("지적을 찾지 못했습니다.")
        d = self.load(draft_id, "decisions", {})
        if action is None:
            d.pop(item_id, None)
        elif action == "kept":
            d[item_id] = {"action": "kept", "at": now()}
        elif action == "fixed":
            text = " ".join((text or "").split())
            if not text:
                raise Problem("고칠 문장을 적어 주세요.")
            d[item_id] = {"action": "fixed", "text": text[:2000], "at": now()}
        else:
            raise Problem("결정은 fixed, kept, null 중 하나여야 합니다.")
        self.save(draft_id, "decisions", d)

    def load_sample_meeting(self, draft_id):
        sample = self.load(draft_id, "meeting.sample")
        if sample is None:
            raise Problem("예시 미팅 기록이 없습니다.")
        if self.load(draft_id, "meeting") is not None:
            raise Problem("이미 미팅 기록이 있습니다.")
        self.save(draft_id, "meeting", sample)

    def outcome(self, draft_id, item_id, hit):
        m = self.load(draft_id, "meeting")
        if m is None:
            raise Problem("미팅 기록이 없습니다.")
        if item_id not in {x["id"] for x in self.items(draft_id) if x["kind"] == "comment"}:
            raise Problem("지적을 찾지 못했습니다.")
        m["outcomes"].setdefault(item_id, {"said": None})["hit"] = bool(hit)
        self.save(draft_id, "meeting", m)

    def add_criterion(self, draft_id, missed_id):
        m = self.load(draft_id, "meeting") or {"missed": []}
        found = next((x for x in m["missed"] if x["id"] == missed_id), None)
        if found is None or found.get("added"):
            raise Problem("추가할 지적을 찾지 못했습니다.")
        items = self.criteria()
        if any(c["text"] == found["criterion"] for c in items):
            raise Problem("이미 있는 기준입니다.")
        n = max([int(c["id"][1:]) for c in items if re.match(r"^c\d+$", c["id"])] or [0]) + 1
        items.append({"id": f"c{n}", "text": found["criterion"], "scope": "lab", "people": 1, "status": "pending"})
        self.save_criteria(items)
        found["added"] = True
        self.save(draft_id, "meeting", m)

    def confirm_criterion(self, criterion_id, scope):
        items = self.criteria()
        c = next((c for c in items if c["id"] == criterion_id), None)
        if c is None:
            raise Problem("기준을 찾지 못했습니다.")
        if scope not in SCOPES:
            raise Problem("구분은 field(학계 공통)나 lab(우리 연구실)이어야 합니다.")
        c.update(status="active", scope=scope)
        self.save_criteria(items)

    def reject_criterion(self, criterion_id):
        """확정하기 전의 후보만 버릴 수 있다."""
        items = self.criteria()
        if not any(c["id"] == criterion_id and c["status"] == "pending" for c in items):
            raise Problem("확정 전인 기준만 버릴 수 있습니다.")
        text = next(c["text"] for c in items if c["id"] == criterion_id)
        self.save_criteria([c for c in items if c["id"] != criterion_id])
        for i in self.draft_ids():   # 마음을 바꿔 다시 추가할 수 있게 되돌린다
            m = self.load(i, "meeting")
            if m and any(x.get("added") and x["criterion"] == text for x in m["missed"]):
                for x in m["missed"]:
                    if x["criterion"] == text:
                        x["added"] = False
                self.save(i, "meeting", m)

    # 형식 확인
    def validate(self):
        bad, ids = [], set()
        for c in self.criteria():
            if set(c) != {"id", "text", "scope", "people", "status"} or c["scope"] not in SCOPES \
                    or c["status"] not in ("active", "pending") or c["id"] in ids:
                bad.append(f"criteria.json {c.get('id')}: 형식이 맞지 않습니다")
            ids.add(c.get("id"))
        for i in self.draft_ids():
            sentences = self.sentences(i)
            for name in ("forecast.draft", "forecast"):
                seen = set()
                for x in (self.load(i, name) or {"items": []})["items"]:
                    where = f"{i}/{name}.json {x.get('id')}"
                    for k in ("id", "line", "criterion", "question", "fix"):
                        if not x.get(k) and not (k == "fix" and name == "forecast" and x.get(k) == ""):
                            bad.append(f"{where}: {k}가 비었습니다")
                    if x.get("id") in seen:
                        bad.append(f"{where}: id가 겹칩니다")
                    seen.add(x.get("id"))
                    if x.get("line") not in sentences:
                        bad.append(f"{where}: 초안에 {x.get('line')}번 문장이 없습니다")
                    if x.get("criterion") not in ids:
                        bad.append(f"{where}: 기준집에 없는 기준입니다")
                    ref = x.get("ref")
                    if ref and not all(ref.get(k) for k in ("text", "cite", "title", "doi")):
                        bad.append(f"{where}: 선행연구에 text, cite, title, doi가 모두 있어야 합니다")
            known = {x["id"] for x in (self.load(i, "forecast") or {"items": []})["items"]}
            for k in (self.load(i, "meeting") or {"outcomes": {}})["outcomes"]:
                if k not in known:
                    bad.append(f"{i}/meeting.json: 예보에 없는 지적 {k}")
        return bad
