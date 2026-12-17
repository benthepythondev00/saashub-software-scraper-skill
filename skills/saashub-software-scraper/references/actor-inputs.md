# Actor inputs

The Actor is `benthepythondev~saashub-software-scraper` (id `BZyHAuKeBE6CYnwHG`).
Its input schema has two optional keys and no required fields.

| Key | Type | Schema default | Actor behavior |
| --- | --- | --- | --- |
| `searchUrls` | array of strings | `["https://www.saashub.com/best-crm-software"]` | Each URL is fetched in order. `urls` and `startUrls` are accepted as aliases when `searchUrls` is absent. The actor truncates the list to 50 entries. A single string is accepted and wrapped in a list. |
| `maxResults` | integer | `3` | Applied per URL as a slice. Values are clamped to 1 to 1000. A missing, null or empty value falls back to 50. |

The Store prefill is `{"searchUrls":["https://www.saashub.com/best-crm-software"],"maxResults":3}`.
Because every pushed row is billed, the default of 3 is only useful for a health check.
The last live run with the default input (`XJSufW7aWPEr57YgL`, 2026-11-28) returned three navigation rows (`Startups`, `Register`, `SaaSHub Weekly`) and no software listing.

## Fetch behavior

- Each URL is requested with `httpx` `GET`, redirects followed, a 60 second read timeout and the User-Agent `Mozilla/5.0 (compatible; ApifyDataBot/1.0)`.
- A URL is retried up to 3 times with 2, 4 and 6 second sleeps after an error or a non-200 response. After the third failure the URL is skipped; the run does not fail for that URL.
- A response is processed only when its status is 200 and the body is non-empty.
- The script runs in HTML mode. If the response `content-type` contains `json`, the Actor tries the JSON extractor first and falls back to HTML extraction on parse failure.

## Run limits

- Schema: `searchUrls` has `maxItems: 50`; `maxResults` has `minimum: 1` and `maximum: 1000`.
- Actor code: URLs are truncated to 50 and `maxResults` is clamped with `max(1, min(int(value or 50), 1000))`.
- Actor package memory limits: 512 to 1024 MB. Pass `memory=512` in the run URL to keep the Actor Start event at one charge.
- The Actor uses no login, browser or private session. It reads public pages only.

## Cost table

Pay-per-event prices from the live Apify Store API on 2026-12-17:

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-default-dataset-item` (per result) | `$0.003` | `$0.0027` | `$0.00255` | `$0.0024` | `$0.00225` | `$0.0021` |
| `apify-actor-start` (one-time) | `$0.00005` | `$0.000045` | `$0.0000425` | `$0.00004` | `$0.0000375` | `$0.000035` |

The Store page shows "from $2.40 / 1,000 results" for Gold. The start event description says the number of events charged depends on Actor memory (one event per GB, minimum one), so a 512 MB run pays one start event.

Worst-case cap formula for a run at `memory=512` on the Free plan:

```text
unique_URLs * maxResults * 0.003 + 0.00005
```

Examples:

| Input | Cap on Free |
| --- | --- |
| 1 URL, `maxResults: 3` | `$0.00905` |
| 1 URL, `maxResults: 200` | `$0.60005` |
| 1 URL, `maxResults: 300` | `$0.90005` |
| 2 URLs, `maxResults: 300` each | `$1.80005` |

The bundled CLI sends `memory=512`, passes the cap as `maxTotalChargeUsd` in the URL query string and deduplicates repeated `--url` values before computing the cap.

## Empty and failed runs

- When no row is pushed for any URL, the Actor pushes one row:

```json
{"status": "no_results", "message": "The run finished and found no results for this input."}
```

  The run ends SUCCEEDED with that single dataset item. The bundled CLI drops this row.
- A URL that never answers HTTP 200 is skipped after three attempts. If other URLs return rows, the run succeeds with those rows plus any later URL failures skipped silently in the dataset.
- The Actor does not follow pagination or click into cards. One URL returns one page's anchors in DOM order, capped by `maxResults`.

## Direct API call

```bash
curl -sS -X POST \
  "https://api.apify.com/v2/acts/benthepythondev~saashub-software-scraper/run-sync-get-dataset-items?timeout=300&memory=512&maxTotalChargeUsd=0.90005" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"searchUrls":["https://www.saashub.com/best-crm-software"],"maxResults":300}'
```

Use `timeout` and `maxTotalChargeUsd` in the query string, not in the JSON body.
