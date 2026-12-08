#!/usr/bin/env python3
"""
TrustPacket CLI & MCP Server (Zero-Dependency Python 3)
Auto-fill enterprise security questionnaires (.csv/.xlsx) grounded in your
SECURITY.md / security docs with verbatim source citations and strict
NEEDS_HUMAN safeguards via https://norynta.com/trust.

Copyright (c) 2026 Norynta, Inc. (MIT License)
"""

import argparse
import csv
import io
import json
import os
import sys
import urllib.error
import urllib.request

DEFAULT_BASE_URL = os.environ.get("TRUSTPACKET_BASE_URL", "https://norynta.com/trust").rstrip("/")
DEAL_PASS_URL = "https://buy.stripe.com/28EfZgdN1gvs4Ol0tD4ko00"
PRO_URL = "https://buy.stripe.com/aFa00icIX4MKdkR1xH4ko01"


def http_json(url: str, payload: dict | None = None, api_key: str = "") -> dict:
    headers = {"Accept": "application/json", "User-Agent": "trustpacket-cli/0.1.0"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    data = None
    method = "GET"
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
        method = "POST"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {e.code} from {url}: {body[:400]}") from e


def read_questions_csv(path: str) -> list[dict]:
    rows = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader, start=1):
            q = (
                row.get("Question")
                or row.get("question")
                or row.get("Control Question")
                or next((v for k, v in row.items() if v and "question" in k.lower()), "")
            )
            if q and q.strip():
                rows.append({
                    "id": row.get("ID") or row.get("Control ID") or f"Q-{idx:02d}",
                    "domain": row.get("Domain") or row.get("CCM Domain") or row.get("Section") or "General",
                    "question": q.strip(),
                    "raw": row,
                })
    return rows


def call_autofill(base_url: str, kb_text: str, questions: list[dict], api_key: str = "", kb_name: str = "SECURITY.md", filename: str = "questionnaire.csv") -> dict:
    payload = {
        "filename": filename,
        "docs": [{"name": kb_name, "content": kb_text}],
        "questions": [{"id": q["id"], "domain": q["domain"], "question": q["question"]} for q in questions],
    }
    return http_json(f"{base_url}/api/autofill", payload=payload, api_key=api_key)


def cmd_fill(args: argparse.Namespace) -> int:
    with open(args.kb, encoding="utf-8") as f:
        kb_text = f.read()
    questions = read_questions_csv(args.questionnaire)
    if not questions:
        print("Error: no questions found in CSV.", file=sys.stderr)
        return 1
    result = call_autofill(
        args.base_url,
        kb_text,
        questions,
        api_key=args.api_key or "",
        kb_name=os.path.basename(args.kb),
        filename=os.path.basename(args.questionnaire),
    )
    answers = result.get("rows") or result.get("answers") or result.get("results") or []

    fieldnames = ["ID", "Domain", "Question", "Answer Status", "Response", "Evidence / Source Citation", "Confidence"]
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for a in answers:
            writer.writerow({
                "ID": a.get("id", ""),
                "Domain": a.get("domain", ""),
                "Question": a.get("question", ""),
                "Answer Status": a.get("status", "NEEDS_HUMAN"),
                "Response": a.get("answer", a.get("response", "")),
                "Evidence / Source Citation": a.get("citation", ""),
                "Confidence": a.get("confidence", ""),
            })

    print(f"Wrote {len(answers)} filled rows to {args.out}")
    if result.get("truncated") or len(answers) < len(questions):
        print(
            f"Note: Free preview filled {len(answers)}/{len(questions)} rows. "
            f"Unlock unlimited rows + NDA Trust Center:\n"
            f"  $199 One-Time Deal Pass: {DEAL_PASS_URL}\n"
            f"  $499/mo Pro (Unlimited): {PRO_URL}"
        )
    return 0


def cmd_mcp(args: argparse.Namespace) -> int:
    """Minimal stdio MCP JSON-RPC 2.0 server exposing TrustPacket tools."""
    tools = [
        {
            "name": "autofill_security_questionnaire",
            "description": "Auto-fill security questionnaire questions grounded in provided SECURITY.md / policy text with verbatim citations and strict NEEDS_HUMAN refusal.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "knowledge_base": {"type": "string", "description": "Your security policy / SECURITY.md text"},
                    "questions": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of security questionnaire questions to answer"
                    }
                },
                "required": ["knowledge_base", "questions"]
            }
        },
        {
            "name": "get_trustpacket_pricing",
            "description": "Return TrustPacket live self-serve pricing and Stripe Checkout URLs.",
            "inputSchema": {"type": "object", "properties": {}}
        }
    ]

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        req_id = msg.get("id")
        method = msg.get("method", "")
        if method == "initialize":
            resp = {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "trustpacket-mcp", "version": "0.1.0"},
                },
            }
        elif method == "tools/list":
            resp = {"jsonrpc": "2.0", "id": req_id, "result": {"tools": tools}}
        elif method == "tools/call":
            params = msg.get("params", {})
            name = params.get("name")
            arguments = params.get("arguments", {})
            try:
                if name == "get_trustpacket_pricing":
                    text = json.dumps({
                        "product": "TrustPacket by Norynta, Inc.",
                        "url": args.base_url,
                        "free_preview": "10 rows free in browser/CLI",
                        "deal_pass_199_usd": DEAL_PASS_URL,
                        "pro_499_usd_monthly": PRO_URL,
                    }, indent=2)
                elif name == "autofill_security_questionnaire":
                    qs = [{"id": f"Q-{i+1:02d}", "domain": "General", "question": q} for i, q in enumerate(arguments.get("questions", []))]
                    res = call_autofill(args.base_url, arguments.get("knowledge_base", ""), qs, api_key=os.environ.get("TRUSTPACKET_API_KEY", ""))
                    text = json.dumps(res, indent=2)
                else:
                    raise ValueError(f"Unknown tool: {name}")
                resp = {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": text}]}}
            except Exception as exc:
                resp = {"jsonrpc": "2.0", "id": req_id, "result": {"isError": True, "content": [{"type": "text", "text": str(exc)}]}}
        elif req_id is not None:
            resp = {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}
        else:
            continue
        sys.stdout.write(json.dumps(resp) + "\n")
        sys.stdout.flush()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="trustpacket", description="TrustPacket CLI & MCP Server by Norynta, Inc.")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help="TrustPacket base URL (default: https://norynta.com/trust)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_fill = sub.add_parser("fill", help="Auto-fill a CSV security questionnaire from a knowledge-base doc")
    p_fill.add_argument("--kb", required=True, help="Path to SECURITY.md or policy text file")
    p_fill.add_argument("--questionnaire", required=True, help="Path to input CSV questionnaire")
    p_fill.add_argument("--out", default="trustpacket-filled.csv", help="Output CSV path")
    p_fill.add_argument("--api-key", default=os.environ.get("TRUSTPACKET_API_KEY", ""), help="Optional paid token")
    p_fill.set_defaults(func=cmd_fill)

    p_mcp = sub.add_parser("mcp", help="Run TrustPacket stdio MCP server for Claude Desktop / Cursor")
    p_mcp.set_defaults(func=cmd_mcp)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
