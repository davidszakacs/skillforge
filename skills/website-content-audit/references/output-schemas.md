# Output schemas — `website-content-audit`

Authoritative shapes for every file the skill writes. If you tweak the
extractor or workflow, update this file in lock-step.

## `site-index.json`

The single-file manifest of the entire crawl. Always parseable, even
partway through a run.

```jsonc
{
  "schema_version": 1,
  "captured_at": "2026-04-28T12:00:00Z",
  "seed": {
    "kind": "homepage|sitemap|list",
    "value": "https://example.com" // string or string[] for "list"
  },
  "config": {
    "max_pages": 50,
    "throttle_ms": 1000,
    "viewport": "1440x900",
    "include_subdomains": true,
    "respect_robots": false
  },
  "stats": {
    "requested": 50,
    "captured": 0,
    "skipped": 0,
    "errored": 0
  },
  "hosts": [],
  "pages": [
    {
      "id": "0001",
      "url": "https://example.com/",
      "final_url": "https://example.com/",
      "status": 200,
      "captured_at": "2026-04-28T12:00:01Z",
      "title": "Example",
      "meta": {
        "description": "...",
        "canonical": "https://example.com/",
        "lang": "en",
        "opengraph_keys": ["title", "description", "image"],
        "twitter_keys": ["card", "title"],
        "jsonld_types": ["Organization", "WebSite"]
      },
      "content": { "headings": 18, "text_chars": 2143, "truncated": false },
      "forms": 1,
      "nav": { "primary": 6, "footer": 12 },
      "links": { "total": 47, "internal": 33, "subdomain": 4, "external": 10 },
      "images": 9,
      "embeds": 1,
      "documents": 2,
      "console_errors": 0,
      "files": {
        "markdown_tree": "tree/index.md",
        "markdown_flat": "llm/0001-home.md",
        "raw_html":      "llm/pages/0001/raw.html",
        "a11y_snapshot": "llm/pages/0001/snapshot.yaml",
        "meta_json":     "llm/pages/0001/meta.json"
      }
    }
  ]
}
```

The `meta.opengraph_keys` / `twitter_keys` / `jsonld_types` arrays are *summaries*; the full content lives in `meta.json`.

## `llm/pages/<id>/meta.json`

The raw extractor output (the JSON returned by [`scripts/extract.js`](../scripts/extract.js)) plus a small envelope:

```jsonc
{
  "id": "0001",
  "captured_at": "2026-04-28T12:00:01Z",
  "url": "https://example.com/",
  "extractor": {
    "meta":          { /* … */ },
    "content":       { /* … */ },
    "forms":         [ /* … */ ],
    "nav":           { /* … */ },
    "links":         [ /* … */ ],
    "images":        [ /* … */ ],
    "embeds":        [ /* … */ ],
    "documents":     [ /* … */ ],
    "design_tokens": { /* … */ }
  },
  "console_errors": [
    { "type": "error", "text": "Uncaught TypeError: …", "location": "https://…/app.js:42" }
  ]
}
```

## `design-tokens.json`

Aggregated across all pages. See SKILL.md §6 for merge rules.

```jsonc
{
  "schema_version": 1,
  "captured_at": "2026-04-28T12:05:00Z",
  "page_count": 47,
  "samples": {
    "body": {
      "most_common": {
        "color": "rgb(20, 20, 20)",
        "background": "rgb(255, 255, 255)",
        "font_family": "Inter, sans-serif",
        "font_size": "16px",
        "font_weight": "400",
        "line_height": "24px"
      },
      "variants": [
        { "value": { "font_family": "Inter, sans-serif" }, "count": 45 },
        { "value": { "font_family": "Arial, sans-serif" }, "count": 2 }
      ]
    },
    "h1": { /* same shape */ },
    "h2": { /* … */ },
    "h3": { /* … */ },
    "p":  { /* … */ },
    "a":  { /* … */ },
    "button": { /* … */ }
  },
  "css_variables": {
    "--color-brand": { "most_common": "#0044ff", "variants": [{ "value": "#0044ff", "count": 47 }] }
  },
  "colors_seen":   [ { "value": "rgb(20, 20, 20)",    "count": 132 } ],
  "fonts_seen":    [ { "value": "Inter, sans-serif",  "count": 311 } ]
}
```

## `crawl-log.json`

Append-only event log; each event a single object. Helps explain weird stats
in `site-index.json`.

```jsonc
{
  "events": [
    { "at": "2026-04-28T12:00:00Z", "kind": "start",       "seed": "https://example.com" },
    { "at": "2026-04-28T12:00:01Z", "kind": "queued",      "url": "https://example.com/", "source": "seed" },
    { "at": "2026-04-28T12:00:02Z", "kind": "captured",    "id": "0001", "url": "https://example.com/" },
    { "at": "2026-04-28T12:00:05Z", "kind": "out-of-scope","url": "https://twitter.com/example" },
    { "at": "2026-04-28T12:00:06Z", "kind": "warning",     "url": "https://example.com/slow", "msg": "settle: image-flux (8s ceiling hit)" },
    { "at": "2026-04-28T12:00:09Z", "kind": "error",       "url": "https://example.com/broken", "phase": "navigate", "msg": "net::ERR_CONNECTION_RESET" },
    { "at": "2026-04-28T12:05:00Z", "kind": "finish",      "captured": 47, "errored": 1, "skipped": 2 }
  ]
}
```

Allowed `kind` values: `start`, `queued`, `captured`, `out-of-scope`,
`duplicate`, `cap-reached`, `warning`, `error`, `finish`.

## `tree/<path>/index.md` and `llm/<id>-<slug>.md`

Both files have **identical** content — see
[markdown-template.md](markdown-template.md) for the byte-exact template.

## eTLD+1 heuristic

A full Public Suffix List would be overkill. Use this stepwise rule:

1. Strip a leading `www.`.
2. Split on `.`.
3. If the last two labels match one of the known multi-label suffixes
   below, treat the **last three** labels as the eTLD+1; otherwise the last
   two.

```
co.uk  org.uk  ac.uk  gov.uk  ltd.uk  plc.uk  net.uk  sch.uk
co.jp  ne.jp   ac.jp  or.jp   go.jp
co.kr  com.au  org.au net.au  edu.au gov.au
co.nz  org.nz  net.nz govt.nz ac.nz
com.br com.mx  com.ar com.tr  com.sg co.za  co.in
```

Examples:
- `www.shop.acme.com` → `acme.com`
- `blog.acme.co.uk` → `acme.co.uk`
- `acme.com` → `acme.com`

If you encounter a host that this heuristic gets visibly wrong (e.g. an
exotic ccTLD), tell the user and let them pass `include_subdomains: false`
to fall back to exact-host matching.

## Slug rules (for `llm/<id>-<slug>.md`)

- Lowercase the URL path.
- Replace any run of non-`[a-z0-9]` with `-`.
- Trim leading/trailing `-`.
- Empty path or `/` → `home`.
- Truncate to 60 chars.

Examples:
- `/` → `home`
- `/about/team` → `about-team`
- `/products/widget?id=42` → `products-widget`
- `/blog/2024/launch-day!` → `blog-2024-launch-day`
