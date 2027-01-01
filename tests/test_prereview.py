import contextlib
import http.client
import io
import json
import shutil
import tempfile
import threading
import unittest
from pathlib import Path

from prereview import checks, critique, mask, server, trial
from prereview.__main__ import main
from prereview.store import ROOT, Problem, Workspace, write_json

GOOD = {"message": {"title": ["Generative AI without guardrails can harm learning: Evidence from high school mathematics"]}}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        shutil.copytree(ROOT / "examples" / "lab", self.tmp / "lab")
        self.ws = Workspace(self.tmp / "lab")

    def tearDown(self):
        shutil.rmtree(self.tmp)


class Harness(Base):
    def test_examples_are_valid(self):
        self.assertEqual(self.ws.validate(), [])

    def test_run_needs_human_approval(self):
        with self.assertRaises(Problem):
            self.ws.step("ebook", "match", "running")
        self.ws.approve("ebook")
        self.ws.step("ebook", "match", "running")
        self.assertEqual(self.ws.run("ebook")["status"], "running")

    def test_every_agent_step_needs_approval(self):
        for f in (lambda: checks.run_checks(self.ws, "ebook"), lambda: checks.merge(self.ws, "ebook"),
                  lambda: critique.run(self.ws, "ebook")):
            with self.assertRaisesRegex(Problem, "승인하지 않은"):
                f()

    def test_context_holds_no_answers(self):
        self.ws.load_sample_meeting("chatbot")
        self.assertEqual(set(self.ws.context("chatbot")), {"folder", "title", "sentences", "criteria"})
        self.assertNotIn("근거가 뭐예요", json.dumps(self.ws.context("chatbot"), ensure_ascii=False))

    def test_steps_cannot_be_skipped(self):
        self.ws.approve("ebook")
        with self.assertRaises(Problem):
            self.ws.step("ebook", "critique", "running")

    def test_run_cannot_finish_without_forecast(self):
        self.ws.approve("ebook")
        for s in ("match", "refs", "check"):
            self.ws.step("ebook", s, "done")
        with self.assertRaises(Problem):
            self.ws.step("ebook", "critique", "done")
        self.assertEqual(self.ws.run("ebook")["status"], "running")

    def test_validate_reports_bad_forecast(self):
        self.ws.save("ebook", "forecast.draft", {"items": [
            {"id": "f1", "line": 99, "criterion": "c9", "question": "?", "fix": "x", "ref": None}]})
        text = "\n".join(self.ws.validate())
        self.assertIn("99번 문장", text)
        self.assertIn("기준집에 없는", text)

    def test_criterion_waits_for_confirmation(self):
        self.ws.load_sample_meeting("chatbot")
        self.ws.add_criterion("chatbot", "m1")
        self.assertEqual(self.ws.criteria()[-1]["status"], "pending")
        with self.assertRaises(Problem):
            self.ws.add_criterion("chatbot", "m1")
        self.ws.confirm_criterion("c5", "field")
        self.assertEqual(self.ws.criteria()[-1]["status"], "active")
        with self.assertRaises(Problem):
            self.ws.reject_criterion("c5")

    def test_pending_criterion_can_be_rejected_and_not_duplicated(self):
        self.ws.load_sample_meeting("chatbot")
        self.ws.add_criterion("chatbot", "m1")
        self.ws.reject_criterion("c5")
        self.assertEqual(len(self.ws.criteria()), 4)
        self.ws.add_criterion("chatbot", "m1")   # 버린 뒤 다시 추가할 수 있다
        self.ws.reject_criterion("c5")
        m = self.ws.load("chatbot", "meeting")
        m["missed"].append({"id": "m2", "text": "x", "criterion": self.ws.criteria()[0]["text"], "added": False})
        self.ws.save("chatbot", "meeting", m)
        with self.assertRaises(Problem):
            self.ws.add_criterion("chatbot", "m2")


class Checks(Base):
    def test_numbers(self):
        rows = checks.check_numbers({1: "학생 1,024명이 응답했다.", 2: "평균은 3.14점이다."}, [
            {"name": "응답자", "pattern": r"학생 ([\d,]+)명", "value": 1024},
            {"name": "평균", "pattern": r"평균은 ([\d.]+)점", "value": 3.268},
            {"name": "없음", "pattern": r"표준편차 ([\d.]+)", "value": 1}])
        self.assertEqual([r["status"] for r in rows], ["ok", "mismatch", "not_found"])
        self.assertEqual(rows[1]["fix"], "평균은 3.27점이다.")

    def test_refs(self):
        ref = {"doi": "10.1073/pnas.2422633122", "title": GOOD["message"]["title"][0]}
        self.assertEqual(checks.check_ref(ref, lambda u: GOOD)["status"], "verified")
        self.assertEqual(checks.check_ref(dict(ref, title="A different paper"), lambda u: GOOD)["status"], "title_mismatch")

    def test_merge_drops_rejected_items_and_unverified_refs(self):
        checks.run_checks(self.ws, "chatbot", lambda u: {"message": {"title": ["전혀 다른 논문"]}})
        c = self.ws.load("chatbot", "critique")
        c["items"][1]["verdict"] = "drop"
        self.ws.save("chatbot", "critique", c)
        self.assertEqual(checks.merge(self.ws, "chatbot"), (3, 4))
        items = self.ws.load("chatbot", "forecast")["items"]
        self.assertEqual([x["id"] for x in items], ["f1", "f3", "f4"])
        self.assertIsNone(items[0]["ref"])

    def test_right_comment_survives_a_bad_fix(self):
        c = self.ws.load("chatbot", "critique")
        c["items"][1]["verdict"] = "revise"
        self.ws.save("chatbot", "critique", c)
        self.assertEqual(checks.merge(self.ws, "chatbot"), (4, 4))
        self.assertEqual(self.ws.load("chatbot", "forecast")["items"][1]["fix"], "")
        self.assertEqual(self.ws.validate(), [])

    def test_merge_needs_every_verdict(self):
        c = self.ws.load("chatbot", "critique")
        c["items"].pop()
        self.ws.save("chatbot", "critique", c)
        with self.assertRaises(Problem):
            checks.merge(self.ws, "chatbot")

    def test_score(self):
        self.ws.load_sample_meeting("chatbot")
        r = checks.score(self.ws, "chatbot")
        self.assertEqual((r["precision"], r["recall"]), (0.75, 0.75))
        self.ws.outcome("chatbot", "f1", False)
        r = checks.score(self.ws, "chatbot")
        self.assertEqual((r["precision"], r["recall"]), (0.5, 0.667))

    def test_critique_answer_must_cover_all_items(self):
        ok = '결과입니다.\n{"items":[{"id":"f1","verdict":"keep","reason":"맞음"}]}'
        self.assertEqual(critique.parse(ok, ["f1"])[0]["verdict"], "keep")
        for bad in ("없음", '{"items":[]}', '{"items":[{"id":"f1","verdict":"maybe","reason":"x"}]}'):
            with self.assertRaises(Problem):
                critique.parse(bad, ["f1"])


    def test_second_round_keeps_other_verdicts(self):
        old = [{"id": "f1", "verdict": "drop"}, {"id": "f2", "verdict": "keep"}]
        self.assertEqual([x["verdict"] for x in critique.combine(old, [{"id": "f1", "verdict": "keep"}], ["f1", "f2"])], ["keep", "keep"])
        with self.assertRaisesRegex(Problem, "--only"):
            c = self.ws.load("chatbot", "critique")
            self.ws.save("chatbot", "critique", {"items": c["items"][:1]})
            critique.run(self.ws, "chatbot", ["f1"])


class Trial(Base):
    CRIT = [{"id": "f1", "line": 2, "criterion": "c1", "question": "왜 이어지나요?", "fix": "x", "ref": None},
            {"id": "f2", "line": 3, "criterion": "c2", "question": "비교 대상은요?", "fix": "x", "ref": None}]
    BASE = [{"id": "f1", "line": 2, "question": "근거가 있나요?", "fix": "x", "ref": None},
            {"id": "f2", "line": 2, "question": "이유가 뭔가요?", "fix": "x", "ref": None},
            {"id": "f3", "line": 6, "question": "시사점은요?", "fix": "x", "ref": None}]

    def make(self):
        self.seen = []

        def ask(text, model):
            self.seen.append(text)
            return json.dumps({"items": self.BASE if "기준선 예보" in text else self.CRIT}, ensure_ascii=False), [model]
        judge = lambda ws, d, items: [{"id": "f1", "verdict": "revise", "reason": "r"}, {"id": "f2", "verdict": "drop", "reason": "r"}]
        return trial.make(self.ws, "chatbot", ask=ask, judge=judge, seed=1)

    def judge(self, no, pick):
        d = self.ws.folder("chatbot") / "trial"
        write_json(d / "received.json", {"items": [{"id": "g1", "text": "근거를 물음"}, {"id": "g2", "text": "표본을 물음"}]})
        trial.save_judgement(self.ws, "chatbot", no, {x: pick(k) for x, k in trial.load(self.ws, "chatbot", "key").items()})

    def test_only_criteria_differ_between_prompts(self):
        self.make()
        withc, without = self.seen
        for c in self.ws.criteria():
            self.assertIn(c["text"], withc)
            self.assertNotIn(c["text"], without)
        self.assertNotIn("기준집", without)
        role = lambda n: [l for l in (trial.ROLES / n).read_text(encoding="utf-8").splitlines() if l.startswith("- ")]
        self.assertEqual(role("forecaster.md")[1:], role("baseline.md")[1:])

    def test_sheet_hides_source_and_cannot_be_redrawn(self):
        self.assertEqual(self.make(), {"criteria": 2, "final": 1, "baseline": 3})
        for x in trial.load(self.ws, "chatbot", "sheet")["items"]:
            self.assertEqual(set(x), {"id", "line", "sentence", "question"})
        with self.assertRaisesRegex(Problem, "덮어쓰지"):
            self.make()

    def test_needs_approval(self):
        with self.assertRaisesRegex(Problem, "승인하지 않은"):
            trial.make(self.ws, "ebook", ask=None)

    def test_score_counts_repeated_hits_once_for_recall(self):
        self.make()
        self.judge(1, lambda k: "g1" if (k["arm"], k["id"]) in (("criteria", "f1"), ("baseline", "f1"), ("baseline", "f2")) else None)
        r = trial.score(self.ws, ["chatbot"])
        self.assertEqual((r["criteria"]["precision"], r["criteria"]["recall"]), (0.5, 0.5))
        self.assertEqual((r["final"]["precision"], r["final"]["recall"]), (1.0, 0.5))
        self.assertEqual((r["baseline"]["precision"], r["baseline"]["recall"]), (0.667, 0.5))
        self.assertIn("67% (2/3)", trial.table(r))

    def test_two_rounds_show_disagreement(self):
        self.make()
        self.judge(1, lambda k: None)
        self.judge(2, lambda k: "g2" if k == {"arm": "baseline", "id": "f3"} else None)
        self.assertEqual([(x["question"], x["second"]) for x in trial.disagreements(self.ws, "chatbot")], [("시사점은요?", "g2")])

    def test_judgement_must_be_complete(self):
        self.make()
        self.judge(1, lambda k: None)
        for bad in ({"x1": None}, {f"x{i}": "g9" for i in range(1, 6)}):
            with self.assertRaises(Problem):
                trial.save_judgement(self.ws, "chatbot", 1, bad)

    def test_human_answers_are_checked(self):
        self.make()
        self.judge(1, lambda k: None)
        answers = iter(["9", "a", "1", "0", "0", "2", "0"])
        trial.ask_human(self.ws, "chatbot", 2, lambda _: next(answers), lambda _: None)
        self.assertEqual(list(trial.load(self.ws, "chatbot", "judge-2")["matches"].values()), ["g1", None, None, "g2", None])

    def test_meeting_without_comments_still_counts(self):
        self.make()
        write_json(self.ws.folder("chatbot") / "trial" / "received.json", {"items": []})
        trial.ask_human(self.ws, "chatbot", 1, lambda _: "0", lambda _: None)
        r = trial.score(self.ws, ["chatbot"])
        self.assertEqual((r["baseline"]["precision"], r["baseline"]["recall"]), (0.0, None))

    def test_changed_comments_need_new_judgement(self):
        self.make()
        self.judge(1, lambda k: "g1")
        once = trial.score(self.ws, ["chatbot"])
        self.assertEqual(trial.score(self.ws, ["chatbot", "chatbot"]), once)
        write_json(self.ws.folder("chatbot") / "trial" / "received.json", {"items": [{"id": "g2", "text": "표본을 물음"}]})
        with self.assertRaisesRegex(Problem, "바뀌었습니다"):
            trial.score(self.ws, ["chatbot"])
        trial.ask_human(self.ws, "chatbot", 1, lambda _: "1", lambda _: None)
        self.assertEqual(trial.score(self.ws, ["chatbot"])["baseline"]["recall"], 1.0)

    def test_judging_resumes_and_is_not_overwritten(self):
        self.make()
        write_json(self.ws.folder("chatbot") / "trial" / "received.json", {"items": [{"id": "g1", "text": "근거를 물음"}]})

        def stop(answers):
            it = iter(answers)
            def read(_):
                try:
                    return next(it)
                except StopIteration:
                    raise KeyboardInterrupt
            return read
        with self.assertRaises(KeyboardInterrupt):
            trial.ask_human(self.ws, "chatbot", 1, stop(["1", "0"]), lambda _: None)
        with self.assertRaisesRegex(Problem, "끝나지"):
            trial.score(self.ws, ["chatbot"])
        trial.ask_human(self.ws, "chatbot", 1, stop(["0", "0", "0"]), lambda _: None)
        with self.assertRaisesRegex(Problem, "이미 끝난"):
            trial.ask_human(self.ws, "chatbot", 1, stop([]), lambda _: None)

    def test_broken_forecast_is_refused(self):
        for bad in ("없음", '{"items":[{"id":"f1","line":99,"question":"?"}]}', '{"items":[{"id":"f1","line":2,"criterion":"c9","question":"?"}]}'):
            with self.assertRaises(Problem):
                trial.parse(bad, self.ws.sentences("chatbot"), {"c1"})


class Mask(Base):
    def test_long_names_first_and_contacts(self):
        text, count, extra = mask.mask_text("박도현, 도현 연구는 a.b@c.ac.kr 010-1234-5678", {"도현": "연구원 A", "박도현": "연구원 A"})
        self.assertEqual(text, "연구원 A, 연구원 A 연구는 [이메일] [전화번호]")
        self.assertEqual((count, extra), ({"박도현": 1, "도현": 1}, 2))

    def test_phone_formats(self):
        for n in ("01012345678", "010-1234-5678", "010.1234.5678", "010 123 4567", "+82-10-1234-5678", "+82 10 1234 5678", "+82(0)10-1234-5678"):
            self.assertEqual(mask.mask_text(f"번호 {n} 끝", {})[0], "번호 [전화번호] 끝", n)
        self.assertEqual(mask.mask_text("응답자 1024명, 2026-12-30", {})[2], 0)

    def test_names_are_found_by_title_and_speaker(self):
        text = "박도현: 은지님 연구는요?\n교수님, 최은지 박사님이 말한 거요.\nMina Kim 00:12\n도현 씨 가설은 고객님 설문이죠. 연구 결과: 좋음"
        self.assertEqual(set(mask.find_names(text)), {"박도현", "은지", "최은지", "Mina Kim", "도현"})

    def test_full_and_given_names_share_a_label(self):
        n = mask.label_names(["은지", "박도현", "최은지"], {"민아": "사람 1"})
        self.assertEqual(n["은지"], n["최은지"])
        self.assertEqual(n["도현"], n["박도현"])
        self.assertEqual(len(set(n.values())), 3)
        self.assertEqual(n["민아"], "사람 1")

    def test_find_then_add_missing_name(self):
        base = self.ws.path / "meetings"
        (base / "names.json").unlink()
        (base / "raw" / "b.txt").write_text("박도현 님 가설에 근거가 있나요? 도현이랑 수아가 챗봇 연구를 했어요.", encoding="utf-8")
        mask.add_names(self.ws, "b.txt")
        mask.mask_file(self.ws, "b.txt")
        read = lambda: (base / "pending" / "b.txt").read_text(encoding="utf-8")
        self.assertNotIn("도현", read())
        self.assertIn("수아", read())      # 호칭이 없으면 놓친다. 그래서 사람이 확인한다
        mask.add_names(self.ws, "b.txt", ["수아"])
        mask.mask_file(self.ws, "b.txt")
        self.assertNotIn("수아", read())
        self.assertIn("챗봇 연구", read())

    def test_topics_get_their_own_label(self):
        base = self.ws.path / "meetings"
        write_json(base / "names.json", {"도현": "사람 1"})
        (base / "raw" / "c.txt").write_text("도현은 중고 거래 앱, 민아는 배달 앱을 연구해요.", encoding="utf-8")
        mask.add_topics(self.ws, ["중고 거래 앱"])
        mask.add_topics(self.ws, ["중고 거래 앱", "배달 앱"])
        mask.add_names(self.ws, "c.txt", ["민아"])
        mask.mask_file(self.ws, "c.txt")
        self.assertEqual((base / "pending" / "c.txt").read_text(encoding="utf-8"),
                         "사람 1은 [연구 주제 1], 사람 2는 [연구 주제 2]을 연구해요.")

    def test_masked_only_after_confirmation(self):
        base = self.ws.path / "meetings"
        (base / "names.json").unlink()
        (base / "raw" / "a.txt").write_text("도현아, 중고 거래 앱은 비교 집단이 모호해", encoding="utf-8")
        with self.assertRaises(Problem):
            mask.mask_file(self.ws, "a.txt")
        write_json(base / "names.json", {"도현아": "연구원 A", "중고 거래 앱": "[연구 주제]"})
        mask.mask_file(self.ws, "a.txt")
        self.assertFalse((base / "masked" / "a.txt").exists())
        mask.mask_file(self.ws, "a.txt", confirm=True)
        self.assertEqual((base / "masked" / "a.txt").read_text(encoding="utf-8"), "연구원 A, [연구 주제]은 비교 집단이 모호해")
        with self.assertRaises(Problem):
            mask.mask_file(self.ws, "../names.txt")


class Server(Base):
    def setUp(self):
        super().setUp()
        self.s = server.make_server(self.ws, 0)
        self.port = self.s.server_address[1]
        threading.Thread(target=self.s.serve_forever, daemon=True).start()

    def tearDown(self):
        self.s.shutdown()
        self.s.server_close()
        super().tearDown()

    def call(self, method, path, body=None, **headers):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        h = {"Host": f"127.0.0.1:{self.port}", "Content-Type": "application/json", **{k.replace("_", "-"): v for k, v in headers.items()}}
        c.request(method, path, json.dumps(body) if body is not None else None, h)
        r = c.getresponse()
        text = r.read().decode("utf-8")
        c.close()
        return r.status, text

    def test_decision_is_saved_to_file(self):
        code, text = self.call("POST", "/api/decide", {"draft": "chatbot", "item": "f1", "action": "fixed", "text": "새 문장"})
        self.assertEqual(code, 200)
        self.assertEqual(self.ws.load("chatbot", "decisions")["f1"]["text"], "새 문장")
        self.assertEqual(json.loads(text), json.loads(self.call("GET", "/api/state")[1]))

    def test_other_sites_are_refused(self):
        body = {"draft": "ebook"}
        self.assertEqual(self.call("POST", "/api/approve", body, Origin="https://evil.example")[0], 403)
        self.assertEqual(self.call("GET", "/api/state", Host="evil.example")[0], 403)
        self.assertEqual(self.call("POST", "/api/approve", body, Content_Type="text/plain")[0], 415)
        self.assertEqual(self.ws.run("ebook")["status"], "waiting")

    def test_other_sites_cannot_load_drafts_as_script(self):
        for site in ("cross-site", "same-site"):
            for p in ("/data.js", "/api/state"):
                self.assertEqual(self.call("GET", p, Sec_Fetch_Site=site)[0], 403)
        self.assertEqual(self.call("GET", "/data.js", Sec_Fetch_Site="same-origin")[0], 200)

    def test_paths_and_ids_are_limited(self):
        for p in ("/../README.md", "/%2e%2e/README.md", "/prereview/store.py", "/api/none"):
            self.assertEqual(self.call("GET", p)[0], 404)
        for bad in ("../chatbot", "none", None, 3, ["a"]):
            self.assertEqual(self.call("POST", "/api/approve", {"draft": bad})[0], 400)
        for bad in ([], "x", {}):
            self.assertEqual(self.call("POST", "/api/decide", bad)[0], 400)

    def test_script_cannot_break_out_of_data(self):
        self.assertNotIn("</script>", server.data_js({"t": "</script><script>alert(1)</script>"}))


class Demo(unittest.TestCase):
    def test_demo_data_is_up_to_date(self):
        path = ROOT / "web" / "data.js"
        before = path.read_text(encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            main(["build"])
        self.assertEqual(before, path.read_text(encoding="utf-8"), "`python3 -m prereview build`를 다시 실행하세요")


if __name__ == "__main__":
    unittest.main()
