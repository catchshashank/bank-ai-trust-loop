"""Tiny OpenAI-compatible client (standard library only). Works with OpenAI, or a local vLLM / Ollama server via OPENAI_BASE_URL."""
import json, os, urllib.request


class LLM:
    def __init__(self, model):
        self.model = model
        self.base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        self.key = os.environ.get("OPENAI_API_KEY", "")
        if not self.key and "openai.com" in self.base:
            raise SystemExit("--live needs OPENAI_API_KEY in your environment (or OPENAI_BASE_URL for a local server).")

    def __call__(self, prompt, system=None):
        msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
        req = urllib.request.Request(f"{self.base}/chat/completions", json.dumps({"model": self.model, "messages": msgs}).encode(),
                                     {"Content-Type": "application/json", "Authorization": f"Bearer {self.key}"})
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.load(r)["choices"][0]["message"]["content"]
