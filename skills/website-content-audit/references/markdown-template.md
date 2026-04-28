# Per-page Markdown template

Drop-in template for both `tree/<path>/index.md` and `llm/<id>-<slug>.md`.
Render the same string into both — keep them byte-identical so a downstream
diff between layouts is always empty.

## Rendering rules

- Omit any section whose data is empty (no "(none)" filler except where
  explicitly noted below).
- Tables use GFM pipes; escape `|` in cell contents as `\|`.
- All times are ISO 8601 UTC.
- Truncate any single text block to 200,000 characters (the extractor
  already enforces this; this is a belt-and-braces reminder).

## Template

```markdown
---
id: {id}
url: {url}
final_url: {final_url}
status: {status}
title: {title|json}
captured_at: {captured_at}
lang: {lang}
---

# {title}

> {url}{# arrow if redirected #}{ "  →  " + final_url if final_url != url }

## Metadata

| Key | Value |
|---|---|
| Description | {meta.description} |
| Canonical   | {meta.canonical} |
| Language    | {meta.lang} |
| OpenGraph   | {meta.opengraph as inline list, e.g. `og:title=…, og:image=…`} |
| Twitter     | {meta.twitter as inline list} |
| JSON-LD     | {types from meta.jsonld, e.g. `Organization, WebSite`} |

## Headings

{rendered as a nested bullet list, indenting one level per heading level}

- H1 Acme — homepage
  - H2 What we do
    - H3 Logistics
  - H2 Customers

## Content

{content.text — already chunked into blocks separated by blank lines, with
markdown headings preserved at the relevant depth}

## Navigation on this page

**Primary**

- [Home](/) · [About](/about) · [Products](/products) · [Contact](/contact)

**Footer**

- [Privacy](/privacy) · [Terms](/terms) · [Careers](/careers)

## Forms

### Form 1 — `subscribe` (POST `/subscribe`)

| Field | Type | Label | Required | Notes |
|---|---|---|---|---|
| email   | email   | Your email | yes | placeholder: "you@example.com" |
| source  | hidden  |            | no  | value: "footer" |

### Form 2 — `contact` (POST `/api/contact`)

…

## Links ({links.length})

| # | Kind | Href | Text |
|---|---|---|---|
| 1 | internal  | /products | Products |
| 2 | subdomain | https://blog.acme.com/launch | Launch announcement |
| 3 | external  | https://twitter.com/acme | Twitter |
| … |           | …                              | …                       |

> Kind classification — `internal`: same host as the seed; `subdomain`:
> shares eTLD+1 but different host; `external`: different eTLD+1.

## Media

### Images ({images.length})

| Src | Alt | Dimensions | Loading |
|---|---|---|---|
| /img/hero.jpg | "Truck on highway at sunset" | 1920×1080 | eager |

### Embeds ({embeds.length})

| Kind | Src | Title |
|---|---|---|
| iframe | https://www.youtube.com/embed/abc123 | Acme intro video |

### Documents ({documents.length})

| Type | Href | Text |
|---|---|---|
| pdf  | /downloads/brochure.pdf | "Download our brochure" |

## Design tokens (sampled)

| Selector | Color | Background | Font | Size | Weight |
|---|---|---|---|---|---|
| body | rgb(20,20,20) | rgb(255,255,255) | Inter, sans-serif | 16px | 400 |
| h1   | rgb(0,0,0)    | …                | Inter, sans-serif | 48px | 700 |

## Console errors

{render as a fenced ```text block. If the extractor reported zero, write the
literal "_(none)_" line instead — this section is always present so the
absence of errors is itself a signal.}

```text
[error] Uncaught TypeError: Cannot read properties of undefined (reading 'foo')
        at https://example.com/static/app.js:42
```

## Files

- Raw HTML: `pages/{id}/raw.html`
- Accessibility snapshot: `pages/{id}/snapshot.yaml`
- Extractor output: `pages/{id}/meta.json`
```

## Notes

- The `Files:` paths are written **relative to the markdown file's own
  folder**. For `tree/about/index.md` that means
  `../../llm/pages/<id>/raw.html` — but most consumers will navigate via
  `site-index.json` instead, where the paths are written from the output
  root. Keep `tree/` paths root-relative if it simplifies your renderer;
  document whichever choice you make in the README.
- Don't render giant link tables inline if `links.length > 200`. Truncate to
  the first 200 with a "…and N more — see `meta.json` for the full list" line.
