"""프리뷰 명령줄 도구. 예: python3 -m prereview demo"""
import argparse
import json
import shutil
import sys

from . import checks, critique, mask, server, trial
from .store import ROOT, Problem, Workspace, read_json


def serve(ws, port):
    try:
        s = server.make_server(ws, port)
    except OSError as e:
        raise Problem(f"{port}번 포트를 열지 못했습니다. --port로 다른 번호를 지정하세요. ({e.strerror})") from e
    print(f"화면: http://127.0.0.1:{s.server_address[1]}  (작업 폴더: {ws.path})\n멈추려면 Ctrl+C를 누르세요.", flush=True)
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m prereview", description="프리뷰(PreReview) 하네스 도구")
    ap.add_argument("--workspace", help="작업 폴더 (기본: private/lab, 없으면 examples/lab)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, text in (("demo", "예시 연구실을 복사해 화면으로 연다"), ("serve", "작업 폴더를 화면으로 연다")):
        p = sub.add_parser(name, help=text)
        p.add_argument("--port", type=int, default=8765)
        if name == "demo":
            p.add_argument("--reset", action="store_true", help="저장한 내용을 지우고 처음 상태로 연다")
    for name, text in (("status", "초안마다 실행 상태를 보여 준다"), ("where", "작업 폴더 위치를 보여 준다"), ("validate", "파일 형식을 확인한다"), ("build", "예시 화면용 web/data.js를 만든다")):
        sub.add_parser(name, help=text)
    for name, text in (("context", "예보에 필요한 자료만 보여 준다"), ("approve", "점검 계획을 승인한다"), ("check", "인용과 숫자를 확인한다"), ("merge", "살아남은 예보만 남긴다"), ("score", "예보를 채점한다")):
        sub.add_parser(name, help=text).add_argument("draft")
    p = sub.add_parser("critique", help="Codex에 반박을 맡긴다")
    p.add_argument("draft")
    p.add_argument("--only", nargs="+", default=[], metavar="예보", help="고친 예보만 다시 판정한다")
    p = sub.add_parser("step", help="단계 상태를 적는다")
    p.add_argument("draft")
    p.add_argument("step")
    p.add_argument("status")
    p = sub.add_parser("search", help="OpenAlex에서 선행연구를 찾는다")
    p.add_argument("query")
    p = sub.add_parser("mask", help="미팅 기록에서 이름과 연구 주제를 가린다")
    p.add_argument("file")
    p.add_argument("--find", action="store_true", help="호칭이 붙은 이름을 찾아 가릴 목록에 넣고 가린다")
    p.add_argument("--add", nargs="+", default=[], metavar="이름", help="빠진 이름을 가릴 목록에 더하고 다시 가린다")
    p.add_argument("--topic", nargs="+", default=[], metavar="주제", help="다른 사람의 미공개 연구 주제를 가릴 목록에 더한다. 띄어쓰기가 있으면 따옴표로 묶는다")
    p.add_argument("--confirm", action="store_true", help="가린 결과를 직접 읽고 확인했을 때만 붙인다")
    p = sub.add_parser("trial", help="기준집을 쓴 예보와 쓰지 않은 예보의 성능을 견준다")
    t = p.add_subparsers(dest="act", required=True)
    q = t.add_parser("make", help="두 예보와 가린 판정지를 만든다")
    q.add_argument("draft")
    q.add_argument("--model", default=trial.MODEL)
    q = t.add_parser("judge", help="출처를 가린 예보를 사람이 판정한다")
    q.add_argument("draft")
    q.add_argument("--round", type=int, choices=(1, 2), default=1, help="두 번째 판정은 2")
    q = t.add_parser("score", help="적중률과 포착률을 계산한다")
    q.add_argument("drafts", nargs="+")
    q.add_argument("--round", type=int, choices=(1, 2), default=1)
    t.add_parser("diff", help="두 판정이 갈린 예보를 보여 준다").add_argument("draft")
    a = ap.parse_args(argv)

    if a.cmd == "search":
        return print(json.dumps(checks.search(a.query), ensure_ascii=False, indent=1))
    if a.cmd == "demo":
        work = ROOT / ".work" / "demo"
        if a.reset or not (work / "criteria.json").exists():
            shutil.rmtree(work, ignore_errors=True)
            shutil.copytree(ROOT / "examples" / "lab", work)
        return serve(Workspace(work), a.port)
    if a.cmd == "build":
        ws = Workspace(ROOT / "examples" / "lab")
        state = ws.state("demo")
        for d in state["drafts"]:   # 서버 없이도 끝까지 눌러 볼 수 있게 예시 결과를 함께 넣는다
            d["sample"] = read_json(ROOT / "examples" / "demo" / f"{d['id']}.json") or {
                "items": ws.items(d["id"]), "meeting": ws.load(d["id"], "meeting.sample")}
        (ROOT / "web" / "data.js").write_text(server.data_js(state), encoding="utf-8")
        return print("web/data.js를 만들었습니다.")

    ws = Workspace(a.workspace)
    if a.cmd == "serve":
        serve(ws, a.port)
    elif a.cmd == "status":
        for i in ws.draft_ids():
            r = ws.run(i)
            print(f"{i}\t{r['status']}\t" + " ".join(f"{s['id']}:{s['status']}" for s in r["steps"]))
    elif a.cmd == "where":
        print(ws.path)
    elif a.cmd == "validate":
        bad = ws.validate()
        print("\n".join(bad) if bad else "형식이 모두 맞습니다.")
        return 1 if bad else 0
    elif a.cmd == "approve":
        ws.approve(a.draft)
        print("계획을 승인했습니다.")
    elif a.cmd == "context":
        print(json.dumps(ws.context(a.draft), ensure_ascii=False, indent=1))
    elif a.cmd == "step":
        ws.step(a.draft, a.step, a.status)
        print(f"{a.step}: {a.status}")
    elif a.cmd == "check":
        print(json.dumps(checks.run_checks(ws, a.draft), ensure_ascii=False, indent=1))
    elif a.cmd == "critique":
        for x in critique.run(ws, a.draft, a.only):
            print(f"{x['id']} {x['verdict']}: {x['reason']}")
    elif a.cmd == "merge":
        n, total = checks.merge(ws, a.draft)
        print(f"예보 {total}개 중 {n}개를 남겼습니다.")
    elif a.cmd == "score":
        print(json.dumps(checks.score(ws, a.draft), ensure_ascii=False))
    elif a.cmd == "trial" and a.act == "make":
        n = trial.make(ws, a.draft, a.model)
        print("\n".join(f"{name}: {n[arm]}개" for arm, name in trial.ARMS) + "\n판정이 끝날 때까지 key.json과 forecasts.json을 열지 마세요.")
    elif a.cmd == "trial" and a.act == "judge":
        trial.ask_human(ws, a.draft, a.round)
        print("판정을 저장했습니다.")
    elif a.cmd == "trial" and a.act == "score":
        print(trial.table(trial.score(ws, a.drafts, a.round)))
    elif a.cmd == "trial" and a.act == "diff":
        rows = trial.disagreements(ws, a.draft)
        print("\n".join(f"{x['id']} {x['question']}: {x['first'] or '없음'} / {x['second'] or '없음'}" for x in rows) or "두 판정이 모두 같습니다.")
    elif a.cmd == "mask":
        if a.find or a.add:
            for k, v in mask.add_names(ws, a.file, a.add).items():
                print(f"가릴 이름: {k} → {v}")
        for k, v in mask.add_topics(ws, a.topic).items() if a.topic else ():
            print(f"가릴 주제: {k} → {v}")
        path, count, extra = mask.mask_file(ws, a.file, a.confirm)
        if a.confirm:
            print(f"확인한 기록으로 옮겼습니다: {path}")
        else:
            print("\n".join(f"{k}: {n}곳" for k, n in count.items()) or "바꾼 이름이 없습니다.")
            print(f"이메일·전화번호: {extra}곳\n{path}\n직접 읽고, 빠진 이름이 있으면 --add 이름, 없으면 --confirm을 붙여 다시 실행하세요.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Problem as e:
        sys.exit(f"오류: {e}")
