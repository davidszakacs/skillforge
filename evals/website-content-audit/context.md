# Context — `website-content-audit`

## Problem statement

When designing a replacement website for a customer, we need a complete,
trustworthy snapshot of their current site as input. Manually inventorying a
50-page site is slow and lossy. We want a skill that, given a URL or sitemap,
drives the **Playwright MCP server** to crawl the site exhaustively and emit a
structured, **lossless** dump that downstream agents (and humans) can consume
when scoping and building the new site.

## Phase 1 — User decisions (locked)

### Crawl scope & input
- **Inputs accepted:** homepage URL **or** `sitemap.xml` URL **or** explicit list of URLs.
- **Boundaries:** follow same-host **and subdomains** of the registered domain
  (e.g. `acme.com`, `blog.acme.com`, `shop.acme.com`). External hosts are
  **recorded but not followed**.
- **Page cap:** default `50`, customizable per run.
- **`robots.txt`:** **not** respected by default — this is friendly,
  known-about scraping at the customer's request. (Skill must say so loudly.)
- **Throttle:** polite delay between requests (default ~1 req/sec) so WAFs
  don't block us. Customizable.
- **Auth:** **out of scope** for v1. No login, cookies, or staging passwords.

### Per-page capture (lossless = no information loss vs. these channels)
Captured:
- Full visible text + heading hierarchy
- Raw HTML snapshot (`document.documentElement.outerHTML`)
- Accessibility tree (`browser_snapshot`)
- Metadata: `<title>`, meta description, canonical, OpenGraph, Twitter cards, JSON-LD
- Forms: field names, types, labels, action URL, method
- Navigation menus + footer link inventory (the IA)
- Design tokens: detected colors, font families, font sizes

Explicitly **out of scope** for v1:
- Image binary downloads (alt text + URLs are still recorded)
- Video / iframe / embed transcripts
- Linked document downloads (PDFs etc. — URLs are still recorded)
- Full-page screenshots

### Output shape
Default output dir: `./<domain>-audit/` in the current working directory.
Two parallel layouts under it:
- `tree/` — mirrors the URL path tree, one folder per path, `page.md` per node (human-browseable in VS Code).
- `llm/` — flat per-page Markdown plus a single `site-index.json` manifest (LLM/tooling-friendly).
- Top-level files: `README.md`, `site-index.json`, `site-map.md`, `design-tokens.json`, `crawl-log.json`.

### Dynamic content
- Assume modern JS-heavy sites: wait for network-idle, dismiss cookie banners,
  scroll to trigger lazy-load before each capture.

### MCP server
- `@playwright/mcp@latest` (Microsoft, official). Confirmed installed in user's
  VS Code MCP config as the `playwright` server (stdio).

### Test sites for Phase 5
- https://www.aranspedition.com/
- https://routena.com/
- https://arlopass.com/
- https://excalimate.com/

---

## Phase 2 — Prior art

### Existing skills ecosystem
Searched the [skills.sh leaderboard](https://skills.sh/) and `npx skills find`
for: `crawl`, `audit`, `scraper`, `sitemap`, `site discovery`,
`migration prep`, `playwright`.

- **No specialized skill** exists for exhaustive site crawling, structured
  lossless dumps, or site-migration prep.
- Closest neighbour is `vercel-labs/agent-browser` (~219K installs) — a general
  Playwright-driven browser-automation skill, **not** a crawl pipeline. It
  doesn't cover URL discovery, multi-page orchestration, or structured dumps.

**Decision:** **Build new.** Nothing to extend.

### Playwright MCP tool surface (relevant subset)
Version pinned: `@playwright/mcp@latest` (v0.0.71 as of 2026-04-28, weekly
downloads ~1.5M).

Always-available tools we will rely on:

| Tool | Purpose in this skill |
|---|---|
| `browser_navigate` | Load a URL (and load `/sitemap.xml`, `/robots.txt`). |
| `browser_wait_for` | Wait for `text` / `time` to handle JS-heavy pages. |
| `browser_snapshot` | Capture the accessibility tree (semantic, lossless). |
| `browser_evaluate` | Run JS to extract raw HTML, metadata, links, design tokens, scroll, dismiss banners. |
| `browser_console_messages` | Capture per-page errors for the audit report. |
| `browser_network_requests` | Optional: inventory third-party requests / trackers. |
| `browser_resize` | Force a consistent viewport (default 1440×900). |
| `browser_close` | Clean up between crawls. |

Opt-in capabilities **not** required for v1: `network`, `storage`, `pdf`,
`devtools`, `vision`, `testing`. Keeps the install footprint minimal.

### Key technical notes
- **Sitemap & robots:** the MCP has no generic HTTP fetch tool. Approach:
  `browser_navigate` to `https://<host>/sitemap.xml`, then
  `browser_evaluate("() => document.documentElement.outerText")` to read the
  XML. Same for `robots.txt`. Cheap and reliable.
- **Lossy snapshot risk:** `browser_snapshot` returns the a11y tree, **not**
  HTML. To be truly lossless we must capture **both** the snapshot AND
  `outerHTML` per page.
- **Subdomain scope:** the skill must derive the registrable domain (eTLD+1)
  from the seed URL using the Public Suffix List heuristic, then accept any
  host whose eTLD+1 matches.
- **Persistence:** Playwright MCP keeps a persistent profile by default. For
  audits we want clean state per crawl — recommend launching with
  `--isolated` if the user can configure it; otherwise document a
  `browser_close` between runs.
- **Throttle / cap:** enforced by the skill workflow itself (the MCP doesn't
  rate-limit). Skill must keep a `visited` set and a `pending` queue so it
  never exceeds the page cap and never re-fetches.

---

## Open questions deferred to Phase 3 spec
1. Exact JS one-liner library for design-token extraction (computed styles
   sampled from headings, body, links, buttons).
2. Cookie-banner dismissal heuristic — generic "click any button matching
   `/accept|agree|allow|got it/i`" vs. an opt-in selector list.
3. Whether to include a small Python helper script (`scripts/normalize_url.py`)
   for eTLD+1 + URL canonicalization, or keep everything inline in the skill body.
