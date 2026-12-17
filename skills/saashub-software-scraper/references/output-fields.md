# Output fields

Rows land in the default Apify dataset. The dataset view shows `title`, `description`, `url`, `kind`, `source`, `input_url` and `source_url`.

## Fields on live HTML rows

| Field | Type | Present | Meaning |
| --- | --- | --- | --- |
| `source` | string | always | `saashub-software-scraper` |
| `kind` | string | always | `software` |
| `index` | integer | always | 1-based position of the row within that URL's result list |
| `title` | string | usually | Anchor text cleaned of whitespace and line breaks; ranked cards keep the prefix such as `1. Zoho CRM` |
| `url` | string | usually | Absolute link URL resolved against the page URL |
| `description` | string or null | usually | Text of the longest ancestor anchor text up to 1500 characters; often repeats the title |
| `input_url` | string | always | The URL supplied in `searchUrls` |
| `source_url` | string | always | Final URL after redirects |

The Actor README lists `company` and `raw`, but the HTML path in `html_rows` builds rows without either key. Live dataset items from 2026-11-28 contain only the seven fields above. `company` and `raw` are added only by `normalize_item`, which the JSON-LD and JSON responders use when a page exposes structured data.

## Fields added by the bundled CLI

By default the CLI drops navigation rows and merges the duplicate SaaSHub profile and vendor rows for the same product. Merged rows keep the original fields and add:

| Field | Type | Meaning |
| --- | --- | --- |
| `url` | string | Preferred link: vendor URL when present, otherwise the SaaSHub profile URL |
| `saashub_url` | string or null | `https://www.saashub.com/<slug>-alternatives` profile link |
| `vendor_url` | string or null | External vendor link from the card |
| `slug` | string or null | Product slug parsed from the SaaSHub profile URL (for example `zoho-crm`, `prosperworks` for Copper) |

The `title` is stripped of the leading rank number, and the longest `description` from the pair is kept. Every CLI row has `url`, `saashub_url`, `vendor_url` and `slug` keys, with `null` when that link was not present.

## Example: raw live rows with default input

Live run `XJSufW7aWPEr57YgL` on 2026-11-28 used `{"searchUrls":["https://www.saashub.com/best-crm-software"],"maxResults":3}` and returned three navigation rows:

```json
{
  "source": "saashub-software-scraper",
  "kind": "software",
  "index": 1,
  "title": "Startups",
  "url": "https://www.saashub.com/startups",
  "description": "Software Alternatives & Startups Register | Login",
  "input_url": "https://www.saashub.com/best-crm-software",
  "source_url": "https://www.saashub.com/best-crm-software"
}
```

The full three rows are in `examples/real-run-raw-rows.json`.

## Example: merged software rows from the live page

Extracted from `https://www.saashub.com/best-crm-software` on 2026-12-17 with `maxResults: 300` and the bundled filter:

```json
{
  "source": "saashub-software-scraper",
  "kind": "software",
  "index": 172,
  "title": "Zoho CRM",
  "url": "https://www.zoho.com/en-us/crm/",
  "description": "1. Zoho CRM",
  "input_url": "https://www.saashub.com/best-crm-software",
  "source_url": "https://www.saashub.com/best-crm-software",
  "saashub_url": "https://www.saashub.com/zoho-crm-alternatives",
  "vendor_url": "https://www.zoho.com/en-us/crm/",
  "slug": "zoho-crm"
}
```

The first eight merged rows are in `examples/real-page-product-rows.json`. The profile row for `Salesforce` had no vendor anchor on the live page, so its `vendor_url` is `null` and `url` stays the SaaSHub profile link.

## Ranked versus recent cards

- Ranked cards (`1. Zoho CRM`, `2. Pipedrive`) appear twice: a SaaSHub profile anchor `/<slug>-alternatives` and the vendor anchor, both carrying the rank prefix and the same title. Titles strip cleanly to the product name.
- "Recently Verified" cards have only the SaaSHub profile anchor. Their `title` concatenates the product name and tagline, for example `Ventuma An automated sales CRM for smaller manufacturers. The list of potential buyers comes built in.`
- Sponsored and featured cards can appear inside the software section with `?utm_source=saashub` or `?source=saashub` vendor URLs. The filter keeps them because they are software listings; inspect `vendor_url` if you need to exclude sponsored placements.
- `description` for unranked cards is often a slice of the list section text rather than the card tagline. Treat it as a search hint, not a product summary.

## Empty-run row

If no rows are pushed for all URLs, the dataset holds one row:

```json
{"status": "no_results", "message": "The run finished and found no results for this input."}
```

It has no `source` or `url` key. The bundled filter drops any row whose `status` is `no_results`.
