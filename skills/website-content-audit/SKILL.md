---
name: website-content-audit
description: "Use this skill whenever the user wants to crawl, audit, inventory, catalogue, dump, scrape, mirror, or extract the contents of an existing website — typically a customer/company site that is about to be redesigned, rebuilt, migrated, or refreshed. Triggers on phrases like 'audit this website', 'crawl every page on <domain>', 'we're rebuilding their site, get the current content', 'extract content from <URL> for a redesign', 'build a content map / IA from <domain>', 'give me everything on https://...', or any prompt that pairs a company URL/sitemap with the words redesign, rebuild, migration, refresh, content audit, site map, or inventory. Drives the Playwright MCP server (`@playwright/mcp`) to crawl up to a configurable cap of pages, captures every page lossless across 18 channels (text, raw HTML, accessibility tree, full metadata, OpenGraph, Twitter cards, JSON-LD, forms, navigation, links, images, embeds, documents, design tokens, console errors), and writes a dual-layout dump under `./<domain>-audit/` — a human-friendly `tree/` mirroring URL paths and an LLM-friendly `llm/` flat layout plus a single `site-index.json` manifest. Prefer this skill over ad-hoc browser automation; it owns the URL discovery, scope rules, throttling, cookie-banner dismissal, lazy-load handling, deduplication, and output formatting end-to-end."
---

# Website Content Audit

Drive the Playwright MCP server to produce a **lossless, structured snapshot
of a customer's existing website** that can be handed straight to a redesign
or rebuild project.

> **Authorization reminder.** Run this skill only against sites you have
> permission to crawl. The default config does **not** respect `robots.txt`
> because we assume friendly, customer-sanctioned scraping. State this out
> loud to the user before the first navigation if there is any doubt about
> authorization.

The full design rationale lives in [SPEC.md](SPEC.md). This file is the
runbook the agent follows.

## When to use this skill

Trigger on any task that combines a website URL (or a `sitemap.xml`, or a list
of URLs) with the intent to **understand, inventory, catalogue, or replace**
the current site. Examples:

- "Audit `https://example.com` and give me everything that's on the current site."
- "We're rebuilding their site — pull the existing content."
- "Crawl this sitemap and dump the pages: `https://example.com/sitemap.xml`."
- "Build a content map of `example.com` so we can scope a redesign."

If the user wants a single page extracted, or a one-off DOM interaction, use
the Playwright MCP tools directly without this skill — it's a multi-page
orchestrator.

## Required tools

This skill assumes the **Playwright MCP server** (`@playwright/mcp`) is
configured. The exact tool surface used here, with example calls, is
documented in [references/playwright-mcp-tools.md](references/playwright-mcp-tools.md).

If the MCP isn't available, stop and tell the user how to install it
(`npx @playwright/mcp@latest` and add it to their MCP config), then bail. Do
not attempt a fallback with curl / fetch / node — the lossless capture
guarantee depends on a real browser.

## Workflow

Follow these eight phases in order. Don't skip ahead — later phases depend on
earlier outputs being on disk.

### 1. Parse the request

From the user's prompt extract:

| Field | How to derive |
|---|---|
| `seed_kind` | `sitemap` if URL ends `.xml` or matches `*/sitemap*`. `list` if ≥2 URLs. Otherwise `homepage`. |
| `seed_value` | The URL or list as given. |
| `etld1` | The registrable domain of the seed host (e.g. `acme.com` from `www.shop.acme.co.uk` → `acme.co.uk`). Use the heuristic in [references/output-schemas.md](references/output-schemas.md) §Public Suffix. |
| `output_dir` | User-specified, else `./<etld1>-audit/`. |
| `max_pages` | User-specified, else **50**. |
| `throttle_ms` | User-specified, else **1000**. |
| `include_subdomains` | User-specified, else **true**. |
| `viewport` | User-specified, else **1440×900**. |
| `respect_robots` | User-specified, else **false**. |

Print a one-line plan to the user before any browser action:

> Auditing `acme.com` — seed: homepage, cap: 50 pages, output: `./acme.com-audit/`, throttle: 1000ms. Crawling subdomains. Not respecting robots.txt (friendly mode). Proceed.

### 2. Prepare the output directory

Create the layout described in [SPEC.md](SPEC.md) §5:

```
<output_dir>/
├── tree/
├── llm/
│   └── pages/
├── crawl-log.json     # initialize as {"events": []}
└── site-index.json    # initialize as the empty manifest skeleton
```

The empty manifest skeleton is in [references/output-schemas.md](references/output-schemas.md). Write it now so partial crawls always produce a valid, parseable file.

### 3. Discover URLs

Build the candidate queue with these rules in order:

1. **`seed_kind == "sitemap"`**: `browser_navigate` to the sitemap URL,
   then `browser_evaluate("() => document.documentElement.outerText")` to
   read the XML. Parse it. If it's a sitemap-index, recurse into each child
   sitemap (cap recursion at 5 sitemaps so a malicious index can't fan us
   out infinitely). Collect `<loc>` entries as the queue.
2. **`seed_kind == "homepage"`**: try `https://<host>/sitemap.xml` and
   `https://<host>/robots.txt` first. From `robots.txt` parse any
   `Sitemap:` lines and follow them. If sitemaps yield ≥1 URL, use them
   as the queue. Otherwise fall back to **on-page link discovery**: navigate
   to the seed, run the bundled extractor (see Phase 5), and seed the queue
   with the seed URL plus every same-eTLD+1 link from the result. The crawl
   loop will keep extending the queue from each captured page.
3. **`seed_kind == "list"`**: use the URLs as given. Do **not** auto-discover
   more.

Filter the queue:
- Strip tracking params (`utm_*`, `fbclid`, `gclid`, `ref`, `ref_src`, `mc_*`, `_hs*`, `msclkid`, `yclid`) and the URL fragment.
- Drop anything not in scope:
  - if `include_subdomains` is `true`, keep URLs whose host shares the eTLD+1 of the seed;
  - else keep URLs whose host equals the seed host exactly.
- Drop document URLs (`.pdf`, `.docx`, `.xlsx`, `.csv`, etc.) — record them on the discovering page instead, do not navigate to them.
- Deduplicate.
- Truncate to `max_pages`.

If the queue is empty after filtering, log it and stop with a clear error
("No in-scope URLs discovered from `<seed>`; check the seed URL or pass an
explicit list").

### 4. Configure the browser once

```text
browser_resize(width=1440, height=900)
```

Use the user-specified viewport if given. Don't call `browser_resize` again
during the crawl.

### 5. Per-page capture loop

For each URL in the queue, in order, do exactly this — and **do not**
parallelize. We want predictable throttling and an ordered `site-index.json`.

```text
for url in queue:
    record_event(url, "navigating")
    browser_navigate(url)
    browser_wait_for(time=1)                     # initial settle
    settle_dynamic_content()                     # see below
    dismiss_cookie_banner()                      # see below
    trigger_lazy_load()                          # see below

    snapshot = browser_snapshot()                # accessibility tree
    raw_html = browser_evaluate(
        function="() => document.documentElement.outerHTML"
    )
    extracted = browser_evaluate(
        function=<contents of scripts/extract.js verbatim>
    )
    errors = browser_console_messages(level="error")

    write_page_files(id, url, snapshot, raw_html, extracted, errors)
    update_site_index(id, url, extracted)
    if seed_kind != "list":
        enqueue_new_links_from(extracted, queue, scope_rules, max_pages)
    sleep(throttle_ms)
```

**`settle_dynamic_content()`** — a single `browser_evaluate` that returns
once `document.readyState === "complete"` AND no `<img>` has changed `src`
for 500ms, with an overall ceiling of 8 seconds. The exact JS snippet is in
[references/playwright-mcp-tools.md](references/playwright-mcp-tools.md). If
the ceiling fires, log a warning event but keep going.

**`dismiss_cookie_banner()`** — a single `browser_evaluate` that finds the
first visible `<button>` whose text matches
`/^(accept|agree|allow|got it|ok|continue|i agree|accept all)/i` inside an
element whose role is `dialog` or whose class/id contains
`cookie|consent|gdpr|banner`, and clicks it. Snippet in references. Best-effort
— if nothing matches, do nothing and don't fail.

**`trigger_lazy_load()`** — `browser_evaluate` that scrolls the page in 4
equal steps to `document.body.scrollHeight` with a 250ms wait between steps,
then scrolls back to top. Snippet in references.

**`write_page_files(id, ...)`** — `id` is a 4-digit zero-padded counter
starting at `0001` in the order pages are *captured* (not requested). For
each page write **all five** of:

1. `llm/pages/<id>/snapshot.yaml` — verbatim string from `browser_snapshot`.
2. `llm/pages/<id>/raw.html` — verbatim `outerHTML`.
3. `llm/pages/<id>/meta.json` — the extractor result + `console_errors` + `id` + capture timestamp.
4. `llm/<id>-<slug>.md` — per-page Markdown using the template in
   [references/markdown-template.md](references/markdown-template.md).
   `<slug>` is the URL path slugified (`/about/team` → `about-team`,
   homepage → `home`).
5. `tree/<path>/index.md` — same Markdown content, written into a folder
   structure mirroring the URL path (homepage → `tree/index.md`,
   `/about/team` → `tree/about/team/index.md`).

`update_site_index(...)` appends an entry to the `pages` array in
`site-index.json` and rewrites the file. (Yes, every iteration. The
file is small enough that the cost is irrelevant and a partial crawl is
always recoverable.)

`enqueue_new_links_from(...)` takes `extracted.links`, filters by the same
scope rules from Phase 3, drops anything already visited or queued, and
appends to the back of the queue — but never push past `max_pages` total.

**Per-URL error handling.** Wrap each iteration. On any failure (navigation
timeout, MCP error, extractor exception):

- Append `{ "url": url, "phase": "<phase>", "error": "<message>", "at": "<iso>" }` to `crawl-log.json`'s `events`.
- Continue with the next URL. Do not abort the crawl unless 5 consecutive
  pages fail (that signals the site is down or blocking us — stop and tell
  the user).

### 6. Aggregate design tokens

After the loop, read every `meta.json`, merge the `design_tokens` blocks, and
write `<output_dir>/design-tokens.json`. The aggregation rules:

- `samples`: keyed by selector (`body`, `h1`, …); for each, count occurrences
  of each value across pages and emit the **most common** alongside a
  `variants` array of `{value, count}`.
- `css_variables`: union of every page's `:root` custom properties; for each
  property the most common value plus variants.
- `colors_seen`: every distinct value found in any `color` /
  `backgroundColor` field, sorted by frequency.
- `fonts_seen`: every distinct `font_family` string, sorted by frequency.

### 7. Build `site-map.md`

Render two sections:

1. **Primary navigation** — from page `0001`'s `nav.primary` (the seed
   page's nav is the canonical one). Bullet list, one per top-level link.
2. **URL tree** — built from the captured URLs grouped by path. Render as
   a nested bullet list, sorted alphabetically.

### 8. Build `README.md` and self-check

Render `<output_dir>/README.md` from
[assets/readme-template.md](assets/readme-template.md), substituting the
placeholders. Then run a final self-check:

- Every `pages[].id` in `site-index.json` has all 5 referenced files on disk.
- `tree/index.md` exists.
- `design-tokens.json` is non-empty.
- The number of entries in `pages[]` equals the number of subdirectories in `llm/pages/`.

If any check fails, append the failure to `crawl-log.json` and tell the user
what's missing.

Print a final summary to the user:

> Captured **N**/**max_pages** pages from **eTLD+1** in **MM:SS**. **K** pages had console errors, **J** were skipped, **E** errored. Output: `./<output_dir>/`. Open `tree/index.md` for a human view, load `site-index.json` for tooling.

**Always end the run with a single concluding assistant message that
restates: pages captured, output directory, errors observed, and the next
thing the user should look at.** This is the message the user actually sees
— make it standalone and self-contained, even if you have already produced
output via tool calls. Do not finish on a tool call without a final summary
turn.

## Output guarantees (lossless contract)

For each captured URL, the dump retains, byte-for-byte where possible:

- The full final-rendered DOM (`raw.html`)
- The accessibility tree (`snapshot.yaml`)
- All `<meta>` tags, OpenGraph, Twitter card, JSON-LD blocks
- Heading hierarchy and visible text in reading order
- Every `<form>` with field types, labels, `action`, `method`
- Every `<a href>` with text, rel, target, classified by host
- Every `<img>`, `<iframe>`, `<video>`, `<audio>` URL with metadata
- Every linked document URL (`.pdf`, `.docx`, `.xlsx`, …)
- Per-page console errors
- A consistent set of computed-style samples for design tokens

What we **don't** do in v1:

- Download image/video/document binaries (URLs only).
- Authenticated crawls.
- Full-page screenshots.
- Visual regression / Lighthouse / SEO scoring.
- Translation or content rewriting.

## Common failure modes and how to handle them

| Symptom | Cause | What to do |
|---|---|---|
| All pages have `text_chars: 0` | Cookie banner intercepting content. | Re-run; if persistent, check `crawl-log.json` for the dismissal warning and consider passing the dismissal selector explicitly. |
| Navigation times out repeatedly | WAF blocking us. | Increase `throttle_ms`, reduce `max_pages`, or ask the user to whitelist your IP with the customer. |
| Queue stays at 1 (only the seed) | Sitemap unreachable AND seed has no in-scope links. | Probably an SPA with client-side routing; ask the user for an explicit URL list or a sitemap. |
| `design-tokens.json` is empty | The site uses inline styles only and no `:root` vars. | Expected for very old sites; the per-page samples in each `meta.json` still carry the data. |
| Captured count vastly under `max_pages` | Most discovered links pointed off-site or to documents. | Look at `crawl-log.json` for "out of scope" events; this is informational, not an error. |

## File map

- [SPEC.md](SPEC.md) — full design rationale (read this if rewriting the workflow).
- [references/playwright-mcp-tools.md](references/playwright-mcp-tools.md) — every MCP call this skill uses, with example payloads and the `settle/dismiss/scroll` JS snippets.
- [references/output-schemas.md](references/output-schemas.md) — JSON schemas for `site-index.json`, `meta.json`, `design-tokens.json`, `crawl-log.json`, and the eTLD+1 heuristic.
- [references/markdown-template.md](references/markdown-template.md) — the exact per-page Markdown template (drop-in).
- [scripts/extract.js](scripts/extract.js) — the in-page extractor handed to `browser_evaluate`. Read it once; pass its body verbatim to the MCP.
- [assets/readme-template.md](assets/readme-template.md) — top-level `README.md` skeleton.
