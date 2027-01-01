"""One small interface to any model:  ask(prompt) -> text.

Nothing real is ever chosen by itself, also when a key happens to lie on this computer. You must name the model:

    SENTINEL_MODEL = fake:good            a FAKE. It is a few lines of Python and says nothing about real models. See fake.py
    SENTINEL_MODEL = claude:<model>       needs ANTHROPIC_API_KEY
    SENTINEL_MODEL = gemini:<model>       needs GEMINI_API_KEY
    SENTINEL_MODEL = local:<model>        an open model on an address of your own. Needs SENTINEL_LOCAL_URL, see below

claude and gemini mean: the prompt leaves this computer, and it costs money. The lab only sends invented data.

local means: a program that speaks the OpenAI-style interface (llama-server of llama.cpp, Ollama, vLLM) runs somewhere, and you say where.
There is no address that we try by ourselves:

    SENTINEL_LOCAL_URL = http://127.0.0.1:8080      the address, with or without /v1 at the end. Must be there
    SENTINEL_LOCAL_SECONDS = 300                    how long we wait for one answer. A slow processor needs minutes
    SENTINEL_LOCAL_MAX_TOKENS = 1024                the longest answer that we allow
    SENTINEL_LOCAL_KEY = ...                        only if your server asks for a key. It is sent, never printed

If the address is this computer, the prompts stay here. If it is another one (a notebook in a cloud, a server of the bank), they go there.

The rest of Sentinel knows only ask(). Another model is one more function here, and nothing else changes.
"""
import http.client
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

from sentinel.triage import fake

HERE = ("127.0.0.1", "localhost", "::1")        # names of this computer. Every other host is "somewhere else"


class NoAnswer(Exception):
    """No model chosen, no key, time over, refused, or an answer in an unknown form. The case goes to a person."""


def post(url, headers, body, seconds=60, proxy=True):
    """proxy=False: straight to the address, also when this computer is set up to send web traffic through a proxy."""
    request = urllib.request.Request(url, json.dumps(body).encode(), {"content-type": "application/json", **headers})
    opener = urllib.request.build_opener(*([] if proxy else [urllib.request.ProxyHandler({})]))
    try:
        with opener.open(request, timeout=seconds) as r:
            return json.loads(r.read(1_000_000))
    except urllib.error.HTTPError as e:
        e.close()
        raise NoAnswer(f"the model's service answered {e.code}") from None
    except (OSError, ValueError, http.client.HTTPException) as e:      # no network, time over, no JSON, no HTTP at all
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


def local(model, base, seconds=300, most=1024, key="", proxy=True):
    """An open model behind the OpenAI-style interface. base is the address without /v1."""
    def ask(prompt):
        d = post(base + "/v1/chat/completions", {"authorization": "Bearer " + key} if key else {},
                 {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0, "max_tokens": most}, seconds, proxy)
        try: choice = d["choices"][0]; text = choice["message"]["content"]       # a model that "thinks" may also send reasoning_content. That is not the answer
        except (KeyError, IndexError, TypeError): raise NoAnswer("the model's answer has an unknown form") from None
        if choice.get("finish_reason") != "stop": raise NoAnswer(f"the model stopped early ({choice.get('finish_reason')})")
        if not isinstance(text, str) or not text.strip(): raise NoAnswer("the model's answer is empty")
        return text
    return ask


def own_address():
    """SENTINEL_LOCAL_URL -> (the address without /v1, the host, is the host this computer?). Never a guess: no setting, no address."""
    raw = os.environ.get("SENTINEL_LOCAL_URL", "").strip().rstrip("/")
    if not raw: raise NoAnswer("SENTINEL_LOCAL_URL is not set. local: needs the address of your own model, for example http://127.0.0.1:8080")
    if raw.endswith("/v1"): raw = raw[:-3].rstrip("/")
    try: u = urllib.parse.urlsplit(raw); u.port                                  # .port raises for a port that is no number
    except ValueError: u = None
    if not u or u.scheme not in ("http", "https") or not u.hostname or "@" in u.netloc or u.query or u.fragment:
        raise NoAnswer("SENTINEL_LOCAL_URL must be an address like http://127.0.0.1:8080")
    return raw, u.hostname, u.hostname in HERE


def number(name, usual):
    try: n = int(os.environ.get(name) or usual)
    except ValueError: n = 0
    if n < 1: raise NoAnswer(f"{name} must be a whole number above 0")
    return n


def tag(model):
    """The name that is stored with a finding. A finding allows small letters, digits and . _ - only, and 41 characters."""
    return ("local-" + re.sub(r"[^a-z0-9._-]", "-", model.lower()))[:41]


def choose(setting=None):
    """Returns (name, ask). The name is stored with every finding, so a fake can never pass as a model later."""
    setting = setting or os.environ.get("SENTINEL_MODEL", "")
    kind, _, model = setting.partition(":")
    if kind == "fake" and model in fake.FAKES: return "fake-" + model, fake.FAKES[model]
    if kind in ("claude", "gemini") and model and not model.startswith(("fake-", "local-")):      # these two beginnings belong to the other kinds
        print(f"REAL MODEL {model}: the prompts leave this computer and cost money.", file=sys.stderr)
        return model, {"claude": claude, "gemini": gemini}[kind](model)
    if kind == "local" and model:
        base, host, here = own_address()
        seconds, most = number("SENTINEL_LOCAL_SECONDS", 300), number("SENTINEL_LOCAL_MAX_TOKENS", 1024)
        where = "the prompts go to this computer only, unless a tunnel listens at that address." if here else \
                f"the prompts leave this computer and go to {host}" + (", readable on the way (http, not https)." if base.lower().startswith("http:") else ".")
        print(f"REAL MODEL {model} at {host}: {where}", file=sys.stderr)
        return tag(model), local(model, base, seconds, most, os.environ.get("SENTINEL_LOCAL_KEY", ""), proxy=not here)
    raise NoAnswer("no model chosen. Set SENTINEL_MODEL, for example fake:good (fakes: " + ", ".join(fake.FAKES) + "), or local:<model> with SENTINEL_LOCAL_URL")
