# SaaSHub pages

SaaSHub is a public software directory with category, alternatives, comparison and article pages. The Actor accepts any public URL; these are the page types checked on 2026-12-17.

## Live page checks

The deployed parser was run against fresh copies of these pages on 2026-12-17 with `maxResults: 1000`. Row counts below are the raw rows the Actor parser produces for one URL.

| Page | URL | Raw rows | First software card | Notes |
| --- | --- | --- | --- | --- |
| Category best-of | `https://www.saashub.com/best-crm-software` | 238 | index 172 | 22 merged software rows after local filter; ranked cards 172 to 194, recent cards 195 to 203 |
| Category best-of | `https://www.saashub.com/best-project-management-software` | 247 | index 173 | Asana, Trello, monday.com, ClickUp, Basecamp, Wrike, Jira in ranked cards |
| Alternatives | `https://www.saashub.com/zoho-crm-alternatives` | 250 | index 160 | Zoho CRM, Pipedrive, Freshsales CRM, HubSpot CRM and 24 product links |
| Alternatives | `https://www.saashub.com/slack-alternatives` | 264 | index 160 | Slack, Trello, Asana, Microsoft Teams, Discord and 28 product links |
| Compare hub | `https://www.saashub.com/compare` | 243 | none | 0 external vendor rows; only navigation links |

All five pages answered HTTP 200 to the Actor User-Agent. The `/best-crm-software` page carried 356 anchors in total and no JSON-LD or `__NEXT_DATA__` block, so the HTML anchor path produced every row.

## Why the raw list starts with navigation rows

The HTML anchor path keeps a link when it matches one of the include patterns `/compare-`, `/alternatives` or `.com/`. Every `https://www.saashub.com/...` URL contains `saashub.com/`, which matches `.com/`. Header, breadcrumb, category, article and footer links therefore pass the check and appear first in DOM order. The `.com/` pattern also picks up vendor links on product cards.

Row position varies with SaaSHub's markup and with how many category links appear in the header. Use `maxResults: 200` for the ranked cards or `maxResults: 300` to cover the whole page, then filter locally. A small `maxResults` returns only navigation rows while billing each one.

## Product card patterns

The live cards link each product twice when the directory has a vendor website:

- SaaSHub profile link: `https://www.saashub.com/<slug>-alternatives`
- Vendor link: the product website, sometimes with `?utm_source=saashub` or `?source=saashub`
- Ranked heading and titles: `1. Zoho CRM`, `2. Pipedrive`, and so on. The rank prefix lives in the anchor text.
- Recent cards: a SaaSHub profile link only, with the tagline in the title.

Noise links seen on these pages and dropped by the bundled filter include `/startups`, `/register`, `/newsletter`, `/categories`, `/submit/list`, `/experts`, `/best-<topic>-software`, `/v/<topic>`, `/alternatives/post-...`, `https://chrome.google.com/webstore/...`, `https://saashub.typeform.com/...` and `https://vibevoted.com/...`.

## Rights and crawler rules

- SaaSHub terms state that all lists of product alternatives and stats publicly displayed on SaaSHub are licensed under Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0). Terms: https://www.saashub.com/site/terms
- Credit SaaSHub and keep the source URL or profile URL with redistributed rows. Share adaptations under the same license.
- SaaSHub `robots.txt` allows general crawlers and disallows `/do-not-crawl/`. It also sets a dedicated group for `MJ12bot` and `Amazonbot`. The Actor requests public pages with a `Mozilla/5.0 (compatible; ApifyDataBot/1.0)` User-Agent.
- The Actor does not sign in, submit forms, bypass a challenge or crawl private pages.

## Related product surfaces

- Actor page: https://apify.com/benthepythondev/saashub-software-scraper
- Markdown twin: https://apify.com/benthepythondev/saashub-software-scraper.md
- MCP endpoint: https://mcp.apify.com/?tools=benthepythondev/saashub-software-scraper
