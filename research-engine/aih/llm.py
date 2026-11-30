"""Provider-independent LLM interface. The engine works without any provider (NullProvider).
Credentials come from the environment only. A spending cap is mandatory: with no AIH_LLM_MAX_USD set, no paid
call is made (docs/03-ai-research-engine/05)."""
import json, math, os, time, urllib.request, urllib.error


class ProviderError(Exception):
    pass


class LLMProvider:
    name = "base"
    def complete_json(self, system: str, user: str, schema: dict, timeout: int = 60):
        """Return (parsed_json, usage) where usage = {tokens_in, tokens_out, cost_usd or None}."""
        raise NotImplementedError


class NullProvider(LLMProvider):
    name = "none"
    def complete_json(self, system, user, schema, timeout=60):
        raise ProviderError("no LLM provider configured; use manual extraction")


class MockProvider(LLMProvider):
    """Test double: returns queued responses (dict/str) or raises queued exceptions."""
    name = "mock"
    def __init__(self, responses):
        self.responses = list(responses); self.calls = 0
    def complete_json(self, system, user, schema, timeout=60):
        self.calls += 1
        r = self.responses.pop(0)
        if isinstance(r, Exception): raise r
        return (json.loads(r) if isinstance(r, str) else r), {"tokens_in": 0, "tokens_out": 0, "cost_usd": 0.0}


class OpenAICompatibleProvider(LLMProvider):
    """Any chat-completions style endpoint. Configure with AIH_LLM_BASE_URL, AIH_LLM_API_KEY, AIH_LLM_MODEL,
    AIH_LLM_MAX_USD, optional AIH_LLM_PRICE_IN_PER_MTOK / AIH_LLM_PRICE_OUT_PER_MTOK. Not exercised against a real
    endpoint in Phase 3 (NOT VERIFIED live); tested with an injected transport only."""
    name = "openai-compatible"
    def __init__(self, env=None, transport=None):
        env = os.environ if env is None else env
        self.base = env.get("AIH_LLM_BASE_URL"); self.key = env.get("AIH_LLM_API_KEY"); self.model = env.get("AIH_LLM_MODEL")
        if not (self.base and self.key and self.model):
            raise ProviderError("missing AIH_LLM_BASE_URL / AIH_LLM_API_KEY / AIH_LLM_MODEL")
        if not self.base.startswith("https://"): raise ProviderError("base URL must be https")
        try: self.cap = float(env.get("AIH_LLM_MAX_USD", ""))
        except ValueError: raise ProviderError("AIH_LLM_MAX_USD must be set to a number (spending cap in USD) before any paid call")
        if not (math.isfinite(self.cap) and self.cap > 0):      # Phase 8 finding P8-F06: nan/inf/negative caps disabled the limit
            raise ProviderError("AIH_LLM_MAX_USD must be a finite number greater than 0")
        self.p_in = float(env.get("AIH_LLM_PRICE_IN_PER_MTOK", "nan")); self.p_out = float(env.get("AIH_LLM_PRICE_OUT_PER_MTOK", "nan"))
        self.spent = 0.0; self.transport = transport or self._http; self.retries = 2

    def _http(self, url, payload, headers, timeout):
        req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read(5_000_000))

    def complete_json(self, system, user, schema, timeout=60):
        if self.spent >= self.cap: raise ProviderError("spending cap reached")
        payload = {"model": self.model, "response_format": {"type": "json_object"},
                   "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        headers = {"Authorization": "Bearer " + self.key, "Content-Type": "application/json"}
        last = None
        for attempt in range(self.retries + 1):
            try:
                data = self.transport(self.base.rstrip("/") + "/chat/completions", payload, headers, timeout)
                text = data["choices"][0]["message"]["content"]
                u = data.get("usage") or {}
                ti, to = u.get("prompt_tokens"), u.get("completion_tokens")
                cost = None
                if ti is not None and to is not None and self.p_in == self.p_in and self.p_out == self.p_out:
                    cost = (ti * self.p_in + to * self.p_out) / 1e6
                    if cost < 0: cost = self.cap       # a negative price must never refund the budget
                    self.spent += cost
                else:
                    self.spent = self.cap              # unknown cost: fail closed, the cap is treated as used (P8-F06)
                return json.loads(text), {"tokens_in": ti, "tokens_out": to, "cost_usd": cost}
            except (urllib.error.URLError, TimeoutError, KeyError, ValueError, json.JSONDecodeError) as e:
                last = type(e).__name__          # never include headers or keys in errors
                time.sleep(min(2 ** attempt, 4) if self.transport == self._http else 0)
        raise ProviderError(f"provider failed after {self.retries + 1} attempts: {last}")
