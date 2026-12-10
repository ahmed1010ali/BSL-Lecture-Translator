"""Allowlisted local-only providers. No proxy, redirects, downloads, tools or external fallback."""

import json
import time
import urllib.parse
import urllib.request

from django.conf import settings

from .schema import PAYLOAD_SCHEMA


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def local_request(base, path, body=None, timeout=3):
    parsed = urllib.parse.urlsplit(base)
    if (
        parsed.scheme != "http"
        or parsed.hostname
        not in {"localhost", "127.0.0.1", "::1", "llm", "ollama", "host.docker.internal"}
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or parsed.path not in ("", "/")
    ):
        raise ValueError("Only explicitly configured local model services are permitted")
    request = urllib.request.Request(
        base.rstrip("/") + path,
        data=json.dumps(body, sort_keys=True).encode() if body is not None else None,
        headers={"Content-Type": "application/json"},
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with opener.open(request, timeout=timeout) as response:
        data = response.read(1024 * 1024 + 1)
    if len(data) > 1024 * 1024:
        raise ValueError("Local model response exceeds bound")
    return json.loads(data)


class LocalProvider:
    def __init__(self, name):
        if name not in ("llama_cpp", "ollama"):
            raise ValueError("Unsupported local translation provider")
        self.name = name
        self.url = settings.TRANSLATION_LLM_URL if name == "llama_cpp" else settings.OLLAMA_URL

    def models(self):
        data = local_request(self.url, "/v1/models" if self.name == "llama_cpp" else "/api/tags")
        return (
            [item["id"] for item in data["data"]]
            if self.name == "llama_cpp"
            else [item["name"] for item in data["models"]]
        )

    def generate(self, model, system, prompt):
        if model not in self.models():
            raise ValueError("Requested model is not installed on the local provider")
        if len(system) + len(prompt) > 14000:
            raise ValueError("Explicit model context budget exceeded; shorten source/context")
        start = time.perf_counter()
        if self.name == "llama_cpp":
            result = local_request(
                self.url,
                "/v1/chat/completions",
                {
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0,
                    "seed": 42,
                    "max_tokens": 384,
                    "response_format": {
                        "type": "json_schema",
                        "json_schema": {
                            "name": "provisional_bsl",
                            "strict": True,
                            "schema": PAYLOAD_SCHEMA,
                        },
                    },
                },
                timeout=120,
            )
            text = result["choices"][0]["message"]["content"]
            reason = result["choices"][0].get("finish_reason")
            usage = result.get("usage", {})
        else:
            result = local_request(
                self.url,
                "/api/generate",
                {
                    "model": model,
                    "system": system,
                    "prompt": prompt,
                    "stream": False,
                    "format": PAYLOAD_SCHEMA,
                    "options": {"temperature": 0, "seed": 42, "num_predict": 384, "num_ctx": 4096},
                },
                timeout=120,
            )
            text, reason = result["response"], result.get("done_reason")
            usage = {
                "prompt_tokens": result.get("prompt_eval_count"),
                "completion_tokens": result.get("eval_count"),
            }
        if not isinstance(text, str) or len(text) > 16000:
            raise ValueError("Invalid bounded local model content")
        return {
            "raw_output": text,
            "finish_reason": reason,
            "usage": usage,
            "elapsed_seconds": time.perf_counter() - start,
            "model_version": model,
        }


def availability():
    result = {}
    for name in ("llama_cpp", "ollama"):
        try:
            result[name] = {
                "available": True,
                "models": LocalProvider(name).models(),
                "error": None,
            }
        except (OSError, ValueError, KeyError, TypeError):
            result[name] = {"available": False, "models": [], "error": "local_provider_unavailable"}
    result["manual"] = {"available": True, "models": [], "error": None}
    return result
