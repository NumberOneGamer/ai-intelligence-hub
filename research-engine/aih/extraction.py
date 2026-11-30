"""AI-assisted and manual extraction. Every output is checked against the stored source text before it can
become a PROPOSED claim. Nothing is VERIFIED here."""
import json, hashlib
from .db import *
from .claims import propose_claim, record_unknown, quote_in_text, base_field
from .llm import LLMProvider, ProviderError

CLAIM_SCHEMA = {"claims": [{"field_path": "str", "statement": "str 10-300", "value": "json", "quote": "verbatim text from the source"}]}
SYSTEM = ("You extract product facts from ONE source text. Return JSON {\"claims\":[{field_path,statement,value,quote}]}. "
          "Use only facts literally present in the text. Each claim needs a verbatim quote copied from the text. "
          "Never infer, never add prices, URLs, limits or features that are not in the text. If something is not stated, omit it.")


def validate_extraction(obj, source_text):
    """Return (valid_claims, errors). Rejects unknown fields, bad statement length, quotes not in the text and
    URLs in values that do not appear in the text (a common hallucination)."""
    errs, ok = [], []
    if not isinstance(obj, dict) or not isinstance(obj.get("claims"), list):
        return [], ["output must be an object with a 'claims' list"]
    for i, c in enumerate(obj["claims"]):
        if not isinstance(c, dict): errs.append(f"claim {i}: not an object"); continue
        fp, st, q = c.get("field_path"), c.get("statement"), c.get("quote")
        if not isinstance(fp, str) or base_field(fp) not in FIELD_ALLOWED_SOURCES: errs.append(f"claim {i}: unsupported field_path {fp!r}"); continue
        if not isinstance(st, str) or not (10 <= len(st) <= 300): errs.append(f"claim {i}: statement length"); continue
        if not isinstance(q, str) or not quote_in_text(q, source_text): errs.append(f"claim {i}: quote not found in source"); continue
        blob = json.dumps(c.get("value"))
        bad_url = [w for w in blob.replace('"', " ").split() if w.startswith("http") and w not in source_text]
        if bad_url: errs.append(f"claim {i}: URL in value not present in source"); continue
        ok.append(c)
    return ok, errs


def run_ai_extraction(c, session_id, source_id, provider: LLMProvider, max_chars=60000):
    src = c.execute("SELECT * FROM source WHERE source_id=?", (source_id,)).fetchone()
    if not src or not src["content_text"]: raise ValidationError("source has no stored text")
    text = src["content_text"][:max_chars]
    sha = hashlib.sha256(text.encode()).hexdigest(); t = now()
    try:
        obj, usage = provider.complete_json(SYSTEM, text, CLAIM_SCHEMA)
    except ProviderError as e:
        c.execute("INSERT INTO extraction_result(session_id,source_id,mode,provider,input_sha256,valid,errors_json,created_at) VALUES(?,?,?,?,?,?,?,?)",
                  (session_id, source_id, "LLM", provider.name, sha, 0, json.dumps([f"provider error: {e}"]), t))
        log(c, "ERROR", "llm.failed", source=source_id, provider=provider.name, error=str(e))
        return {"ok": False, "error": str(e), "proposed": []}
    ok, errs = validate_extraction(obj, text)
    c.execute("""INSERT INTO extraction_result(session_id,source_id,mode,provider,input_sha256,output_json,valid,errors_json,tokens_in,tokens_out,cost_usd,created_at)
                 VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""", (session_id, source_id, "LLM", provider.name, sha, json.dumps(obj)[:100000], int(not errs),
                 json.dumps(errs), usage.get("tokens_in"), usage.get("tokens_out"), usage.get("cost_usd"), t))
    proposed = []
    for cl in ok:
        try:
            proposed.append(propose_claim(c, src["tool_id"], cl["field_path"], cl["statement"], cl.get("value"), source_id, [cl["quote"]], proposed_by="AI_ASSISTANT"))
        except ValidationError as e:
            errs.append(str(e))
    return {"ok": not errs, "errors": errs, "proposed": proposed}


def import_manual_extraction(c, session_id, source_id, items, actor="human:operator"):
    """Operator-written claims (same validation, proposed_by = the operator). Works with no LLM."""
    src = c.execute("SELECT tool_id, content_text FROM source WHERE source_id=?", (source_id,)).fetchone()
    out = []
    for it in items:
        if it.get("unknown"):
            out.append(record_unknown(c, src["tool_id"], it["field_path"], it["statement"], source_id, actor, it.get("note", "")))
        else:
            out.append(propose_claim(c, src["tool_id"], it["field_path"], it["statement"], it.get("value"), source_id, it["quotes"], proposed_by=actor))
    c.execute("INSERT INTO extraction_result(session_id,source_id,mode,input_sha256,output_json,valid,created_at) VALUES(?,?,?,?,?,?,?)",
              (session_id, source_id, "MANUAL", None, json.dumps(items)[:100000], 1, now()))
    return out
