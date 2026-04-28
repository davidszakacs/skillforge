# SPEC — `website-content-audit`

> Status: **DRAFT — awaiting Gate 1 approval**
> Owner: SkillForge orchestrator
> Phase 1+2 context: [evals/website-content-audit/context.md](../../evals/website-content-audit/context.md)

## 1. Purpose

Give an agent the ability to take a customer's existing website (a homepage
URL, a `sitemap.xml` URL, or a list of URLs) and produce an exhaustive,
structured, **lossless** snapshot of every page — text, raw HTML, accessibility
tree, metadata, navigation, forms, and design tokens — in a layout that is
readable both by humans (browsing in VS Code) and by downstream LLM/tooling
pipelines. Primary use case: feeding the snapshot into a website redesign /
rebuild project.

## 2. When the skill must trigger

The skill description must pull the model in for any of these phrasings (the
skill-creator playbook warns about under-triggering — we lean pushy):

- "audit / inventory / catalogue / dump this website"
- "scrape / crawl every page on `<domain>`"
- "extract content from a customer site for a redesign"
- "give me everything on `https://example.com`"
- "build a content map / site map / IA from `<domain>`"
- "we're rebuilding their site, get the current content"
- mentions of `sitemap.xml` + extraction
- any task that combines a customer/company URL + redesign / migration / rebuild / refresh

## 3. Inputs

The skill accepts one of three input shapes, detected automatically from what
the user provides:

| Input | Detection rule |
|---|---|
| **Homepage URL** | A bare URL whose path is empty, `/`, or non-`.xml`. Skill discovers more URLs via sitemap + on-page link extraction. |
| **Sitemap URL** | URL ending in `.xml` or matching `*/sitemap*`. Skill parses the XML (and any sitemap-index children) for URLs. |
| **Explicit URL list** | Newline- or comma-separated list of ≥2 URLs. Skill crawls exactly those, does not auto-discover. |

Optional parameters the user may pass (free-form in the prompt — the skill
parses them out, with sensible defaults):

| Param | Default | Notes |
|---|---|---|
| `max_pages` | `50` | Hard cap including the seed. |
| `output_dir` | `./<eTLD+1>-audit/` | e.g. `acme.com-audit/` |
| `throttle_ms` | `1000` | Delay between page captures. |
| `include_subdomains` | `true` | If false, restrict to the exact host. |
| `viewport` | `1440x900` | Forced via `browser_resize`. |
| `respect_robots` | `false` | Off by default per Phase 1 decision; user can flip on. |

## 4. What "lossless" means here (scope of capture)

For every page captured, the skill records — at minimum — these channels.
Anything not in this list is explicitly out of scope for v1.

| Channel | How it's captured | Stored as |
|---|---|---|
| Final URL (post-redirect) | `browser_evaluate("() => location.href")` | `meta.final_url` |
| HTTP status | from `browser_navigate` response (best-effort) | `meta.status` |
| `<title>` | `document.title` | `meta.title` |
| Meta tags | All `<meta>` (`name`/`property` + `content`) | `meta.tags[]` |
| Canonical URL | `<link rel=canonical>` | `meta.canonical` |
| OpenGraph | `meta[property^="og:"]` | `meta.opengraph{}` |
| Twitter card | `meta[name^="twitter:"]` | `meta.twitter{}` |
| JSON-LD | `script[type="application/ld+json"]` parsed | `meta.jsonld[]` |
| Visible text + heading hierarchy | Walked from a11y tree + DOM | `content.headings[]`, `content.text` |
| Raw HTML | `document.documentElement.outerHTML` | `raw.html` (separate file) |
| Accessibility tree | `browser_snapshot` | `raw.snapshot` (separate file) |
| Forms | `<form>` + descendant `<input>/<select>/<textarea>` (name, type, label, required) | `forms[]` |
| Navigation menus | `<nav>`, `<header> a`, `<footer> a` link inventory | `nav{}` |
| All hyperlinks | `<a>` with href, text, target, rel; classified internal/subdomain/external | `links[]` |
| Images | `<img>` src, alt, width, height (URLs only — **no binaries**) | `images[]` |
| Embeds | `<iframe>`, `<video>`, `<audio>` src + poster (URLs only) | `embeds[]` |
| Linked documents | `<a href>` ending `.pdf|.docx|.xlsx|.pptx|.csv` (URLs only) | `documents[]` |
| Design tokens | Computed styles sampled from `body`, `h1..h3`, `a`, `button`, `p` | `design_tokens{}` |
| Console errors | `browser_console_messages({level: "error"})` | `console_errors[]` |

## 5. Output layout

```
<output_dir>/
├── README.md             # Human entry point (see §5.1)
├── site-index.json       # Single-file manifest of every captured page (see §5.2)
├── site-map.md           # IA tree + navigation summary
├── design-tokens.json    # Aggregated tokens across all pages
├── crawl-log.json        # Per-URL crawl outcome (ok/skipped/error/timeout)
├── tree/                 # Layout A — mirrors URL tree (human-friendly)
│   ├── index.md          # = "/"
│   ├── about/
│   │   └── index.md
│   └── products/
│       └── widget/
│           └── index.md
└── llm/                  # Layout B — flat per-page (LLM/tooling-friendly)
    ├── 0001-home.md
    ├── 0002-about.md
    ├── ...
    └── pages/            # Raw payloads, one per page (referenced by site-index.json)
        ├── 0001/
        │   ├── raw.html
        │   ├── snapshot.yaml
        │   └── meta.json
        └── ...
```

### 5.1 `README.md` template

Generated at end of crawl. Sections in this exact order:

```
# <Site name or eTLD+1> — Content Audit
Captured: <ISO timestamp> · Pages: <N>/<cap> · Throttle: <ms>ms · Viewport: WxH

## Summary
- Seed input: <kind + value>
- Hosts crawled: list
- Total internal links: N · External links: N · Documents: N · Images: N
- Pages with console errors: N

## Information architecture
(rendered tree from `site-map.md`)

## Top-level design tokens
(aggregated from `design-tokens.json` — primary colors, font families, sizes)

## How to use this dump
- For humans: open `tree/`
- For LLMs: load `site-index.json`
- Raw HTML & a11y snapshots: `llm/pages/<id>/`
```

### 5.2 `site-index.json` schema (canonical manifest)

```json
{
  "schema_version": 1,
  "captured_at": "2026-04-28T12:00:00Z",
  "seed": { "kind": "homepage|sitemap|list", "value": "..." },
  "config": { "max_pages": 50, "throttle_ms": 1000, "viewport": "1440x900",
              "include_subdomains": true, "respect_robots": false },
  "stats": { "requested": 50, "captured": 47, "skipped": 2, "errored": 1 },
  "hosts": ["acme.com", "blog.acme.com"],
  "pages": [
    {
      "id": "0001",
      "url": "https://acme.com/",
      "final_url": "https://acme.com/",
      "status": 200,
      "captured_at": "2026-04-28T12:00:01Z",
      "title": "Acme Inc.",
      "meta": { "...": "..." },
      "content": { "headings": [...], "text_chars": 2143 },
      "forms": [...],
      "nav": { "primary": [...], "footer": [...] },
      "links": { "internal": N, "subdomain": N, "external": N },
      "images": N, "embeds": N, "documents": N,
      "console_errors": N,
      "files": {
        "markdown_tree": "tree/index.md",
        "markdown_flat": "llm/0001-home.md",
        "raw_html":     "llm/pages/0001/raw.html",
        "a11y_snapshot":"llm/pages/0001/snapshot.yaml",
        "meta_json":    "llm/pages/0001/meta.json"
      }
    }
  ]
}
```

### 5.3 Per-page Markdown template (used by both `tree/` and `llm/`)

```
---
id: 0001
url: https://acme.com/about
final_url: https://acme.com/about
status: 200
title: About Acme
captured_at: 2026-04-28T12:00:05Z
---

# About Acme

## Metadata
| Key | Value |
|---|---|
| Description | ... |
| Canonical   | ... |
| OpenGraph   | summary table |

## Headings
- H1 About Acme
  - H2 Our story
  - H2 The team

## Content
(visible text in reading order, with markdown headings preserved)

## Navigation on this page
- Primary nav: [Home](/), [About](/about), ...
- Footer: ...

## Forms
1. **Newsletter** — POST `/subscribe`
   - `email` (email, required) — label: "Your email"

## Links (47)
| # | Kind | Href | Text |
|---|---|---|---|
| 1 | internal | /products | Products |
| 2 | external | https://twitter.com/acme | Twitter |

## Media
- Images (3): table of src/alt/dimensions
- Embeds (1): YouTube iframe → https://...
- Documents (2): PDF, DOCX

## Console errors
(none) | ...

## Files
- Raw HTML: `pages/0001/raw.html`
- A11y snapshot: `pages/0001/snapshot.yaml`
```

## 6. Workflow the skill prescribes (the body of `SKILL.md`)

The body of SKILL.md walks the agent through these phases. Each phase is an
imperative section; the agent is told what to do, not asked to figure it out.

1. **Parse the user's request** → derive seed kind, eTLD+1, output dir, optional params.
2. **Discover URLs**:
   - If sitemap input → `browser_navigate` to it, `browser_evaluate` to read XML, recurse into sitemap-indexes.
   - If homepage input → `browser_navigate` to `/sitemap.xml` and to `/robots.txt` to find sitemap refs; if none, fall back to on-page link extraction.
   - If list input → use as-is.
   - Build the candidate queue, filtered by host scope, deduplicated, capped at `max_pages`.
3. **Configure browser** once: `browser_resize` to viewport.
4. **Per-page loop** (with `throttle_ms` between iterations):
   1. `browser_navigate(url)`.
   2. `browser_wait_for({time: 1})` then JS-driven wait for `document.readyState === "complete"` and network-idle proxy (no in-flight `<img>` loads via a short polling script).
   3. **Cookie-banner dismissal**: run a single `browser_evaluate` that finds the first visible button whose text matches `/accept|agree|allow|got it|ok|continue/i` inside elements with role `dialog` or class containing `cookie|consent|gdpr` and clicks it. Best-effort — don't fail the page if it doesn't work.
   4. **Lazy-load trigger**: scroll to bottom in 4 steps with 250ms delays.
   5. **Capture** in this order (so if anything fails we still have prior captures):
      - `browser_snapshot` → `pages/<id>/snapshot.yaml`
      - `browser_evaluate` to grab `outerHTML` → `pages/<id>/raw.html`
      - `browser_evaluate` for the bundled extractor (see §7) → `pages/<id>/meta.json`
      - `browser_console_messages({level: "error"})` → into `meta.json`
   6. **Discover new links**: from the just-captured links, push any in-scope, unseen URLs onto the queue (only if seed was homepage or list-with-`crawl=true`).
   7. **Render** the per-page Markdown into both `tree/` and `llm/` and update `site-index.json` + `crawl-log.json`.
5. **Finalize**: aggregate `design-tokens.json`, build `site-map.md` (IA from primary nav + URL hierarchy), render `README.md`, run a self-check (every page in `site-index.json` has all 5 files present).

## 7. Bundled assets

```
skills/website-content-audit/
├── SKILL.md
├── SPEC.md                          (this file)
├── evals/
│   └── evals.json                   (Phase 5 seed)
├── references/
│   ├── playwright-mcp-tools.md      (subset of MCP tools we use, with example calls)
│   ├── output-schemas.md            (full JSON schema for site-index.json)
│   └── markdown-template.md         (the per-page template, copy-paste source)
├── scripts/
│   └── extract.js                   (the in-page JS handed to browser_evaluate)
└── assets/
    └── readme-template.md           (README.md skeleton with Jinja-style placeholders)
```

`scripts/extract.js` returns a single JSON object with: meta tags, OG, Twitter,
JSON-LD, headings tree, visible text (in reading order), forms, nav menus,
links classified by host scope, images, embeds, documents, design tokens
(computed styles sampled from a fixed selector list). This keeps the SKILL.md
body short and lets the agent drop the file's contents into a single
`browser_evaluate({function: "..."})` call.

## 8. Risk register

| Risk | Mitigation |
|---|---|
| Customer's WAF blocks the crawl | Polite throttle default + clear error message telling user to slow it down or contact the customer. |
| Cookie banner intercepts content | Best-effort dismissal heuristic; if visible text length < 200 chars after dismissal, log warning in `crawl-log.json` for human review. |
| JS-rendered SPA never settles | Hard ceiling on per-page time (default 30s); page is still captured with whatever's there and flagged in `crawl-log.json`. |
| Infinite calendars / faceted search → URL explosion | Deduplicate by URL **after** stripping common query params (`utm_*`, `fbclid`, `gclid`, `ref`); page cap is the ultimate stop. |
| Subdomain scoping mistakes (e.g. user gives `www.acme.co.uk`) | Use a small bundled Public Suffix List subset for the eTLD+1 derivation; document the heuristic in references. |
| `respect_robots: false` is irresponsible without consent | SKILL.md body opens with a one-line authorization reminder ("only run this against sites you have permission to crawl"). Skill prints the same warning to stdout when it starts. |
| Bundled JS extractor running arbitrary code in the user's browser context | Extractor is read-only DOM inspection; no network I/O, no `eval`, no document mutation beyond scrolling. Reviewable in `scripts/extract.js`. |
| `os.system` / `shell=True` etc. | Not used. No bundled Python in v1. |

## 9. Non-goals (v1)

- Authenticated crawls
- Image / video / PDF binary downloads
- Full-page screenshots
- Visual regression / pixel diff
- Translation / language detection
- SEO scoring / Lighthouse audits
- Rewriting content for the new site

## 10. Phase 5 evals — what we'll measure

Seed sites (Phase 1 decision): aranspedition.com, routena.com, arlopass.com,
excalimate.com.

Eval prompts (drafted; assertions written in Phase 5):

1. **Sitemap-driven crawl, small site** — "Audit https://arlopass.com using its sitemap and produce the full content dump." Cap 20.
2. **Homepage-driven discovery** — "We're rebuilding routena.com — give me everything that's on the current site." No sitemap hint.
3. **JS-heavy SPA** — "Catalogue every page on https://excalimate.com so we can redesign it." Tests cookie/banner + lazy-load handling.
4. **Multi-language / multi-section marketing site** — "Crawl https://www.aranspedition.com and inventory it for a redesign."

Quantitative assertions (drafted in Phase 5) will check:
- `site-index.json` exists and validates against the schema.
- Every entry in `site-index.json` has all 5 referenced files present.
- Page count is within `[1, max_pages]`.
- `tree/` and `llm/` both present and non-empty.
- For seed=homepage: at least one captured URL must be the seed (post-redirect).
- For seed=sitemap: number of captured pages ≤ number of URLs in sitemap.
- `design-tokens.json` contains at least one color and one font family.
- No page Markdown is empty (text_chars > 0) unless explicitly flagged in `crawl-log.json`.

Qualitative review focus:
- Is the per-page Markdown actually usable as redesign input? (Reads naturally, IA is clear, forms readable.)
- Does the `README.md` summary give an at-a-glance picture of the site?
- Are the design tokens accurate enough to seed a new design system?

---

## Approval

**Gate 1:** Reply **"approved"** (or "approved with changes: ...") to proceed
to Phase 4 (build). Anything else and I'll iterate on this spec first.
