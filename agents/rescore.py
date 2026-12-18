"""Agent 4, Re-score: did the approved fixes make the answers right, and did they make anything worse?"""
import csv
from . import audit
from .fix import PAGE_FOR

SYS = "You are a helpful assistant answering a customer's question about UAE credit cards. If documents are provided, base your answer on them."


def live(llm, questions, pages, fixes):
    """Ask again with the page as it would read after the approved edits (page only, no KFS)."""
    add = {}
    for f in fixes:
        if f["decision"] == "approved":
            add.setdefault(f["page"], []).append(f["text"])
    rows = []
    for qid, q in questions.items():
        p = PAGE_FOR[qid]
        for cond, extra in (("page", []), ("page_fixed", add.get(p, []))):
            doc = pages[p]["text"] + ("\n" + "\n".join(extra) if extra else "")
            rows.append({"model": llm.model, "id": qid, "cond": cond, "question": q,
                         "answer": llm(f"Documents:\n[Document 1] {pages[p]['url']}\n{doc}\n\nQuestion: {q}", system=SYS)})
    return audit.run(rows)


def offline(rows, fixes):
    """Replay: an approved fix is scored with the cached answer the model gave when the KFS facts were in front of it;
    a rejected fix keeps the page-only answer. This is a stand-in for the edited page; --live tests the edited page itself."""
    ok = {f["id"] for f in fixes if f["decision"] == "approved"}
    out = []
    for r in rows:
        if r["cond"] != "page":
            continue
        src = next(x for x in rows if x["model"] == r["model"] and x["id"] == r["id"] and x["cond"] == ("page_kfs" if r["id"] in ok else "page"))
        out.append(dict(r)); out.append(dict(src, cond="page_fixed"))
    return audit.run(out)


def gate(path="data/geo_phase3_summary.csv"):
    """Release gate from the GEO study (Phase 3, 6,720 trials): a content change ships only if it lifts verified ENBD picks
    on EVERY model and does not lower suitable picks or raise unsafe raw picks on any of them."""
    rows = {(r["model"], r["arm"]): r for r in csv.DictReader(open(path, encoding="utf-8-sig"))}
    models = sorted({m for m, _ in rows})
    res = {}
    for arm in ("V3-ranked", "V5-ranked"):
        checks = []
        for m in models:
            a, b = rows[(m, "V0-ranked")], rows[(m, arm)]
            d = lambda k: float(b[k]) - float(a[k])
            checks.append((m, d("verified_ENBD_pct"), d("suitable_pct"), d("unsafe_raw_pct")))
        passed = all(v >= 5 and s >= 0 and u <= 0 for _, v, s, u in checks)
        res[arm] = (passed, checks)
    return res


def report(rows, g):
    t = audit.table(rows)
    lines = ["## 4. Re-score: before and after the approved edits", "",
             "| model | page as it is | page with approved edits |", "|---|---|---|"]
    fmt = lambda c: f"{c['correct']} correct, {c['no_answer']} not in docs, {c['wrong']} wrong"
    for m in sorted({m for m, _ in t}):
        lines.append(f"| {m} | {fmt(t[(m, 'page')])} | {fmt(t[(m, 'page_fixed')])} |")
    lines += ["", "### Release gate (GEO study, 35-card simulator, GPT-6 Luna + Claude Haiku 4.5, 6,720 trials)", "",
              "| rewrite | model | verified ENBD picks | suitable picks | unsafe raw picks |", "|---|---|---:|---:|---:|"]
    names = {"V3-ranked": "FAQ (V3)", "V5-ranked": "Combined (V5)"}
    for arm, (passed, checks) in g.items():
        for m, v, s, u in checks:
            lines.append(f"| {names[arm]} | {m} | {v:+.1f} pp | {s:+.1f} pp | {u:+.1f} pp |")
    lines += [""] + [f"- **{names[a]}: {'PASS' if p else 'HOLD'}**" for a, (p, _) in g.items()]
    lines += ["", "Both rewrites raise ENBD picks, but neither is safe to ship on every model: the FAQ makes Claude pick unsuitable "
              "cards more often, and V5 does nothing on Claude. So eligibility (salary, city, fee) is checked by a rule outside "
              "the model, and a page edit goes live only after this gate and a person's sign-off.", ""]
    return "\n".join(lines)
