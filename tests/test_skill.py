"""Offline tests for the SaaSHub Software Scraper agent skill package."""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skills" / "saashub-software-scraper"
SKILL_MD = SKILL_DIR / "SKILL.md"
SCRIPT = SKILL_DIR / "scripts" / "query_saashub.py"
EXAMPLES = SKILL_DIR / "examples"
ACTOR_URL = "https://apify.com/benthepythondev/saashub-software-scraper"

sys.path.insert(0, str(SKILL_DIR / "scripts"))
import query_saashub as q  # noqa: E402


def raw_row(index, title, url, description=""):
    return {
        "source": "saashub-software-scraper",
        "kind": "software",
        "index": index,
        "title": title,
        "url": url,
        "description": description,
        "input_url": "https://www.saashub.com/best-crm-software",
        "source_url": "https://www.saashub.com/best-crm-software",
    }


class FrontmatterTests(unittest.TestCase):
    def setUp(self):
        self.text = SKILL_MD.read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---\n(.*)$", self.text, re.S)
        self.assertIsNotNone(m, "SKILL.md must start with YAML frontmatter")
        self.meta = {}
        for line in m.group(1).splitlines():
            key, _, value = line.partition(":")
            self.meta[key.strip()] = value.strip()
        self.body = m.group(2)

    def test_name_format(self):
        self.assertEqual(self.meta.get("name"), "saashub-software-scraper")
        self.assertRegex(self.meta["name"], r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(self.meta["name"]), 64)

    def test_description(self):
        desc = self.meta.get("description", "")
        self.assertTrue(20 <= len(desc) <= 1024, len(desc))
        for word in ("SaaSHub", "software", "Apify", "alternatives", "competitor"):
            self.assertIn(word, desc)

    def test_progressive_disclosure(self):
        self.assertLess(len(self.text.splitlines()), 220)
        self.assertIn("references/actor-inputs.md", self.body)
        self.assertIn("references/output-fields.md", self.body)
        self.assertIn("references/saashub-pages.md", self.body)
        self.assertIn("examples/real-run-raw-rows.json", self.body)
        self.assertIn("examples/real-page-product-rows.json", self.body)

    def test_public_prose_hygiene(self):
        for path in [
            SKILL_MD,
            ROOT / "README.md",
            ROOT / "llms.txt",
            SKILL_DIR / "references" / "actor-inputs.md",
            SKILL_DIR / "references" / "output-fields.md",
            SKILL_DIR / "references" / "saashub-pages.md",
        ]:
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text, f"em dash in {path.name}")
            self.assertNotIn("\u2013", text, f"en dash in {path.name}")
            self.assertNotIn("github.io", text)
            self.assertNotIn("stripe.com", text)
            self.assertNotIn("gumroad", text)
            self.assertNotIn("rapidapi", text.lower())
            self.assertNotIn("paypal.com", text.lower())
            self.assertNotIn("api.market", text.lower())
            self.assertNotIn("whop.com", text.lower())

    def test_attribution_and_cost(self):
        self.assertIn(ACTOR_URL, self.text)
        self.assertIn("0.003", self.text)
        self.assertIn("0.90005", self.text)
        self.assertIn("maxTotalChargeUsd", self.text)
        self.assertIn("maxResults", self.text)
        self.assertIn("300", self.text)

    def test_documented_input_traps(self):
        refs = (SKILL_DIR / "references" / "actor-inputs.md").read_text(encoding="utf-8")
        out = (SKILL_DIR / "references" / "output-fields.md").read_text(encoding="utf-8")
        pages = (SKILL_DIR / "references" / "saashub-pages.md").read_text(encoding="utf-8")
        for text in (self.body, refs, (ROOT / "README.md").read_text(encoding="utf-8")):
            self.assertIn("maxResults", text)
            self.assertIn("3", text)
        self.assertIn("XJSufW7aWPEr57YgL", refs)
        self.assertIn(".com/", pages)
        self.assertIn("172", pages)
        self.assertIn("160", pages)
        self.assertIn("no_results", out)
        self.assertIn("company", out)
        self.assertIn("raw", out)
        self.assertIn("saashub_url", out)
        self.assertIn("CC BY-SA 4.0", pages)
        self.assertIn("maxItems: 50", refs)


class ScriptTests(unittest.TestCase):
    def args(self, **over):
        base = dict(
            url=["https://www.saashub.com/best-crm-software"],
            max_results=300, contains="", include_navigation=False,
            max_charge_usd=None, timeout=300, token=None, dry_run=True, output=None,
        )
        base.update(over)
        return argparse.Namespace(**base)

    def test_payload_and_validation(self):
        self.assertEqual(
            q.build_payload(self.args()),
            {"searchUrls": ["https://www.saashub.com/best-crm-software"], "maxResults": 300},
        )
        self.assertEqual(
            q.build_payload(self.args(url=[])),
            {"searchUrls": [q.DEFAULT_URL], "maxResults": 300},
        )
        self.assertEqual(
            q.build_payload(self.args(url=[
                "https://www.saashub.com/best-crm-software",
                "https://www.saashub.com/slack-alternatives",
                "https://www.saashub.com/best-crm-software",
            ]))["searchUrls"],
            ["https://www.saashub.com/best-crm-software", "https://www.saashub.com/slack-alternatives"],
        )
        self.assertEqual(q.build_payload(self.args(max_results=1))["maxResults"], 1)
        self.assertEqual(q.build_payload(self.args(max_results=1000))["maxResults"], 1000)
        with self.assertRaises(ValueError):
            q.build_payload(self.args(max_results=0))
        with self.assertRaises(ValueError):
            q.build_payload(self.args(max_results=1001))
        with self.assertRaises(ValueError):
            q.build_payload(self.args(url=["not-a-url"]))
        with self.assertRaises(ValueError):
            q.build_payload(self.args(url=["ftp://www.saashub.com/x"]))
        with self.assertRaises(ValueError):
            q.build_payload(self.args(url=[f"https://www.saashub.com/page-{i}" for i in range(51)]))

    def test_cost_cap(self):
        payload = {"searchUrls": ["https://www.saashub.com/best-crm-software"], "maxResults": 300}
        self.assertEqual(q.cost_cap(payload, None), 0.90005)
        payload_200 = {"searchUrls": payload["searchUrls"], "maxResults": 200}
        self.assertEqual(q.cost_cap(payload_200, None), 0.60005)
        payload_3 = {"searchUrls": payload["searchUrls"], "maxResults": 3}
        self.assertEqual(q.cost_cap(payload_3, None), 0.00905)
        payload_two = {"searchUrls": payload["searchUrls"] * 2, "maxResults": 300}
        self.assertEqual(q.cost_cap(payload_two, None), 1.80005)
        self.assertEqual(q.cost_cap(payload, 0.05), 0.05)
        with self.assertRaises(ValueError):
            q.cost_cap(payload, 0)
        with self.assertRaises(ValueError):
            q.cost_cap(payload, -1)

    def test_dry_run_cli(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--url", "https://www.saashub.com/best-crm-software",
             "--max-results", "300", "--dry-run"],
            capture_output=True, text=True, check=True,
        )
        out = json.loads(proc.stdout)
        self.assertTrue(out["dry_run"])
        self.assertEqual(out["body"], {
            "searchUrls": ["https://www.saashub.com/best-crm-software"], "maxResults": 300,
        })
        self.assertEqual(out["max_total_charge_usd"], 0.90005)
        self.assertEqual(out["estimated_cost_usd"], 0.90005)
        self.assertEqual(out["memory_mb"], 512)
        self.assertTrue(out["local_filters"]["software_only"])
        self.assertNotIn("APIFY_TOKEN=", proc.stdout)
        self.assertNotIn("Bearer ey", proc.stdout)
        self.assertIn("index 160 to 172", out["note"])

        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--url", "https://www.saashub.com/best-crm-software",
             "--url", "https://www.saashub.com/slack-alternatives", "--max-results", "3",
             "--include-navigation", "--contains", "slack", "--dry-run"],
            capture_output=True, text=True, check=True,
        )
        out = json.loads(proc.stdout)
        self.assertEqual(len(out["body"]["searchUrls"]), 2)
        self.assertEqual(out["max_total_charge_usd"], 0.01805)
        self.assertFalse(out["local_filters"]["software_only"])
        self.assertEqual(out["local_filters"]["contains"], "slack")

    def test_invalid_max_results_cli(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--url", "https://www.saashub.com/best-crm-software",
             "--max-results", "1001", "--dry-run"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("between 1 and 1000", proc.stderr)

    def test_invalid_url_cli(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--url", "www.saashub.com/best-crm-software",
             "--dry-run"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("absolute http or https URL", proc.stderr)

    def test_missing_token_exits_2(self):
        env = {k: v for k, v in os.environ.items() if k != "APIFY_TOKEN"}
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--url", "https://www.saashub.com/best-crm-software",
             "--max-results", "3"],
            capture_output=True, text=True, env=env,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("APIFY_TOKEN", proc.stderr)

    def test_navigation_filter_on_live_default_rows(self):
        raw = json.loads((EXAMPLES / "real-run-raw-rows.json").read_text(encoding="utf-8"))
        self.assertEqual(len(raw), 3)
        self.assertEqual(q.local_filters(raw), [])
        self.assertEqual(len(q.local_filters(raw, include_navigation=True)), 3)

    def test_software_rows_filter_and_merge(self):
        rows = [
            raw_row(1, "Startups", "https://www.saashub.com/startups", "Software Alternatives & Startups Register | Login"),
            raw_row(2, "SaaSHub Weekly", "https://www.saashub.com/newsletter", "Tools & Categories"),
            raw_row(3, "eCommerce", "https://www.saashub.com/best-ecommerce-software", "Browse Categories"),
            raw_row(4, "Articles", "https://www.saashub.com/alternatives/post-crm-2026", "Latest Articles"),
            raw_row(5, "Google", "https://www.saashub.com/all-google-alternatives", "Footer"),
            raw_row(6, "Extension", "https://chrome.google.com/webstore/detail/alternative-to-by-saashub/x", "Chrome"),
            raw_row(7, "1. Zoho CRM", "https://www.saashub.com/zoho-crm-alternatives", "1. Zoho CRM"),
            raw_row(8, "1. Zoho CRM", "https://www.zoho.com/en-us/crm/", "1. Zoho CRM"),
            raw_row(9, "2. Pipedrive", "https://www.saashub.com/pipedrive-alternatives", "2. Pipedrive"),
            raw_row(10, "2. Pipedrive", "https://www.pipedrive.com/", "2. Pipedrive"),
            raw_row(11, "Ventuma An automated sales CRM", "https://www.saashub.com/ventuma-alternatives", "CRM Software Recently Verified"),
            {"status": "no_results", "message": "The run finished and found no results for this input."},
        ]
        out = q.local_filters(rows)
        self.assertEqual([r["title"] for r in out], [
            "Zoho CRM", "Pipedrive", "Ventuma An automated sales CRM",
        ])
        zoho = out[0]
        self.assertEqual(zoho["url"], "https://www.zoho.com/en-us/crm/")
        self.assertEqual(zoho["vendor_url"], "https://www.zoho.com/en-us/crm/")
        self.assertEqual(zoho["saashub_url"], "https://www.saashub.com/zoho-crm-alternatives")
        self.assertEqual(zoho["slug"], "zoho-crm")
        ventuma = out[2]
        self.assertIsNone(ventuma["vendor_url"])
        self.assertEqual(ventuma["url"], "https://www.saashub.com/ventuma-alternatives")
        self.assertEqual(ventuma["slug"], "ventuma")

    def test_contains_filter(self):
        rows = json.loads((EXAMPLES / "real-page-product-rows.json").read_text(encoding="utf-8"))
        hits = q.local_filters(rows, contains="hubspot")
        self.assertEqual([r["title"] for r in hits], ["HubSpot", "HubSpot CRM"])
        self.assertEqual(q.local_filters(rows, contains="no-such-vendor-xyz"), [])


class SnapshotAndSampleTests(unittest.TestCase):
    def test_snapshot_contract(self):
        snapshot = json.loads((ROOT / "data" / "actor.json").read_text(encoding="utf-8"))
        self.assertEqual(snapshot["actor"], "benthepythondev/saashub-software-scraper")
        self.assertEqual(snapshot["actor_id"], "BZyHAuKeBE6CYnwHG")
        self.assertEqual(snapshot["name"], "saashub-software-scraper")
        events = {e["event"]: e for e in snapshot["pricing_events"]}
        self.assertEqual(events["apify-default-dataset-item"]["price_usd"], 0.003)
        self.assertEqual(events["apify-actor-start"]["price_usd"], 0.00005)
        self.assertEqual(events["apify-default-dataset-item"]["tiers_usd"]["GOLD"], 0.0024)
        self.assertEqual(snapshot["store_url"], ACTOR_URL)
        self.assertEqual(snapshot["mcp_url"], "https://mcp.apify.com/?tools=benthepythondev/saashub-software-scraper")

    def test_sample_rows(self):
        raw = json.loads((EXAMPLES / "real-run-raw-rows.json").read_text(encoding="utf-8"))
        self.assertEqual([r["title"] for r in raw], ["Startups", "Register", "SaaSHub Weekly"])
        self.assertEqual(raw[0]["source"], "saashub-software-scraper")
        products = json.loads((EXAMPLES / "real-page-product-rows.json").read_text(encoding="utf-8"))
        self.assertEqual(len(products), 8)
        self.assertEqual(products[0]["title"], "Zoho CRM")
        self.assertEqual(products[0]["url"], "https://www.zoho.com/en-us/crm/")
        self.assertEqual(products[0]["slug"], "zoho-crm")
        self.assertTrue(all(r["source"] == "saashub-software-scraper" for r in products))
        self.assertTrue(all("description" in r for r in products))

    def test_input_examples(self):
        for name in ("input-default.json", "input-category.json", "input-alternatives.json"):
            payload = json.loads((EXAMPLES / name).read_text(encoding="utf-8"))
            self.assertEqual(len(payload["searchUrls"]), 1)
            self.assertTrue(payload["searchUrls"][0].startswith("https://www.saashub.com/"))
            self.assertEqual(payload["maxResults"], 300)

    def test_bundle_links_are_clean(self):
        for path in ROOT.rglob("*"):
            if not path.is_file() or ".git" in path.parts or "tests" in path.parts:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore").lower()
            for bad in ("github.io", "stripe.com", "gumroad.com", "rapidapi.com", "paypal.com",
                        "api.market", "whop.com"):
                self.assertNotIn(bad, text, f"prohibited link {bad!r} in {path.relative_to(ROOT)}")
        for path in (ROOT / "README.md", SKILL_MD, ROOT / "llms.txt"):
            text = path.read_text(encoding="utf-8")
            self.assertIn(ACTOR_URL, text)
            self.assertIn("npx skills add benthepythondev00/saashub-software-scraper-skill", text)


if __name__ == "__main__":
    unittest.main()
