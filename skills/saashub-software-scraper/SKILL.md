---
name: saashub-software-scraper
description: Extract software listings, product URLs and alternative-product discovery rows from SaaSHub category, best-of and alternatives pages through the SaaSHub Software Scraper Apify Actor. Use for SaaS directory data, competitor lists, software alternatives research, category snapshots or vendor link collection from SaaSHub.
---

# SaaSHub Software Scraper

SaaSHub Software Scraper reads public SaaSHub pages through the [SaaSHub Software Scraper Apify Actor](https://apify.com/benthepythondev/saashub-software-scraper) and returns JSON rows with a listing title, URL, page text, source and URL provenance. It accepts category pages such as `https://www.saashub.com/best-crm-software`, alternatives pages such as `https://www.saashub.com/slack-alternatives` and other public SaaSHub pages in `searchUrls`.

Use it when a task needs SaaS directory rows, software alternatives, competitor lists, category snapshots, vendor links or scheduled directory monitoring. The Actor extracts public HTML only, so keep `input_url`, `source_url` and the SaaSHub profile URL for attribution.

## Output fields

| Field | Type | Meaning | Example |
| --- | --- | --- | --- |
| `source` | string | Always `saashub-software-scraper` | `saashub-software-scraper` |
| `kind` | string | Always `software` | `software` |
| `index` | integer | 1-based row position within the URL result list | `172` |
| `title` | string | Anchor text; ranked cards keep the rank prefix such as `1. Zoho CRM` | `1. Zoho CRM` |
| `url` | string | Link target, either a SaaSHub page or the vendor site | `https://www.zoho.com/en-us/crm/` |
| `description` | string or null | Longest ancestor anchor text, often only the card title | `1. Zoho CRM` |
| `input_url` | string | URL you passed in `searchUrls` | `https://www.saashub.com/best-crm-software` |
| `source_url` | string | Final URL after redirects | `https://www.saashub.com/best-crm-software` |

The Actor README also lists `company` and `raw`. Live HTML rows omit both: they appear only when a page answers with JSON-LD or JSON structured data that reaches `normalize_item`. Full field behavior is in [references/output-fields.md](references/output-fields.md).

## Read this before the first run

The Actor returns SaaSHub navigation, category, footer and article links before the software cards. On 2026-12-17 the live pages checked with the Actor parser produced 238 to 264 rows each; the first real software card appeared at index 172 on `/best-crm-software`, 173 on `/best-project-management-software` and about 160 on `/alternatives` pages. The last live Actor run on 2026-11-28 (`XJSufW7aWPEr57YgL`) used the default `maxResults: 3` and returned only `Startups`, `Register` and `SaaSHub Weekly`.

Every pushed row is billed, so a small `maxResults` buys navigation rows and no software listings. Set `maxResults` to `200` for the ranked cards or `300` to capture recent cards through the end of the page. The bundled CLI defaults to `300` and drops the navigation rows locally after the call.

## Cost rule

The Actor charges `$0.003` per returned result on the Apify Free plan (`$3.00` per 1,000 results) plus a `$0.00005` one-time Actor Start event at 512 MB memory. Paid plans get lower prices: `$0.0027` per result on Bronze, `$0.00255` on Silver, `$0.0024` on Gold, `$0.00225` on Platinum and `$0.0021` on Diamond, with the start event down to `$0.000035`. The Store page shows "from $2.40 / 1,000 results" for Gold.

State the estimate before the first paid run and cap the run with `maxTotalChargeUsd`. Examples at Free prices: 3 results is `$0.00905`, 200 results is `$0.60005`, 300 results is `$0.90005`, and two URLs at 300 results each is `$1.80005`. The bundled script computes the cap from unique URLs and `maxResults`, forces `memory=512` so the start event is one charge, and accepts an explicit `--max-charge-usd`.

## Setup

1. Get an Apify API token from [Apify Console](https://console.apify.com/account/integrations) and export it as `APIFY_TOKEN`, or sign in with the Apify CLI (`apify login`).
2. Install this skill:

```bash
npx skills add benthepythondev00/saashub-software-scraper-skill --skill saashub-software-scraper -y
```

3. Or connect to the Actor directly through the Apify MCP server:

`https://mcp.apify.com/?tools=benthepythondev/saashub-software-scraper`

## Quick start with the bundled script

The script uses only the Python standard library.

```bash
export APIFY_TOKEN=...
python3 skills/saashub-software-scraper/scripts/query_saashub.py \
  --url "https://www.saashub.com/best-crm-software" --max-results 300
```

Preview the request and cost cap without spending:

```bash
python3 skills/saashub-software-scraper/scripts/query_saashub.py \
  --url "https://www.saashub.com/best-crm-software" --max-results 300 --dry-run
```

Filter locally without another paid call:

```bash
python3 skills/saashub-software-scraper/scripts/query_saashub.py \
  --url "https://www.saashub.com/best-crm-software" --max-results 300 \
  --contains "hubspot"
```

Useful flags: `--url` (repeat up to 50 times), `--max-results` (1 to 1000, default 300), `--contains`, `--include-navigation`, `--max-charge-usd`, `--timeout`, `--output rows.json`, `--token`. Run `--help` for the full list. Local filters only inspect the rows returned by the paid Actor call.

## Actor inputs

The Actor reads two optional keys (see [references/actor-inputs.md](references/actor-inputs.md)):

| Key | Type | Default | Notes |
| --- | --- | --- | --- |
| `searchUrls` | array of strings | `["https://www.saashub.com/best-crm-software"]` | Public page URLs. The schema caps the list at 50 and the Actor truncates to 50. `urls` and `startUrls` are accepted as aliases. |
| `maxResults` | integer | `3` in the schema and Store prefill | Applied per URL and clamped to 1 to 1000. A blank or missing value falls back to 50. Keep it at 200 to 300 for SaaSHub pages or you mostly get navigation rows. |

Direct synchronous API example:

```bash
curl -sS -X POST \
  "https://api.apify.com/v2/acts/benthepythondev~saashub-software-scraper/run-sync-get-dataset-items?timeout=300&memory=512&maxTotalChargeUsd=0.90005" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"searchUrls":["https://www.saashub.com/best-crm-software"],"maxResults":300}'
```

The `maxTotalChargeUsd` cap goes in the URL query string, never in the JSON body.

## Verified output traps

These behaviors were checked against the live SaaSHub pages and the Actor source on 2026-12-17:

1. The HTML anchor include pattern `.com/` matches every `saashub.com` URL. That is why navigation and category links pass the relevance check and fill the first 160 to 200 rows.
2. Ranked software cards appear twice: a SaaSHub profile link (`/<slug>-alternatives`) and the vendor URL, with the same rank prefix in `title`. The bundled script merges the pair, strips the rank prefix, keeps the vendor URL in `url`, and keeps the SaaSHub link in `saashub_url` and the slug in `slug`.
3. Unranked "Recently Verified" cards have only the SaaSHub profile link and a `title` that joins the product name with its tagline.
4. `description` is often just the anchor text or a slice of surrounding card text, not a clean product blurb. Fetch the vendor URL when you need a real description.
5. HTML rows omit `company` and `raw`. Both are conditional fields from the JSON extraction path.
6. A run that finds no rows pushes one `{"status": "no_results", "message": "The run finished and found no results for this input."}` row and ends SUCCEEDED. The bundled filter drops that row.
7. `/compare` pages returned no vendor rows in the live check, only SaaSHub navigation links. Use category (`/best-...-software`) or alternatives (`/<product>-alternatives`) pages.

## Data rights

SaaSHub states that its publicly displayed lists of product alternatives and stats are licensed under Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0). Credit SaaSHub with the `source_url` or `saashub_url` and review [SaaSHub terms](https://www.saashub.com/site/terms) before redistributing bulk rows. The skill package code is MIT licensed.

## References

- [references/actor-inputs.md](references/actor-inputs.md): input keys, fetch retries, cost table and cap formula.
- [references/output-fields.md](references/output-fields.md): every field, conditional JSON-path fields, merged CLI fields and example rows.
- [references/saashub-pages.md](references/saashub-pages.md): page types, live row counts and first software row indexes from 2026-12-17.
- [examples/input-default.json](examples/input-default.json), [examples/input-category.json](examples/input-category.json), [examples/input-alternatives.json](examples/input-alternatives.json): runnable inputs.
- [examples/real-run-raw-rows.json](examples/real-run-raw-rows.json): the three rows from the live run on 2026-11-28 with default settings.
- [examples/real-page-product-rows.json](examples/real-page-product-rows.json): eight software rows from the live `/best-crm-software` page after the bundled filter.

## Attribution and live product

Built and maintained by Ben ([benthepythondev on Apify](https://apify.com/benthepythondev)). Run the Actor, read pricing or connect it through MCP:

- Actor page: https://apify.com/benthepythondev/saashub-software-scraper
- MCP endpoint: https://mcp.apify.com/?tools=benthepythondev/saashub-software-scraper
- Markdown twin: https://apify.com/benthepythondev/saashub-software-scraper.md

Related Apify Actors: [SourceForge Software Scraper](https://apify.com/benthepythondev/sourceforge-software-scraper), [TrustMRR Startups Scraper](https://apify.com/benthepythondev/trustmrr-startups-scraper), [Alternative.me FnG Scraper](https://apify.com/benthepythondev/alternative-me-fng-scraper).
