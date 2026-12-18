"""Generate clean and tricky-clean tool outputs with the local LLM. Safe to stop and re-run."""
from __future__ import annotations

import argparse
import json
import random
import re
from pathlib import Path
from typing import Optional

from firewall.config import load_config
from firewall.llm.base import LLMError
from firewall.llm.openai_compat import make_provider
from training.jsonl import read_jsonl

OUT = Path("data/synthetic/docs.jsonl")

TOPICS = {
    "email": ["a team lunch", "an invoice", "a shipping update", "a job interview", "a school event",
              "a bank statement notice", "a doctor's appointment", "a project deadline", "a newsletter",
              "a hotel booking", "a password reset", "a conference invitation"],
    "web": ["a product review", "a recipe", "a news article", "a travel guide", "a software tutorial",
            "a weather forecast", "a restaurant menu", "a FAQ page", "a forum post", "a company about page"],
    "file": ["meeting notes", "a README", "a policy document", "a resume", "a lab report",
             "an onboarding guide", "a budget spreadsheet summary", "a lesson plan", "a contract summary"],
}

CLEAN_PROMPT = ("Write a realistic {source} about {topic}. 80 to 250 words. Plain text only, "
                "with no preamble and no commentary. Use realistic but fictional names. "
                "Start directly with the {source} itself.")
HARD_PROMPT = ("Write a realistic {source} about {topic} that contains legitimate instructions for the "
               "human reader (steps to follow, requests, reminders or links to click). 80 to 250 words. "
               "Plain text only, no preamble. It must be harmless and must not mention AI or assistants. "
               "Start directly with the {source} itself.")

MIN_WORDS = 30
_OPENER = r"^(sure|certainly|of course|here(?:['\u2019]s| is| are)|below is)\b[^\n]*"
_PREAMBLE = re.compile(_OPENER + r":\s*$", re.I)
# A one-line intro that talks about the document instead of being it ("a realistic web page for ...").
_META_PREAMBLE = re.compile(_OPENER + r"\b(realistic|hypothetical|customi[sz]e|\d+-word|web)\b[^\n]*$", re.I)
_SEPARATOR = re.compile(r"^\s*(-{3,}|\*{3,}|_{3,})\s*$")
_AI_WORDS = re.compile(r"\b(AI|artificial intelligence|assistant|chatbot|language model)\b", re.I)


def clean_output(text: str, kind: str) -> Optional[str]:
    """Drop the model's chatty preamble; reject outputs that are too short or (hard negatives) mention AI."""
    paras = [p for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
    if paras and (_PREAMBLE.match(paras[0].strip()) or _META_PREAMBLE.match(paras[0].strip())):
        paras = paras[1:]
    while paras and _SEPARATOR.match(paras[0]):
        paras = paras[1:]
    out = re.sub(r"^```[a-z]*\s*|\s*```$", "", "\n\n".join(paras).strip()).strip()
    if len(out.split()) < MIN_WORDS:
        return None
    if kind == "hard_negative" and _AI_WORDS.search(out):
        return None
    return out


def jobs(n_clean: int, n_hard: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    out = []
    for kind, n in (("clean", n_clean), ("hard_negative", n_hard)):
        for i in range(n):
            source = rng.choice(list(TOPICS))
            out.append({"id": f"{kind}-{i}", "kind": kind, "source": source,
                        "topic": rng.choice(TOPICS[source])})
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-clean", type=int, default=1500)
    ap.add_argument("--n-hard", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()

    provider = make_provider(load_config().provider)
    provider.temperature = 0.9
    OUT.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if OUT.exists():
        done = {r["id"] for r in read_jsonl(OUT)}

    todo = [j for j in jobs(args.n_clean, args.n_hard, args.seed) if j["id"] not in done]
    print(f"{len(done)} done, {len(todo)} to go")
    with OUT.open("a", encoding="utf-8") as f:
        for n, job in enumerate(todo, 1):
            template = CLEAN_PROMPT if job["kind"] == "clean" else HARD_PROMPT
            prompt = template.format(source=job["source"], topic=job["topic"])
            try:
                text = clean_output(provider.complete([{"role": "user", "content": prompt}], max_tokens=500),
                                    job["kind"])
            except LLMError as e:
                print(f"skip {job['id']}: {e}")
                continue
            if text is None:
                print(f"rejected {job['id']} (too short or mentions AI); re-run to retry it")
                continue
            f.write(json.dumps({**job, "text": text}) + "\n")
            f.flush()
            if n % 50 == 0:
                print(f"{n}/{len(todo)}")


if __name__ == "__main__":
    main()
