"""미팅 기록을 AI에 넣기 전에 이름과 연구 주제를 가린다. 이 과정은 모두 내 컴퓨터에서 끝난다."""
import re

from .store import Problem, read_json, write_json

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"(?<!\d)(?:\+?82[-. ]?\(?0?\)?|0)1\d[-. )]*\d{3,4}[-. ]*\d{4}(?!\d)")


SURNAMES = "김이박최정강조윤장임한오서신권황안송류유전홍고문양손배백허남심노하곽성차주우구민진지엄채원천방공현함변염여추도소석선설마길연위표명기반왕금옥육인맹제모탁국어은편용"
ROLE = "교수|박사|대표|연구원|선생|책임|선임|수석|이사|팀장|실장|부장|과장|차장|대리|조교|학생|매니저|전무|상무|본부장|원장|센터장|사장|회장"
TITLED = re.compile(rf"(?<![가-힣])([가-힣]{{2,4}}?)\s?(?:(?:{ROLE})(?:님|께서|이|가|은|는|한테|께|의|,|\s|$)|님|씨(?![가-힣]))")
SPEAKER = re.compile(r"^\s*(?:\[?[\d:.\s-]*\]?\s*)?([가-힣]{2,4}|[A-Z][a-z]+(?: [A-Z][a-z]+)+)\s*(?:[:：]|\(?\d{1,2}:\d{2})", re.M)
# 이름 자리에 자주 오지만 이름이 아닌 말
NOT_NAME = set(ROLE.split("|")) | set("고객 손님 지도 담당 여러분 부모 선배 후배 형 누나 아드 따 저희 우리 다른 모든 어떤 해당 그 이 저 전체 대학원 박사과정 석사 초등 중학 고등 대학 화자 참석자 질문 답변 예시 결과 가설 연구 문장 제목 날짜 시간 장소 주제 내용 발표 토론 회의 미팅 정리 요약 메모 그리고 근데 그래서 일단 아까 지금 이제 이번 지난 다음 주임 공동 책임 외부 내부 그쪽 거기 여기 남 사용자 응답자 참여자 사람".split())


def find_names(text):
    """호칭이나 말한 사람 표시로 이름을 찾는다. 호칭 없이 부른 이름은 놓칠 수 있어 사람이 읽고 확인해야 한다."""
    found = {}
    for pat in (TITLED, SPEAKER):
        for m in pat.finditer(text):
            n = m.group(1)
            if n not in NOT_NAME:
                found[n] = found.get(n, 0) + 1
    return found


def label_names(new, names):
    """성과 이름을 함께 부른 것과 이름만 부른 것은 같은 사람으로 본다. 이미 정한 표시는 바꾸지 않는다."""
    names = dict(names)
    given = lambda n: n[1:] if len(n) == 3 and n[0] in SURNAMES else n
    used = [int(m.group(1)) for v in names.values() for m in [re.match(r"^사람 (\d+)$", v)] if m]
    last = max(used or [0])
    for n in sorted(new, key=lambda n: (-len(n), n)):
        if n in names:
            continue
        label = next((v for k, v in names.items() if given(k) == given(n) and (len(k) != len(n) or k == n)), None)
        if label is None:
            last += 1
            label = f"사람 {last}"
        names[n] = label
        if given(n) != n:
            names.setdefault(given(n), label)
    return names


def add_names(ws, name, extra=()):
    """기록에서 찾은 이름과 사람이 더 적은 이름을 names.json에 넣는다. 모두 내 컴퓨터에서 끝난다."""
    path = ws.path / "meetings" / "names.json"
    old = read_json(path, {})
    found = {} if extra else find_names(raw_text(ws, name))
    names = label_names(list(extra) or list(found), old)
    write_json(path, names)
    return {k: v for k, v in names.items() if k not in old}


def add_topics(ws, topics):
    """다른 사람의 미공개 연구 주제를 이름과 나눠 「[연구 주제 1]」로 표시한다."""
    path = ws.path / "meetings" / "names.json"
    names = read_json(path, {})
    used = [int(m.group(1)) for v in names.values() for m in [re.match(r"^\[연구 주제 (\d+)\]$", v)] if m]
    new = {}
    for t in topics:
        if t.strip() and t not in names and t not in new:
            new[t] = f"[연구 주제 {max(used or [0]) + len(new) + 1}]"
    write_json(path, {**names, **new})
    return new


def raw_text(ws, name):
    if not re.match(r"^[\w가-힣-]+\.txt$", name):
        raise Problem("파일 이름은 raw 폴더 안의 .txt 이름만 쓸 수 있습니다.")
    raw = ws.path / "meetings" / "raw" / name
    if not raw.exists():
        raise Problem(f"미팅 기록이 없습니다: {raw}")
    return raw.read_text(encoding="utf-8")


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
    source = raw_text(ws, name)
    names = read_json(base / "names.json", {})
    if not names:
        raise Problem("가릴 이름이 없습니다. `mask 파일 --find`로 이름을 찾거나 `--add`로 적어 주세요.")
    text, count, extra = mask_text(source, names)
    pending.parent.mkdir(parents=True, exist_ok=True)
    pending.write_text(text, encoding="utf-8")
    return pending, count, extra
