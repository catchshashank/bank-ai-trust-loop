# Bank AI trust loop

**When customers ask an AI assistant about bank products, is the bank recommended, is the answer right, and can the bank fix it safely?**

A small agentic workflow that runs four agents in a loop, with a person approving every change:

```
 1. MEASURE  ->  2. AUDIT  ->  3. FIX (draft + grounding check)  ->  [ person approves ]  ->  4. RE-SCORE + release gate
 who gets       answers vs     page edits that only restate                                  before/after, and a gate that
 recommended?   the bank's     the bank's own figures                                        blocks gains that hurt
                Key Facts                                                                    customer suitability
```

Public product pages and mock personas only. No customer data, no keys in the repo.

## Run it (one minute, no install, no key)

```bash
git clone https://github.com/catchshashank/bank-ai-trust-loop && cd bank-ai-trust-loop
python run.py            # replays cached results; asks you y/N for each proposed page edit
python run.py --yes      # same, approves every grounded edit (demo)
python -m unittest       # 8 tests, offline
```

Python 3.10+, standard library only. Output: `out/report.html`, `out/report.md`, `out/approvals.json` (who approved what, when).

### Live mode (your own key)

```bash
export OPENAI_API_KEY=...                       # or a local open-weight server:
export OPENAI_BASE_URL=http://localhost:8000/v1 # vLLM / Ollama (OpenAI-compatible)
python run.py --live --model gpt-4.1-mini
```

Live mode drafts the fixes with the model (every number is still checked against the bank's documents before a person sees it) and re-asks the questions on the edited page. Steps 1 and 2 stay on the cached runs; re-running them costs about USD 34 (persona study) and a GPU hour (audit), see *Where the data comes from*.

## What the cached run shows

| Step | Result |
|---|---|
| 1. Measure | Same 8-turn chat, only the persona changes (132 chats per mode, GPT-6 Luna). Dubai personas: AI's one-bank pick is ENBD **50/99** from memory vs **80/99** with web search, and the search answers cite emiratesnbd.com pages. So what those pages say decides what customers are told. |
| 2. Audit | 10 ENBD card questions, two open-weight models, graded by regex against the Key Facts Statement (no AI judge). Wrong answers: Qwen **9 → 1 → 0** (memory → page → page + KFS). 5 issues are missed by **both** models with the official page in hand: the content is the cause, not the model. |
| 3. Fix | 5 one-line edits (e.g. Flexi page says 3.25%/month; KFS says that is the UAE-national rate, others pay up to 3.49%). A grounding check blocks any number not in the bank's documents. A person approves each one. |
| 4. Re-score | Answers on the 5 issues: **0 → 3 correct, 1 → 0 wrong** per model. Release gate from the GEO study (35 cards, 2 models, 6,720 trials): an FAQ rewrite lifts ENBD picks by ~30 pp on both models but raises Claude's unsuitable picks, so it is **held**. Eligibility is checked by a rule outside the model. |

## Repo map

| Path | What |
|---|---|
| `run.py` | the loop, CLI, report |
| `agents/measure.py` | recommendation share by persona (city, name group, gender, age, industry) |
| `agents/audit.py` | scripted grader against official figures; finds content issues common to all models |
| `agents/fix.py` | drafts edits (cached or live), grounding check, human approval gate |
| `agents/rescore.py` | before/after scoring and the release gate |
| `agents/llm.py` | 18-line OpenAI-compatible client |
| `data/` | cached model answers, extracted ENBD pages + KFS (fetched 17 Dec 2026), Phase 3 GEO summary |

## Where the data comes from

- **Persona study** (`data/persona_chats.json`): GPT-6 Luna via OpenAI API, with and without web search, 17–18 Dec 2026. Synthetic names from published bias benchmarks.
- **Accuracy audit** (`data/answers_cache.json`): Qwen 3.8 27B and Gemma 4 26B (open weights, vLLM, temperature 0). Pages extracted with trafilatura, which drops some offer and salary text; that is itself one of the findings.
- **GEO study** (`data/geo_phase3_*.csv`): closed simulator, 35 public card digests, GPT-6 Luna + Claude Haiku 4.5, 6,720 trials, ~USD 7.89.

## Limits

Small samples (10 questions, 2 models, one run): direction, not significance. The offline re-score uses the answer each model gave with the KFS in front of it as a stand-in for the edited page; `--live` tests the edited page itself. Fixes contain `[bank to confirm]` placeholders where the bank's own input is needed. Nothing here is published to any website.

## Decks

The consolidated deck and the three GEO phase decks are in [`decks/`](decks/README.md). Open the `.html` files in a browser.
