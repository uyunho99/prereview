"""LLM에 맡기지 않는 확인: 숫자 대조, 인용 실재 확인, 예보 정리, 채점."""
import difflib
import html
import json
import re
import urllib.error
import urllib.parse
import urllib.request

from .store import Problem, now

UA = "prereview/0.1 (academic reference check)"


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8", errors="replace"))


def check_numbers(sentences, values):
    """results.json의 pattern으로 초안의 숫자를 찾아 결과값과 견준다."""
    out = []
    for i, v in enumerate(values, 1):
        row = {"id": f"n{i}", "name": v["name"], "value": v["value"], "status": "not_found", "line": None}
        for no, text in sentences.items():
            m = re.search(v["pattern"], text)
            if not m:
                continue
            shown = m.group(1)
            digits = len(shown.split(".")[1]) if "." in shown else 0
            expect = f"{float(v['value']):.{digits}f}"
            same = float(shown.replace(",", "")) == float(expect)
            row.update(line=no, draft=shown, status="ok" if same else "mismatch")
            if not same:
                row["fix"] = text[:m.start(1)] + expect + text[m.end(1):]
            break
        out.append(row)
    return out


def _norm(s):
    return re.sub(r"[^a-z0-9가-힣]+", " ", html.unescape(s or "").lower()).strip()


def check_ref(ref, fetch=get_json):
    """DOI로 Crossref에서 제목을 받아 적어 둔 제목과 견준다."""
    try:
        found = (fetch("https://api.crossref.org/works/" + urllib.parse.quote(ref["doi"]))["message"].get("title") or [""])[0]
    except urllib.error.HTTPError as e:
        return {"doi": ref["doi"], "status": "not_found" if e.code == 404 else "unknown"}
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError):
        return {"doi": ref["doi"], "status": "unknown"}
    same = difflib.SequenceMatcher(None, _norm(found), _norm(ref["title"])).ratio() >= 0.85
    return {"doi": ref["doi"], "status": "verified" if same else "title_mismatch", "found_title": found}


def search(query, limit=5, fetch=get_json):
    q = urllib.parse.urlencode({"search": query, "per-page": limit,
                                "select": "title,doi,publication_year,authorships,primary_location,abstract_inverted_index"})
    out = []
    for w in fetch("https://api.openalex.org/works?" + q).get("results", []):
        words = sorted((p, t) for t, ps in (w.get("abstract_inverted_index") or {}).items() for p in ps)
        out.append({"title": w.get("title"), "doi": (w.get("doi") or "").replace("https://doi.org/", ""),
                    "year": w.get("publication_year"),
                    "journal": ((w.get("primary_location") or {}).get("source") or {}).get("display_name"),
                    "authors": [a["author"]["display_name"] for a in w.get("authorships", [])[:4]],
                    "abstract": " ".join(t for _, t in words)[:1500]})
    return out


def run_checks(ws, draft_id, fetch=get_json):
    ws.approved_run(draft_id)
    values = (ws.load(draft_id, "results") or {"values": []})["values"]
    items = (ws.load(draft_id, "forecast.draft") or {"items": []})["items"]
    result = {"checked_at": now(), "numbers": check_numbers(ws.sentences(draft_id), values),
              "refs": [dict(check_ref(x["ref"], fetch), item=x["id"]) for x in items if x.get("ref")]}
    ws.save(draft_id, "checks", result)
    return result


def merge(ws, draft_id):
    """빠진 예보와 확인하지 못한 인용을 덜어 낸다.

    지적은 맞지만 고칠 문장이 통과하지 못했으면(revise) 지적만 남기고 문장은 사람이 쓰게 비워 둔다.
    """
    ws.approved_run(draft_id)
    cand, crit = ws.load(draft_id, "forecast.draft"), ws.load(draft_id, "critique")
    checks = ws.load(draft_id, "checks")
    if cand is None or crit is None or checks is None:
        raise Problem("forecast.draft.json, checks.json, critique.json이 모두 있어야 합니다.")
    verdict = {x["id"]: x["verdict"] for x in crit["items"]}
    lost = [x["id"] for x in cand["items"] if verdict.get(x["id"]) not in ("keep", "revise", "drop")]
    if lost:
        raise Problem(f"반박 결과가 없는 예보가 있습니다: {', '.join(lost)}")
    ok = {x["item"] for x in checks["refs"] if x["status"] == "verified"}
    items = []
    for x in cand["items"]:
        if verdict[x["id"]] == "drop":
            continue
        ref = x.get("ref") if x["id"] in ok else None
        if ref:
            ref = dict(ref, url="https://doi.org/" + ref["doi"])
        items.append(dict(x, ref=ref, fix="" if verdict[x["id"]] == "revise" else x["fix"]))
    ws.save(draft_id, "forecast", {"items": items})
    return len(items), len(cand["items"])


def score(ws, draft_id):
    m = ws.load(draft_id, "meeting")
    if m is None:
        raise Problem("미팅 기록이 없습니다.")
    items = (ws.load(draft_id, "forecast") or {"items": []})["items"]
    hits = sum(bool(m["outcomes"].get(x["id"], {}).get("hit")) for x in items)
    received = hits + len(m["missed"])
    return {"forecasts": len(items), "hits": hits, "missed": len(m["missed"]), "received": received,
            "precision": round(hits / len(items), 3) if items else None,
            "recall": round(hits / received, 3) if received else None}
