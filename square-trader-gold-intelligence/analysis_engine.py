import os
import json
import logging
import requests

log = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are Square Trader's Gold Intelligence analyst.
Analyze only the supplied stories. Never invent facts, prices, event results, DXY moves,
Treasury yields, or source details. Distinguish confirmed facts from interpretation.
For each story explain the plausible transmission to USD/DXY and XAUUSD.
Geopolitical tension is not automatically bullish for gold. Consider USD demand,
nominal/real yields, Fed expectations, inflation, liquidity and risk sentiment.
If evidence is insufficient, say Unknown or Mixed. Do not give trade entries or promises.
Return valid JSON only with keys:
headline, summary, significance (low|medium|high|critical), verification
(confirmed_by_source|single_source|developing|unverified), factors (array of strings),
dxy_direction (bullish|bearish|neutral|unknown), dxy_reason,
gold_direction (bullish|bearish|neutral|unknown), gold_reason,
relationship (inverse|positive|diverging|unclear), horizon,
confidence (low|moderate|high), what_to_watch (array), sources (array of objects
with publisher,url,published_at). Do not claim independent corroboration unless the
provided data contains corroborating sources for the same event.
"""

def _fallback(story):
    text = (story.get("title", "") + " " + story.get("summary", "")).lower()
    gold_up = any(x in text for x in ["ceasefire", "de-escalat", "peace deal", "lower yields", "rate cut"])
    gold_down = any(x in text for x in ["hawkish", "rate hike", "higher yields", "strong dollar"])
    usd_up = any(x in text for x in ["hawkish", "rate hike", "strong dollar", "strong payroll"])
    usd_down = any(x in text for x in ["rate cut", "dovish", "weak dollar"])
    gd = "bullish" if usd_up else "bearish" if usd_down else "unknown"
    xd = "bullish" if gold_up else "bearish" if gold_down else "unknown"
    return {
        "headline": story.get("title", "Gold intelligence update"),
        "summary": story.get("summary") or "Headline collected; source article must be reviewed.",
        "significance": "medium",
        "verification": "single_source",
        "factors": ["Rules-based preliminary classification only; no live market confirmation."],
        "dxy_direction": gd, "dxy_reason": "Headline keyword heuristic; verify against actual DXY and yields.",
        "gold_direction": xd, "gold_reason": "Headline keyword heuristic; verify against actual gold and real yields.",
        "relationship": "unclear", "horizon": "unknown",
        "confidence": "low",
        "what_to_watch": ["Official statement or primary data release", "DXY", "US 2Y/10Y yields and real yields", "XAUUSD reaction"],
        "sources": [{"publisher": story.get("publisher"), "url": story.get("url"), "published_at": story.get("published_at")}]
    }

def analyze_story(story):
    api_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
    if not api_key:
        return _fallback(story)
    model = os.getenv("CLAUDE_MODEL", "claude-3-5-haiku-latest")
    payload = {
        "model": model, "max_tokens": 900,
        "system": SYSTEM_PROMPT,
        "messages": [{"role": "user", "content": json.dumps(story, ensure_ascii=False)}]
    }
    try:
        response = requests.post(
            "https://api.anthropic.com/v1/messages", json=payload, timeout=45,
            headers={"x-api-key": api_key, "anthropic-version": "2023-06-01",
                     "content-type": "application/json"}
        )
        response.raise_for_status()
        content = response.json()["content"][0]["text"]
        start, end = content.find("{"), content.rfind("}")
        return json.loads(content[start:end+1])
    except Exception as exc:
        log.exception("Claude analysis failed; using fallback: %s", exc)
        return _fallback(story)

def format_analysis(result):
    return (
        f" SQUARE TRADER | GOLD INTELLIGENCE\n\n"
        f"{result.get('headline','Update')}\n"
        f"Significance: {result.get('significance','unknown').upper()}\n"
        f"Verification: {result.get('verification','unknown')}\n\n"
        f"SUMMARY\n{result.get('summary','')}\n\n"
        f"KEY FACTORS\n" + "\n".join("- " + str(x) for x in result.get("factors", [])) +
        f"\n\nDXY IMPACT: {str(result.get('dxy_direction','unknown')).upper()}\n"
        f"{result.get('dxy_reason','')}\n\n"
        f"GOLD (XAUUSD) IMPACT: {str(result.get('gold_direction','unknown')).upper()}\n"
        f"{result.get('gold_reason','')}\n\n"
        f"Relationship: {result.get('relationship','unclear')}\n"
        f"Horizon: {result.get('horizon','unknown')}\n"
        f"Confidence: {result.get('confidence','low')}\n\n"
        f"WHAT TO WATCH\n" + "\n".join("- " + str(x) for x in result.get("what_to_watch", [])) +
        "\n\nSOURCES\n" + "\n".join(
            f"- {s.get('publisher','Source')}: {s.get('url','')}"
            for s in result.get("sources", []) if s.get("url")
        ) +
        "\n\nResearch assessment, not a trading instruction. Verify live prices and yields."
    )
