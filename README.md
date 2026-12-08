# TrustPacket CLI, GitHub Action & MCP Server

[![TrustPacket Live](https://img.shields.io/badge/Live%20App-norynta.com%2Ftrust-10b981?style=flat-square)](https://norynta.com/trust)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square)](LICENSE)

Zero-dependency Python 3 CLI, GitHub Action, and **Model Context Protocol (MCP)** server for **[TrustPacket by Norynta, Inc.](https://norynta.com/trust)** — auto-fill enterprise security questionnaires (**SIG Lite**, **CAIQ v4**, **VSAQ**, custom CSV/XLSX) grounded in your repo's `SECURITY.md` with verbatim source citations and strict `NEEDS_HUMAN` safeguards.

## Why TrustPacket?
- **No $15k/yr Annual Contract:** Free 10-row live preview -> **$199 One-Time Deal Pass** ([Stripe Checkout](https://buy.stripe.com/28EfZgdN1gvs4Ol0tD4ko00)) or **$499/mo Pro** ([Stripe Checkout](https://buy.stripe.com/aFa00icIX4MKdkR1xH4ko01)).
- **Zero Hallucinations:** Every row returns `YES` / `NO` / `PARTIAL` / `NEEDS_HUMAN`, a verbatim citation from your uploaded docs, and a confidence score.
- **Instant NDA-Gated Trust Center:** Publish your security posture once at `https://norynta.com/trust/t/<slug>` with click-wrap NDA audit logs and an embeddable SVG badge (see Norynta's live example: [norynta.com/trust/t/norynta](https://norynta.com/trust/t/norynta)).

## Quickstart (CLI — Zero Dependencies)

```bash
curl -sSL https://raw.githubusercontent.com/norynta/trustpacket-cli/main/trustpacket.py -o trustpacket.py
python3 trustpacket.py fill \
  --kb SECURITY.md \
  --questionnaire sig-lite-25-starter.csv \
  --out sig-lite-filled.csv
```

Need starter SIG Lite / CAIQ v4 / VSAQ CSV templates? Grab them from [`norynta/security-questionnaire-templates`](https://github.com/norynta/security-questionnaire-templates).

## MCP Server (Claude Desktop / Cursor)

Add to your `claude_desktop_config.json` or Cursor MCP config (see [`examples/claude_desktop_config.json`](examples/claude_desktop_config.json)):

```json
{
  "mcpServers": {
    "trustpacket": {
      "command": "python3",
      "args": ["/path/to/trustpacket.py", "mcp"],
      "env": {
        "TRUSTPACKET_BASE_URL": "https://norynta.com/trust"
      }
    }
  }
}
```

Tools exposed:
- `autofill_security_questionnaire` — Grounds buyer questions against your `SECURITY.md` with verbatim citations and `NEEDS_HUMAN` refusal.
- `get_trustpacket_pricing` — Returns live self-serve pricing & Stripe Checkout URLs.

## GitHub Action

```yaml
- uses: norynta/trustpacket-cli@v0.1.0
  with:
    kb-file: SECURITY.md
    questionnaire-file: procurement/sig-lite.csv
    output-file: procurement/sig-lite-filled.csv
```

## License & Contact

MIT License · Built by **Norynta, Inc.** (US Delaware C-Corp) · Contact: `support@norynta.com`
