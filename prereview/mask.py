"""미팅 기록을 AI에 넣기 전에 이름과 연구 주제를 가린다. 이 과정은 모두 내 컴퓨터에서 끝난다."""
import re

from .store import Problem, read_json

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"(?<!\d)(?:\+?82[-. ]?\(?0?\)?|0)1\d[-. )]*\d{3,4}[-. ]*\d{4}(?!\d)")


def mask_text(text, names):
    """긴 이름부터 바꾼다. 「박도현」을 「도현」보다 먼저 바꿔야 성이 남지 않는다."""
    count = {}
    for k in sorted(names, key=len, reverse=True):
        n = text.count(k)
        if n:
            text = text.replace(k, names[k])
            count[k] = n
    text, e = EMAIL.subn("[이메일]", text)
    text, p = PHONE.subn("[전화번호]", text)
    return text, count, e + p


def mask_file(ws, name, confirm=False):
    if not re.match(r"^[\w가-힣-]+\.txt$", name):
        raise Problem("파일 이름은 raw 폴더 안의 .txt 이름만 쓸 수 있습니다.")
    base = ws.path / "meetings"
    pending, done = base / "pending" / name, base / "masked" / name
    if confirm:
        if not pending.exists():
            raise Problem("확인할 파일이 없습니다. `mask`를 먼저 실행하세요.")
        done.parent.mkdir(parents=True, exist_ok=True)
        pending.replace(done)
        return done, {}, 0
    raw = base / "raw" / name
    if not raw.exists():
        raise Problem(f"미팅 기록이 없습니다: {raw}")
    names = read_json(base / "names.json", {})
    if not names:
        raise Problem("meetings/names.json에 가릴 이름과 연구 주제를 먼저 적어 주세요.")
    text, count, extra = mask_text(raw.read_text(encoding="utf-8"), names)
    pending.parent.mkdir(parents=True, exist_ok=True)
    pending.write_text(text, encoding="utf-8")
    return pending, count, extra
