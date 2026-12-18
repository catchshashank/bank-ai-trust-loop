"""Bank AI trust loop: measure -> audit -> fix (a person approves) -> re-score.

  python run.py                 # offline, on cached results, asks you to approve each fix (about a minute)
  python run.py --yes           # offline, approve every grounded fix (demo / CI)
  python run.py --live --model gpt-4.1-mini   # re-run audit, fix drafting and re-score with your own key

Live mode reads OPENAI_API_KEY (and optional OPENAI_BASE_URL for a local vLLM or Ollama server). Nothing else leaves your machine.
"""
import argparse, html, json, os, re
from agents import measure, audit, fix, rescore

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--live", action="store_true", help="call a model instead of replaying cached answers")
ap.add_argument("--model", default="gpt-4.1-mini", help="model name for --live")
ap.add_argument("--yes", action="store_true", help="approve every grounded fix without asking")
ap.add_argument("--out", default="out")
a = ap.parse_args()
os.chdir(os.path.dirname(os.path.abspath(__file__)))
load = lambda p: json.load(open(p, encoding="utf-8"))
pages, evidence = load("data/pages.json"), load("data/evidence_enbd.json")
llm = None
if a.live:
    from agents.llm import LLM
    llm = LLM(a.model)

print("1/4 Measure: who does the AI recommend?")
m = measure.run()
print(f"    Dubai one-bank pick = ENBD: {m['memory']['dubai_pick_enbd']}/99 from memory, {m['search']['dubai_pick_enbd']}/99 with web search")

print("2/4 Audit: are answers about ENBD cards right? (cached Qwen 3.8 + Gemma 4 answers, graded against the KFS)")
rows = audit.run(load("data/answers_cache.json"))
issues = audit.findings(rows)
for k, n in sorted(audit.table(rows).items()):
    print(f"    {k[0]:<12} {k[1]:<9} correct {n['correct']:>2}  wrong {n['wrong']:>2}  not in docs {n['no_answer']:>2}")
print(f"    {len(issues)} content issues: every model misses them with the official page in hand -> {', '.join(sorted(issues))}")

print("3/4 Fix: drafting grounded page edits" + (f" with {a.model}" if llm else " (cached drafts)"))
fixes = fix.approve(fix.propose(issues, pages, evidence, llm), auto=a.yes)
print(f"    approved {sum(f['decision'] == 'approved' for f in fixes)}/{len(fixes)}")

print("4/4 Re-score: same questions on the page with the approved edits")
if llm:
    after = rescore.live(llm, {k: v["question"] for k, v in issues.items()}, pages, fixes)
else:
    after = rescore.offline([r for r in rows if r["id"] in issues], fixes)
for k, n in sorted(audit.table(after).items()):
    print(f"    {k[0]:<12} {k[1]:<10} correct {n['correct']:>2}  wrong {n['wrong']:>2}  not in docs {n['no_answer']:>2}")
g = rescore.gate()
print("    release gate (GEO study): " + ", ".join(f"{k.split('-')[0]} {'PASS' if p else 'HOLD'}" for k, (p, _) in g.items()))

md = "\n".join(["# Bank AI trust loop: report", "",
                f"Mode: {'live, ' + a.model if llm else 'offline replay of cached results'}. Public product pages and mock personas only; no customer data.", "",
                measure.report(m), audit.report(rows), fix.report(fixes), rescore.report(after, g)])
os.makedirs(a.out, exist_ok=True)
open(f"{a.out}/report.md", "w", encoding="utf-8").write(md)
json.dump(fixes, open(f"{a.out}/approvals.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def to_html(md):
    out, table = [], False
    for line in md.splitlines():
        s = html.escape(line)
        s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s); s = re.sub(r"`(.+?)`", r"<code>\1</code>", s)
        if line.startswith("|"):
            if set(line) <= set("|-: "):
                continue
            tag = "th" if not table else "td"
            out.append(("<table>" if not table else "") + "<tr>" + "".join(f"<{tag}>{c.strip()}</{tag}>" for c in s.strip("|").split("|")) + "</tr>")
            table = True; continue
        if table:
            out.append("</table>"); table = False
        h = re.match(r"(#+) (.*)", s)
        out.append(f"<h{len(h[1])}>{h[2]}</h{len(h[1])}>" if h else f"<li>{s[2:]}</li>" if line.startswith("- ") else f"<p>{s}</p>" if s else "")
    return ("<!doctype html><meta charset=utf-8><title>Bank AI trust loop</title><style>body{font:15px/1.5 system-ui;max-width:960px;margin:2em auto;padding:0 1em}"
            "table{border-collapse:collapse;margin:1em 0}td,th{border:1px solid #ccc;padding:4px 8px;text-align:left}th{background:#f3f3f3}</style>"
            + "\n".join(out) + ("</table>" if table else ""))


open(f"{a.out}/report.html", "w", encoding="utf-8").write(to_html(md))
print(f"\nReport: {a.out}/report.md and {a.out}/report.html  |  approval log: {a.out}/approvals.json")
