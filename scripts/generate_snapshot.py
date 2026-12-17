#!/usr/bin/env python3
"""Fetch the public Apify Store metadata and write or check data/actor.json."""
from __future__ import annotations

import argparse
import json
import pathlib
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "actor.json"
API_URL = "https://api.apify.com/v2/acts/benthepythondev~saashub-software-scraper"
ACTOR_URL = "https://apify.com/benthepythondev/saashub-software-scraper"
PLANS = ("FREE", "BRONZE", "SILVER", "GOLD", "PLATINUM", "DIAMOND")


def event_price(ev: dict):
    if ev.get("eventPriceUsd") is not None:
        return ev["eventPriceUsd"]
    tiers = ev.get("eventTieredPricingUsd") or {}
    for plan in PLANS:
        if plan in tiers:
            return tiers[plan].get("tieredEventPriceUsd")
    return None


def event_tiers(ev: dict) -> dict:
    tiers = {}
    for plan in PLANS:
        value = (ev.get("eventTieredPricingUsd") or {}).get(plan, {}).get("tieredEventPriceUsd")
        if value is not None:
            tiers[plan] = value
    return tiers


def fetch_actor() -> dict:
    req = urllib.request.Request(
        API_URL,
        headers={"User-Agent": "saashub-software-scraper-skill/1.0", "X-IE-Probe": "1"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)["data"]

    # pricingInfos is chronological, so take the newest price seen for each event.
    events: dict[str, dict] = {}
    for info in data.get("pricingInfos") or []:
        if info.get("pricingModel") != "PAY_PER_EVENT":
            continue
        charge_events = (info.get("pricingPerEvent") or {}).get("actorChargeEvents") or {}
        for name, ev in charge_events.items():
            price = event_price(ev)
            if price is not None:
                events[name] = {
                    "event": name,
                    "price_usd": price,
                    "tiers_usd": event_tiers(ev),
                    "title": ev.get("eventTitle"),
                    "one_time": bool(ev.get("isOneTimeEvent")),
                }
    pricing_events = [events[name] for name in sorted(events)]

    return {
        "actor": "benthepythondev/saashub-software-scraper",
        "actor_id": data.get("id"),
        "name": data.get("name"),
        "title": data.get("title"),
        "description": data.get("description"),
        "categories": data.get("categories") or [],
        "store_url": ACTOR_URL,
        "markdown_url": ACTOR_URL + ".md",
        "mcp_url": "https://mcp.apify.com/?tools=benthepythondev/saashub-software-scraper",
        "pricing_events": pricing_events,
        "stats": {
            "total_runs": (data.get("stats") or {}).get("totalRuns"),
            "total_users": (data.get("stats") or {}).get("totalUsers"),
        },
        "generated_from": API_URL,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    snapshot = fetch_actor()
    text = json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n"
    if args.check:
        if not OUT.is_file():
            print("missing data/actor.json")
            return 1
        current = json.loads(OUT.read_text(encoding="utf-8"))
        for key in ("actor", "actor_id", "name", "title", "description", "categories", "store_url",
                    "markdown_url", "mcp_url", "pricing_events"):
            if current.get(key) != snapshot[key]:
                print(f"drift in {key}: committed={current.get(key)!r} live={snapshot[key]!r}")
                return 1
        print(f"ok: {snapshot['title']} matches the committed snapshot ({snapshot['actor_id']})")
        return 0
    if args.write:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(text, encoding="utf-8")
        print(f"wrote {OUT}")
        return 0
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
