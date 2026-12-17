#!/usr/bin/env python3
"""Run the SaaSHub Software Scraper Apify Actor from the command line.

Standard library only. Prints software rows as JSON. Use --dry-run to see the
exact request and cost cap without making a paid call. By default the script
drops SaaSHub navigation, footer and article rows that the Actor returns before
the software cards, and merges the duplicate SaaSHub profile and vendor rows.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from urllib.parse import urlparse

ACTOR = "benthepythondev~saashub-software-scraper"
API_BASE = "https://api.apify.com/v2"
DEFAULT_URL = "https://www.saashub.com/best-crm-software"
PRICE_PER_RESULT_USD = 0.003
START_PRICE_USD = 0.00005
MAX_RESULTS_LIMIT = 1000
MAX_URLS = 50
RUN_MEMORY_MB = 512
GENERIC_TITLES = {"visit website", "save", "visit", "login", "register"}
PROFILE_RE = re.compile(r"^/([a-z0-9][a-z0-9-]*)-alternatives/?$", re.I)


def normalize_url(raw: str) -> str:
    url = (raw or "").strip()
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"--url must be an absolute http or https URL, got {raw!r}")
    return url


def build_payload(args: argparse.Namespace) -> dict:
    urls: list[str] = []
    for raw in getattr(args, "url", None) or []:
        url = normalize_url(raw)
        if url not in urls:
            urls.append(url)
    if not urls:
        urls = [DEFAULT_URL]
    if len(urls) > MAX_URLS:
        raise ValueError(f"the Actor schema accepts at most {MAX_URLS} searchUrls")
    if not 1 <= args.max_results <= MAX_RESULTS_LIMIT:
        raise ValueError(
            f"--max-results must be between 1 and {MAX_RESULTS_LIMIT} "
            "(the Actor clamps values to this range)"
        )
    return {"searchUrls": urls, "maxResults": args.max_results}


def cost_cap(payload: dict, max_charge_usd: float | None) -> float:
    if max_charge_usd is not None:
        if max_charge_usd <= 0:
            raise ValueError("--max-charge-usd must be greater than 0")
        return round(max_charge_usd, 5)
    estimate = len(payload["searchUrls"]) * payload["maxResults"] * PRICE_PER_RESULT_USD + START_PRICE_USD
    return round(max(START_PRICE_USD, estimate), 5)


def clean_title(title: object) -> str:
    text = " ".join(str(title or "").split()).strip()
    return re.sub(r"^\d+\.\s*", "", text)


def is_navigation_row(row: dict) -> bool:
    if row.get("status") == "no_results":
        return True
    url = str(row.get("url") or "").strip()
    if not url:
        return True
    parsed = urlparse(url)
    host = parsed.netloc.lower()
    raw_title = " ".join(str(row.get("title") or "").split()).strip()
    low_title = raw_title.lower()
    if not clean_title(raw_title):
        return True
    if low_title in GENERIC_TITLES or low_title.startswith("rating "):
        return True
    if host.endswith("saashub.com"):
        match = PROFILE_RE.match(parsed.path or "/")
        if not match:
            return True
        return match.group(1).lower().startswith("all-")
    if host == "chrome.google.com" or host == "vibevoted.com" or host.endswith(".vibevoted.com"):
        return True
    if host.endswith("typeform.com"):
        return True
    return False


def profile_slug(url: str) -> str | None:
    parsed = urlparse(url)
    match = PROFILE_RE.match(parsed.path or "/")
    return match.group(1).lower() if match else None


def software_rows(rows: list, contains: str = "") -> list:
    merged: dict[str, dict] = {}
    order: list[str] = []
    for row in rows:
        if is_navigation_row(row):
            continue
        title = clean_title(row.get("title"))
        url = str(row.get("url") or "")
        host = urlparse(url).netloc.lower()
        is_profile = host.endswith("saashub.com")
        key = re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()
        if not key:
            continue
        if key not in merged:
            entry = dict(row)
            entry["title"] = title
            entry["url"] = url
            entry["saashub_url"] = url if is_profile else None
            entry["vendor_url"] = None if is_profile else url
            entry["slug"] = profile_slug(url) if is_profile else None
            merged[key] = entry
            order.append(key)
            continue
        entry = merged[key]
        if is_profile:
            if not entry.get("saashub_url"):
                entry["saashub_url"] = url
            if not entry.get("slug"):
                entry["slug"] = profile_slug(url)
        else:
            if not entry.get("vendor_url"):
                entry["vendor_url"] = url
            entry["url"] = url
        if len(str(row.get("description") or "")) > len(str(entry.get("description") or "")):
            entry["description"] = row.get("description")

    out = []
    wanted = (contains or "").strip().lower()
    for key in order:
        entry = merged[key]
        if not entry.get("slug") and entry.get("saashub_url"):
            entry["slug"] = profile_slug(entry["saashub_url"])
        entry["url"] = entry.get("vendor_url") or entry.get("saashub_url") or entry.get("url")
        if wanted:
            hay = " ".join(str(entry.get(k) or "") for k in ("title", "description", "url", "slug")).lower()
            if wanted not in hay:
                continue
        out.append(entry)
    return out


def local_filters(rows: list, include_navigation: bool = False, contains: str = "") -> list:
    if include_navigation:
        wanted = (contains or "").strip().lower()
        if not wanted:
            return list(rows)
        kept = []
        for row in rows:
            hay = " ".join(str(row.get(k) or "") for k in ("title", "description", "url")).lower()
            if wanted in hay:
                kept.append(row)
        return kept
    return software_rows(rows, contains)


def run_request(payload: dict, cap: float, timeout: int, token: str,
                base: str = API_BASE) -> list:
    query = urllib.parse.urlencode({
        "timeout": timeout,
        "memory": RUN_MEMORY_MB,
        "maxTotalChargeUsd": cap,
    })
    url = f"{base}/acts/{ACTOR}/run-sync-get-dataset-items?{query}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "saashub-software-scraper-skill/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout + 30) as resp:
            body = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:600]
        raise RuntimeError(f"Apify API HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Apify API request failed: {exc.reason}") from exc
    data = json.loads(body) if body.strip() else []
    if not isinstance(data, list):
        raise RuntimeError(f"unexpected Apify response: {body[:400]}")
    return data


def parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Run the SaaSHub Software Scraper Apify Actor and print software rows as JSON.",
        epilog=(
            "Cost: $0.003 per returned result plus a $0.00005 Actor Start event on the Apify "
            "Free plan at 512 MB. The Actor pushes SaaSHub navigation rows before software "
            "cards, so maxResults below about 200 returns few or no software rows while every "
            "pushed row is still billed. The default here is 300 results per URL."
        ),
    )
    p.add_argument("--url", action="append", default=None,
                   help="SaaSHub category, best-of or alternatives URL. Repeat up to 50 times; "
                        "defaults to https://www.saashub.com/best-crm-software.")
    p.add_argument("--max-results", type=int, default=300,
                   help="Maximum rows per URL (1-1000, default 300 so software cards are reached).")
    p.add_argument("--contains", default="",
                   help="Local filter: keep rows whose title, description, URL or slug contains this text.")
    p.add_argument("--include-navigation", action="store_true",
                   help="Keep raw Actor rows including SaaSHub navigation, footer and article links.")
    p.add_argument("--max-charge-usd", type=float,
                   help="Explicit maxTotalChargeUsd cap. Default is URLs * maxResults * $0.003 + $0.00005.")
    p.add_argument("--timeout", type=int, default=300,
                   help="Apify run timeout in seconds (default 300).")
    p.add_argument("--token", default=None,
                   help="Apify API token. Defaults to the APIFY_TOKEN environment variable.")
    p.add_argument("--dry-run", action="store_true",
                   help="Print the request body and cost cap without calling Apify.")
    p.add_argument("--output", default=None,
                   help="Write the returned JSON rows to this file.")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        payload = build_payload(args)
        cap = cost_cap(payload, args.max_charge_usd)
        estimate = cost_cap(payload, None)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.dry_run:
        print(json.dumps({
            "dry_run": True,
            "actor": ACTOR,
            "body": payload,
            "max_total_charge_usd": cap,
            "estimated_cost_usd": estimate,
            "memory_mb": RUN_MEMORY_MB,
            "local_filters": {
                "software_only": not args.include_navigation,
                "contains": (args.contains or "").strip(),
            },
            "note": (
                "The Actor returns SaaSHub navigation rows first because its .com/ include "
                "pattern matches every saashub.com URL. On live pages checked 2026-12-17, "
                "software cards start around index 160 to 172 and page rows end around 264, "
                "and every pushed row is billed. maxResults below about 200 mostly returns "
                "navigation rows. The bundled local filter drops those rows and merges the "
                "duplicate SaaSHub profile and vendor rows after the paid call. An empty "
                "result still pushes one no_results row."
            ),
        }, indent=2))
        return 0

    token = args.token or os.environ.get("APIFY_TOKEN")
    if not token:
        print("error: set APIFY_TOKEN or pass --token", file=sys.stderr)
        return 2
    try:
        rows = run_request(payload, cap, args.timeout, token)
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    rows = local_filters(rows, args.include_navigation, args.contains)
    text = json.dumps(rows, indent=2, ensure_ascii=False)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        print(f"wrote {len(rows)} rows to {args.output}", file=sys.stderr)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
