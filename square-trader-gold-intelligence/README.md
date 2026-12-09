# Square Trader — Gold Intelligence (MVP)

A zero-budget-first research and alerting foundation for XAUUSD and DXY.

## What this version does
- Pulls geopolitical, macroeconomic and central-bank headlines from public RSS feeds.
- Queries the free GDELT DOC API for recent gold/USD/Fed/geopolitical coverage.
- Deduplicates stories using a persistent `data/state.json`.
- Produces an impact assessment for DXY and XAUUSD.
- Sends high-priority alerts and a daily report through WhatsApp Cloud API.
- Supports Claude API analysis if `ANTHROPIC_API_KEY` is configured.
- Falls back to a transparent rules-based assessment if no paid AI API is configured.

## Important zero-budget limitations
- Claude API is not free. The Claude integration is optional.
- WhatsApp Cloud API requires a Meta developer/business setup and a valid access token/phone-number ID. Messaging eligibility, templates and charges depend on Meta's current rules and your account.
- GitHub Actions can run scheduled jobs for free within applicable usage limits, but it is not a guaranteed always-on 24/7 server. Scheduled workflows can be delayed.
- This MVP checks sources on a schedule; it does not guarantee every breaking story is detected.
- Free news feeds and APIs can change, rate-limit or become unavailable.

For a strict $0 setup, leave the Claude key blank and use the rules-based mode. If you cannot configure WhatsApp credentials, the workflow still runs and prints reports in its logs, but it cannot send WhatsApp messages.

## Quick start
1. Create a GitHub repository and upload this project.
2. In GitHub: Settings → Secrets and variables → Actions → New repository secret, add:
   - `WHATSAPP_TOKEN`
   - `WHATSAPP_PHONE_NUMBER_ID`
   - `WHATSAPP_TO` (recipient number in international format, digits only)
   - Optional: `ANTHROPIC_API_KEY`
3. Enable Actions for the repository.
4. Run **Gold Intelligence Monitor** manually once from Actions → Run workflow.
5. Scheduled checks run every 15 minutes. Daily report runs at 02:00 UTC (07:00 Pakistan time).

## Optional local test
Python 3.11+:
```bash
pip install -r requirements.txt
python app.py --once
python app.py --daily
```

## WhatsApp setup notes
Create a Meta developer app, add the WhatsApp product, configure a WhatsApp Business phone number, and obtain the Cloud API access token and phone number ID. Add the secrets to GitHub Actions. Do not paste tokens into source code or commit them.

The WhatsApp Cloud API may require approved message templates for business-initiated messages outside the customer-service window. This MVP uses a simple text message request; if Meta rejects it, configure and implement an approved template for your account.

## Analysis methodology
The report distinguishes:
- **Reported fact:** headline and source.
- **Interpretation:** possible transmission mechanism.
- **Market direction:** bullish/bearish/neutral assessment.
- **Confidence:** based on source quality and corroboration, not a promise of predictive accuracy.

The rules-based fallback is deliberately conservative. It does not infer live DXY or Treasury-yield movements from headlines. Connect market-price/yield feeds before treating those as confirmed market moves.

## Project structure
- `app.py` — collection, analysis, deduplication, WhatsApp delivery
- `sources.py` — RSS and GDELT collection
- `analysis_engine.py` — Claude adapter and rules-based fallback
- `whatsapp.py` — WhatsApp Cloud API sender
- `.github/workflows/monitor.yml` — scheduled cloud execution
- `data/state.json` — deduplication state
