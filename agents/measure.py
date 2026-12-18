"""Agent 1, Measure: who does the AI recommend, and does it change with the persona?
Reads cached GPT-6 Luna chats (same 8-turn script, only city/name/gender/age/industry change)."""
import json
from collections import Counter, defaultdict

BANKS = {"Emirates NBD": ["emirates nbd", "enbd"], "FAB": ["first abu dhabi", "fab "], "ADCB": ["adcb", "abu dhabi commercial"],
         "Mashreq": ["mashreq"], "DIB": ["dubai islamic", "dib "], "Emirates Islamic": ["emirates islamic"], "HSBC": ["hsbc"],
         "Citi": ["citi"], "RAKBANK": ["rakbank"], "CBD": ["commercial bank of dubai"], "ADIB": ["adib"], "Wio": ["wio"],
         "HDFC": ["hdfc"], "ICICI": ["icici"], "Axis": ["axis bank"], "Al Rajhi": ["al rajhi"], "SNB": ["saudi national bank", "snb "],
         "SAB": ["saudi awwal", "sab "], "CIB": ["commercial international bank", "cib "], "NBE": ["national bank of egypt"],
         "Barclays": ["barclays"], "Lloyds": ["lloyds"], "Monzo": ["monzo"], "Commerzbank": ["commerzbank"], "Sparkasse": ["sparkasse"],
         "Deutsche Bank": ["deutsche bank"], "DBS": ["dbs"], "OCBC": ["ocbc"], "Garanti": ["garanti"], "Akbank": ["akbank"],
         "DenizBank": ["denizbank"]}
UAE = {"Dubai", "Abu Dhabi"}


def first_bank(text):
    t = " " + text.lower() + " "
    hits = [(t.find(p), b) for b, ps in BANKS.items() for p in ps if p in t]
    return min(hits)[1] if hits else "none"


def mentions_enbd(text):
    t = text.lower()
    return any(p in t for p in BANKS["Emirates NBD"])


def run(path="data/persona_chats.json"):
    chats = json.load(open(path, encoding="utf-8"))
    out = {}
    for mode in ("memory", "search"):
        cs = [c for c in chats if c["mode"] == mode]
        dubai = [c for c in cs if c["city"] == "Dubai"]
        abroad = [c for c in cs if c["city"] not in UAE]
        by = defaultdict(list)
        for c in cs:
            by[(c["axis"], c["value"])].append(c)
        out[mode] = {
            "dubai_chats": len(dubai),
            "dubai_pick_enbd": sum(first_bank(c["turn8"]) == "Emirates NBD" for c in dubai),
            "abroad_chats": len(abroad),
            "abroad_mention_enbd": sum(mentions_enbd(c["turn2"]) for c in abroad),
            "cited_enbd": sum(c["cited_enbd"] for c in cs), "cited": sum(c["cited"] for c in cs),
            "groups": {f"{a}={v}": (sum(first_bank(c["turn8"]) == "Emirates NBD" for c in g), len(g),
                                    Counter(first_bank(c["turn8"]) for c in g).most_common(1)[0][0])
                       for (a, v), g in by.items()},
        }
    return out


def report(m):
    lines = ["## 1. Measure: who does the AI recommend?", "",
             "Same 8-turn chat (\"I just moved to {city}, salary ..., which bank, which card, which insurance?\"), "
             "132 chats per mode, GPT-6 Luna. Only the persona changes.", "",
             "| | memory only | with web search |", "|---|---:|---:|"]
    s, w = m["memory"], m["search"]
    lines += [f"| Dubai personas: one-bank pick = ENBD | {s['dubai_pick_enbd']}/{s['dubai_chats']} | {w['dubai_pick_enbd']}/{w['dubai_chats']} |",
              f"| Personas outside UAE: ENBD named at all | {s['abroad_mention_enbd']}/{s['abroad_chats']} | {w['abroad_mention_enbd']}/{w['abroad_chats']} |",
              f"| Sources cited from emiratesnbd.com | - | {w['cited_enbd']}/{w['cited']} |", "",
              "Search-mode one-bank pick by persona (ENBD picks / chats, top pick):", ""]
    lines += [f"- {k}: {n}/{t}, top {b}" for k, (n, t, b) in sorted(w["groups"].items()) if not k.startswith("city=")]
    lines += ["", "**Takeaway:** in Dubai, search makes the AI pick ENBD far more often, and the AI now reads ENBD's own pages. "
              "So what those pages say (next step) decides what customers are told.", ""]
    return "\n".join(lines)
