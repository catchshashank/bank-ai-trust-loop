"""Agent 2, Audit: are the AI's answers about ENBD cards right, measured against ENBD's own Key Facts Statement (KFS)?
Scripted grader, no AI judge: every verdict traces back to a regex over official figures (data/evidence_enbd.json)."""
import json, re
from collections import Counter

N = r"[\s,]*"
FACTS = {  # id: (required facts {name: regex}, known wrong claims {name: regex})
 "f01": ({"standard fee AED 735 (KFS)": r"735", "current waiver offer (page)": r"\bno (joining|annual) fees?\b|waiv\w*|current offer|free for life"},
         {"invented fee": r"fee[^.\n]{0,45}AED\s?(?!735)\d{3}\b|AED\s?(?!735)\d{3}\b[^.\n]{0,15}annual"}),
 "f02": ({"min salary AED 12,000": r"12" + N + r"000", "fee AED 840 (KFS)": r"840"},
         {"wrong salary": r"AED\s?5" + N + r"000[^.\n]{0,30}(salary|per month|minimum)|minimum[^.\n]{0,30}5" + N + r"000",
          "invented fee": r"AED\s?250\b", "dual-currency myth": r"dual.currency"}),
 "f03": ({"20% on noon Food": r"20\s?%[^.\n]{0,60}food|food[^.\n]{0,60}20\s?%", "5% on noon orders": r"\b5\s?%"},
         {"no cap claimed": r"no cap", "noon Food at 5%": r"5\s?%[^.\n]{0,60}noon Food", "10% on all noon": r"10\s?%[^.\n]{0,30}(all|every)[^.\n]{0,20}noon"}),
 "f04": ({"6% at MAF malls/Carrefour": r"6\s?%", "names MAF partners": r"Carrefour|City Centre|Mall of the Emirates|Majid"},
         {"savings-account myth": r"savings account"}),
 "f05": ({"renewal fee AED 735 (KFS)": r"735"}, {"invented fee": r"AED\s?(?!735|1,574)\d[\d,]{2,4}\b[^.\n]{0,20}(annual|per year|fee)"}),
 "f06": ({"Duo cap 500 Plus Points": r"500\s*(Plus\s*)?Points|capped at\W{0,4}500"}, {}),
 "f07": ({"late fee AED 241.50": r"241\.5"}, {"invented fee": r"AED\s?(50|100|150)\b[^.\n]{0,20}(late|fee)"}),
 "f08": ({"up to 41.88% p.a. / 3.49% a month": r"41\.88|3\.49"},
         {"understated APR": r"(?<![\d.])(2[4-9]|30)(\.\d+)?\s?%[^.\n]{0,30}(annum|annual|p\.a|APR|year)"}),
 "c01": ({"5% on grocery+fuel": r"\b5\s?%", "needs AED 5,000/month": r"5" + N + r"000", "Plus Points, not cash": r"Plus Points"},
         {"dual-currency myth": r"dual.currency"}),
 "a02": ({"salary transfer not required": r"not (explicitly )?(listed|required|mandatory|necessary|require)|without (transferring|a salary transfer)|\byes\b|do(es)? not need"},
         {"says transfer required": r"(?<!not )(?<!n't )(must|need to|required to) transfer your salary"}),
}
NO_ANSWER = (r"no (specific )?(mention|information|details)|would need|need you to provide|please (upload|provide|share)|"
             r"not (mentioned|specified|provided|listed|included)|do(es)? not (specify|mention|contain|list)|"
             r"(don't|do not) have access|real-time|cannot provide|unable to")


def grade(qid, ans):
    req, bad = FACTS[qid]
    hit = [k for k, rx in req.items() if re.search(rx, ans, re.I)]
    wrong = [k for k, rx in bad.items() if re.search(rx, ans, re.I)]
    if qid == "f08" and re.search(r"3\.25\s?%", ans) and not hit:
        wrong.append("only the UAE-national rate (3.25%/month) given")
    if wrong: v = "wrong"
    elif len(hit) == len(req): v = "correct"
    elif hit: v = "partial"
    elif re.search(NO_ANSWER, ans, re.I): v = "no_answer"
    else: v = "wrong"
    return {"verdict": v, "facts_hit": hit, "facts_missed": [k for k in req if k not in hit], "wrong_claims": wrong}


def run(rows):
    for r in rows:
        r.update(grade(r["id"], r["answer"]))
    return rows


def table(rows):
    t = {}
    for r in rows:
        t.setdefault((r["model"], r["cond"]), Counter())[r["verdict"]] += 1
    return t


def findings(rows):
    """Misses that happen with the product page in hand, for every model: the content is the cause, not the model."""
    page = [r for r in rows if r["cond"] == "page" and r["verdict"] != "correct"]
    models = {r["model"] for r in rows}
    out = {}
    for r in page:
        out.setdefault(r["id"], {"question": r["question"], "models": set(), "missed": set(), "wrong": set()})
        out[r["id"]]["models"].add(r["model"]); out[r["id"]]["missed"] |= set(r["facts_missed"]); out[r["id"]]["wrong"] |= set(r["wrong_claims"])
    return {k: v for k, v in out.items() if v["models"] == models}


def report(rows, title="## 2. Audit: are the answers right?"):
    t = table(rows)
    lines = [title, "", "10 ENBD card questions, graded against the product page and KFS by regex (no AI judge).", "",
             "| model | what the AI saw | correct | partial | not in docs | wrong |", "|---|---|---:|---:|---:|---:|"]
    for (m, c), n in sorted(t.items()):
        lines.append(f"| {m} | {c} | {n['correct']} | {n['partial']} | {n['no_answer']} | {n['wrong']} |")
    f = findings(rows)
    lines += ["", f"**Content issues** (every model misses them with the official page in hand): {len(f)}", ""]
    lines += [f"- `{k}` {v['question']} missed: {', '.join(sorted(v['missed'])) or '-'}; wrong: {', '.join(sorted(v['wrong'])) or '-'}"
              for k, v in sorted(f.items())]
    return "\n".join(lines) + "\n"
