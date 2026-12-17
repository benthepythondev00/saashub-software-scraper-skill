# SaaSHub Software Scraper: Agent Skill (SKILL.md) for coding agents

SaaSHub Software Scraper is an Apify Actor that extracts software listings from public SaaSHub category, best-of and alternatives pages. It returns JSON rows with a title, URL, page text and URL provenance. This repository packages it as a portable agent skill (`skills/saashub-software-scraper/SKILL.md`) so Claude Code, Cursor, Codex, Gemini CLI and other agents that load Agent Skills can pull SaaS directory rows without writing a SaaSHub parser.

The skill explains the real page behavior: SaaSHub navigation rows arrive before the software cards, every row is billed, ranked cards appear twice (profile and vendor links), and the live default `maxResults: 3` returns only navigation. The bundled Python script uses only the standard library, defaults to `maxResults: 300`, filters navigation rows locally, merges duplicate cards, and prints or saves JSON.

## Install

```bash
npx skills add benthepythondev00/saashub-software-scraper-skill --skill saashub-software-scraper -y
```

Requires an Apify API token in `APIFY_TOKEN` for live runs. A dry run needs no token.

## Quick start

```bash
export APIFY_TOKEN=...
python3 skills/saashub-software-scraper/scripts/query_saashub.py \
  --url "https://www.saashub.com/best-crm-software" --max-results 300
```

Preview the exact request and cost cap without spending:

```bash
python3 skills/saashub-software-scraper/scripts/query_saashub.py \
  --url "https://www.saashub.com/best-crm-software" --max-results 300 --dry-run
```

Filter returned rows locally without another paid call:

```bash
python3 skills/saashub-software-scraper/scripts/query_saashub.py \
  --url "https://www.saashub.com/best-crm-software" --max-results 300 \
  --contains "hubspot"
```

The Actor is billed at `$0.003` per returned result plus a `$0.00005` Actor Start event on the Apify Free plan at 512 MB memory (`$3.00` per 1,000 results; paid plans go lower, to `$2.40` per 1,000 on Gold). State the estimate before the first paid run and keep the `maxTotalChargeUsd` cap. At 300 results per URL the Free-plan cap is `$0.90005`; at 200 results it is `$0.60005`; at the Store default of 3 it is `$0.00905` and returns only navigation rows.

## What is inside

| File | Contents |
| --- | --- |
| [skills/saashub-software-scraper/SKILL.md](skills/saashub-software-scraper/SKILL.md) | Skill instructions with YAML frontmatter (`name`, `description`) and progressive disclosure to references. |
| [skills/saashub-software-scraper/scripts/query_saashub.py](skills/saashub-software-scraper/scripts/query_saashub.py) | Standard-library CLI: validates URLs and row limits, computes the charge cap, supports dry run, calls the Apify REST API, drops navigation rows, merges profile and vendor cards, applies local text filter and saves JSON. |
| [skills/saashub-software-scraper/references/actor-inputs.md](skills/saashub-software-scraper/references/actor-inputs.md) | Input keys, fetch retries, cost table, cap formula and empty-run behavior. |
| [skills/saashub-software-scraper/references/output-fields.md](skills/saashub-software-scraper/references/output-fields.md) | Every field, conditional JSON fields, merged CLI fields and example rows. |
| [skills/saashub-software-scraper/references/saashub-pages.md](skills/saashub-software-scraper/references/saashub-pages.md) | Page types, live row counts and first software row indexes from 2026-12-17. |
| [skills/saashub-software-scraper/examples/](skills/saashub-software-scraper/examples/) | Three runnable inputs, the raw rows from live run `XJSufW7aWPEr57YgL` and eight merged software rows from the live `/best-crm-software` page. |
| [scripts/generate_snapshot.py](scripts/generate_snapshot.py) | Refreshes `data/actor.json` from the public Apify Store API and fails on drift with `--check`. |
| [tests/test_skill.py](tests/test_skill.py) | Offline checks for frontmatter, prose hygiene, documented traps, script mapping, cost caps, navigation filtering, merging, dry-run CLI, snapshot consistency, sample rows and prohibited links. |

## What does the Actor return?

Each row carries `source`, `kind`, `index`, `title`, `url`, `description`, `input_url` and `source_url`. The live HTML path omits `company` and `raw` even though the Actor README lists them; those two keys appear only when a page exposes JSON-LD or JSON structured data.

On 2026-12-17, fresh copies of these SaaSHub pages produced these raw row counts with the Actor parser:

| Page | Raw rows | First software card |
| --- | --- | --- |
| `https://www.saashub.com/best-crm-software` | 238 | index 172 |
| `https://www.saashub.com/best-project-management-software` | 247 | index 173 |
| `https://www.saashub.com/zoho-crm-alternatives` | 250 | index 160 |
| `https://www.saashub.com/slack-alternatives` | 264 | index 160 |
| `https://www.saashub.com/compare` | 243 | none |

The include pattern `.com/` matches every `saashub.com` link, so header, category, article and footer anchors pass the relevance check before the product cards. The Actor pushes rows in DOM order and charges per pushed row. Use `maxResults: 200` for ranked cards or `300` for the whole page, then drop navigation rows locally.

## What does the bundled filter do?

- Drops rows with status `no_results`.
- Drops generic links such as `Startups`, `Register`, `SaaSHub Weekly`, categories, articles, footer links, Chrome Web Store, Typeform and VibeVoted.
- Keeps SaaSHub product profile links (`/<slug>-alternatives`) and external vendor links.
- Strips leading rank numbers from titles (`1. Zoho CRM` becomes `Zoho CRM`).
- Merges the SaaSHub profile row and vendor row for the same product into one row with `url` (vendor preferred), `saashub_url`, `vendor_url` and `slug`.
- Applies the optional `--contains` text filter over title, description, URL and slug.

Use `--include-navigation` to inspect the raw Actor rows instead.

## Verify locally

```bash
python3 -m unittest discover -s tests -v
python3 scripts/generate_snapshot.py --check
```

The test suite is offline. `generate_snapshot.py --check` calls the public Apify Store API and confirms the committed metadata and tiered prices still match the live Actor.

## Data rights

SaaSHub states that its publicly displayed lists of product alternatives and stats are licensed under Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0). Keep the `source_url` or `saashub_url` attribution and review [SaaSHub terms](https://www.saashub.com/site/terms) before redistributing bulk rows.

## Attribution and live product

Built and maintained by Ben ([benthepythondev on Apify](https://apify.com/benthepythondev)). Run the Actor, read pricing or connect it through MCP:

- Actor page: https://apify.com/benthepythondev/saashub-software-scraper
- MCP endpoint: https://mcp.apify.com/?tools=benthepythondev/saashub-software-scraper
- Markdown twin: https://apify.com/benthepythondev/saashub-software-scraper.md

Related Apify Actors: [SourceForge Software Scraper](https://apify.com/benthepythondev/sourceforge-software-scraper), [TrustMRR Startups Scraper](https://apify.com/benthepythondev/trustmrr-startups-scraper), [Alternative.me FnG Scraper](https://apify.com/benthepythondev/alternative-me-fng-scraper).

## License

MIT for the skill package and scripts. SaaSHub directory data belongs to SaaSHub and its contributors under CC BY-SA 4.0.
