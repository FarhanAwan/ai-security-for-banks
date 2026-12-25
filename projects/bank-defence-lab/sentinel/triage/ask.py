"""One small interface to any model:  ask(prompt) -> text.

Nothing real is ever chosen by itself, also when a key happens to lie on this computer. You must name the model:

    SENTINEL_MODEL = fake:good            a FAKE. It is a few lines of Python and says nothing about real models. See fake.py
    SENTINEL_MODEL = claude:<model>       needs ANTHROPIC_API_KEY
    SENTINEL_MODEL = gemini:<model>       needs GEMINI_API_KEY

A real model means: the prompt leaves this computer, and it costs money. The lab only sends invented data.
The rest of Sentinel knows only ask(). Another model is one more function here, and nothing else changes.
"""
import json
import os
import sys
import urllib.error
import urllib.request

from sentinel.triage import fake


class NoAnswer(Exception):
    """No model chosen, no key, time over, refused, or an answer in an unknown form. The case goes to a person."""


def post(url, headers, body, seconds=60):
    request = urllib.request.Request(url, json.dumps(body).encode(), {"content-type": "application/json", **headers})
    try:
        with urllib.request.urlopen(request, timeout=seconds) as r:
            return json.loads(r.read(1_000_000))
    except urllib.error.HTTPError as e:
        raise NoAnswer(f"the model's service answered {e.code}") from None
    except (OSError, ValueError) as e:                      # no network, time over, no JSON
        raise NoAnswer(f"nothing usable came back ({type(e).__name__})") from None


def need(name):
    if not os.environ.get(name): raise NoAnswer(f"{name} is not set")
    return os.environ[name]


def claude(model, base="https://api.anthropic.com"):
    def ask(prompt):
        d = post(base + "/v1/messages", {"x-api-key": need("ANTHROPIC_API_KEY"), "anthropic-version": "2026-10-21"},
                 {"model": model, "max_tokens": 16000, "messages": [{"role": "user", "content": prompt}]})
        if d.get("stop_reason") != "end_turn": raise NoAnswer(f"the model stopped early ({d.get('stop_reason')})")
        return "".join(part.get("text", "") for part in d.get("content", []) if part.get("type") == "text")
    return ask


def gemini(model, base="https://generativelanguage.googleapis.com"):
    def ask(prompt):
        d = post(f"{base}/v1beta/models/{model}:generateContent", {"x-goog-api-key": need("GEMINI_API_KEY")}, {"contents": [{"parts": [{"text": prompt}]}]})
        try:
            return "".join(part.get("text", "") for part in d["candidates"][0]["content"]["parts"])
        except (KeyError, IndexError, TypeError):
            raise NoAnswer("the model's answer has an unknown form") from None
    return ask


def choose(setting=None):
    """Returns (name, ask). The name is stored with every finding, so a fake can never pass as a model later."""
    setting = setting or os.environ.get("SENTINEL_MODEL", "")
    kind, _, model = setting.partition(":")
    if kind == "fake" and model in fake.FAKES: return "fake-" + model, fake.FAKES[model]
    if kind in ("claude", "gemini") and model:
        print(f"REAL MODEL {model}: the prompts leave this computer and cost money.", file=sys.stderr)
        return model, {"claude": claude, "gemini": gemini}[kind](model)
    raise NoAnswer("no model chosen. Set SENTINEL_MODEL, for example fake:good (fakes: " + ", ".join(fake.FAKES) + ")")
