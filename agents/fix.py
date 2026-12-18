"""Agent 3, Fix: draft a page edit for each content issue, check it is grounded, and ask a person to approve it.
A fix may only restate figures that already exist in ENBD's own documents. Any new number is rejected before a human sees it."""
import getpass, json, re, time

# Offline drafts (what the live drafting agent produced for these issues; used when --live is off).
DRAFTS = {
 "f01": ("flexi", "Current offer: no joining fee and no annual fee [conditions and end date: bank to confirm]. "
                  "Standard fees per the Key Facts Statement: joining AED 735, annual AED 735."),
 "f02": ("duo", "Minimum monthly salary: AED 12,000. Standard annual fee per the Key Facts Statement: AED 840 "
                "(current offer: no annual fee)."),
 "f05": ("skywards", "Fees per the Key Facts Statement: joining fee AED 1,574, renewal fee AED 735."),
 "f07": ("flexi", "Late payment fee: AED 241.50 per month (Key Facts Statement)."),
 "f08": ("flexi", "Interest: 3.25% per month (39% a year) for UAE nationals; up to 3.49% per month (41.88% a year) "
                  "for other customers (Key Facts Statement)."),
}
PAGE_FOR = {"f01": "flexi", "f02": "duo", "f03": "noon", "f04": "share", "f05": "skywards", "f06": "duo",
            "f07": "flexi", "f08": "flexi", "c01": "duo", "a02": "elig"}
NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")


def grounded(text, sources):
    """Every number in the fix must appear in the bank's own documents."""
    src = " ".join(sources).replace(",", "")
    bad = [n for n in NUM.findall(text) if n.replace(",", "").rstrip(".") not in src]
    return not bad, bad


def draft_live(llm, qid, finding, pages):
    page = PAGE_FOR[qid]
    prompt = (f"A customer asked: {finding['question']}\nAn AI assistant reading the page below missed: "
              f"{', '.join(sorted(finding['missed'] | finding['wrong']))}.\n\nPRODUCT PAGE:\n{pages[page]['text'][:6000]}\n\n"
              f"KEY FACTS STATEMENT:\n{pages['kfs']['text'][:9000]}\n\n"
              "Write ONE or TWO plain-text sentences to add to the product page body so the answer is complete and correct. "
              "Only restate figures that appear in the documents above. Name the Key Facts Statement as the source. "
              "If a condition or date is missing, write [bank to confirm]. Reply with the sentences only.")
    return page, llm(prompt).strip()


def propose(findings, pages, evidence, llm=None):
    sources = [p["text"] for p in pages.values()] + [json.dumps(evidence)]
    out = []
    for qid, f in sorted(findings.items()):
        page, text = draft_live(llm, qid, f, pages) if llm else DRAFTS.get(qid, (PAGE_FOR[qid], None))
        if not text:
            continue
        ok, bad = grounded(text, sources)
        out.append({"id": qid, "page": page, "url": pages[page]["url"], "text": text, "grounded": ok, "ungrounded_numbers": bad})
    return out


def approve(fixes, auto=False):
    """Human in the loop: nothing is applied unless a person says yes. --yes is for demos and CI only."""
    who = "auto (--yes)" if auto else getpass.getuser()
    for f in fixes:
        if not f["grounded"]:
            f["decision"] = "blocked: ungrounded " + ", ".join(f["ungrounded_numbers"])
        elif auto:
            f["decision"] = "approved"
        else:
            print(f"\n[{f['id']}] {f['url']}\n  + {f['text']}")
            f["decision"] = "approved" if input("  Approve this edit? [y/N] ").strip().lower() == "y" else "rejected"
        f["by"], f["at"] = who, time.strftime("%Y-%m-%d %H:%M:%S")
    return fixes


def report(fixes):
    lines = ["## 3. Fix: grounded page edits, approved by a person", "",
             "| issue | page | proposed line | grounded | decision |", "|---|---|---|---|---|"]
    for f in fixes:
        lines.append(f"| {f['id']} | {f['page']} | {f['text']} | {'yes' if f['grounded'] else 'no'} | {f['decision']} ({f['by']}) |")
    return "\n".join(lines) + "\n"
