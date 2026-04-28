# Playwright MCP — tools used by `website-content-audit`

This is a curated, example-driven reference for the subset of
`@playwright/mcp` calls this skill makes. The full upstream tool list is at
<https://github.com/microsoft/playwright-mcp>. We deliberately rely only on
**always-available** tools — no opt-in `--caps` are required.

> Treat the snippets below as authoritative for *this skill*; if upstream
> tool names drift, update this file rather than the SKILL.md body.

## Tools used

| Tool | Purpose |
|---|---|
| `browser_resize` | Set a deterministic viewport once at the start of a crawl. |
| `browser_navigate` | Load each candidate URL (and `/sitemap.xml`, `/robots.txt`). |
| `browser_wait_for` | Coarse settling (`time: 1`) and text-based waits if needed. |
| `browser_evaluate` | Run the bundled JS extractor and the helper snippets below. |
| `browser_snapshot` | Lossless accessibility-tree capture per page. |
| `browser_console_messages` | Per-page console error capture. |
| `browser_close` | Clean shutdown after the crawl finishes. |

## Example calls

### Set viewport (once)

```jsonc
// browser_resize
{ "width": 1440, "height": 900 }
```

### Navigate to a page

```jsonc
// browser_navigate
{ "url": "https://example.com/about" }
```

### Capture the accessibility tree

```jsonc
// browser_snapshot
{}                       // no args → returns the full tree
```

The snapshot is yaml-ish text. Persist it verbatim to
`llm/pages/<id>/snapshot.yaml`.

### Get the raw HTML

```jsonc
// browser_evaluate
{ "function": "() => document.documentElement.outerHTML" }
```

### Run the bundled extractor

Pass the **body** of [`scripts/extract.js`](../scripts/extract.js) as the
`function` argument. Concretely, the file already starts with
`() => { ... }` — copy the whole expression in. The return value is the JSON
object documented in [output-schemas.md](output-schemas.md) (`meta.json`).

### Read console errors for the just-loaded page

```jsonc
// browser_console_messages
{ "level": "error" }
```

### Read robots.txt or sitemap.xml as text

There is no generic HTTP-fetch tool. Navigate, then read the rendered
plaintext / XML out of the document:

```jsonc
// browser_navigate
{ "url": "https://example.com/sitemap.xml" }

// browser_evaluate
{ "function": "() => document.documentElement.outerText" }
```

## Helper snippets

These are stable, dependency-free JS snippets handed to `browser_evaluate`.

### `settle_dynamic_content` — wait for readyState + image quiescence

Returns a string status (`"ready"`, `"timeout"`, or `"image-flux"`).

```js
async () => {
  const start = performance.now();
  const CEILING_MS = 8000;
  const QUIET_MS = 500;

  while (document.readyState !== "complete") {
    if (performance.now() - start > CEILING_MS) return "timeout";
    await new Promise((r) => setTimeout(r, 100));
  }

  const snapshotImgs = () =>
    [...document.images].map((i) => i.currentSrc || i.src).join("|");

  let last = snapshotImgs();
  let stableSince = performance.now();
  while (performance.now() - start < CEILING_MS) {
    await new Promise((r) => setTimeout(r, 100));
    const now = snapshotImgs();
    if (now === last) {
      if (performance.now() - stableSince >= QUIET_MS) return "ready";
    } else {
      last = now;
      stableSince = performance.now();
    }
  }
  return "image-flux";
}
```

### `dismiss_cookie_banner` — best-effort cookie/consent dismissal

Returns the matched button text, or `null` if nothing was clicked.

```js
() => {
  const ACCEPT = /^(accept|agree|allow|got it|ok|continue|i agree|accept all)\b/i;
  const SCOPE_RE = /cookie|consent|gdpr|banner|privacy/i;
  const isVisible = (el) => {
    const cs = getComputedStyle(el);
    if (cs.display === "none" || cs.visibility === "hidden" || +cs.opacity === 0) return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  };
  const inScope = (el) => {
    let n = el;
    while (n && n !== document.body) {
      if (n.getAttribute && (
        n.getAttribute("role") === "dialog" ||
        SCOPE_RE.test(n.id || "") ||
        SCOPE_RE.test(n.className || "")
      )) return true;
      n = n.parentElement;
    }
    return false;
  };
  for (const btn of document.querySelectorAll("button, [role='button'], a")) {
    const text = (btn.innerText || btn.textContent || "").trim();
    if (!text || text.length > 60) continue;
    if (!ACCEPT.test(text)) continue;
    if (!isVisible(btn)) continue;
    if (!inScope(btn)) continue;
    btn.click();
    return text;
  }
  return null;
}
```

### `trigger_lazy_load` — scroll in 4 steps then back to top

```js
async () => {
  const STEPS = 4;
  const PAUSE = 250;
  const h = () => document.body.scrollHeight;
  for (let i = 1; i <= STEPS; i++) {
    window.scrollTo({ top: (h() * i) / STEPS, behavior: "instant" });
    await new Promise((r) => setTimeout(r, PAUSE));
  }
  window.scrollTo({ top: 0, behavior: "instant" });
  return h();
}
```

## Notes & gotchas

- **No parallel tabs.** Drive the crawl sequentially. The MCP exposes a
  `browser_tabs` tool, but parallelizing breaks throttle accounting and the
  ordered ID assignment.
- **Snapshots can be large** on long pages. They're still cheaper than full
  screenshots, and we've already capped per-page text in the extractor.
- **Don't call `browser_route`** — that requires `--caps=network` and is not
  needed here.
- **Persistent profile.** Playwright MCP defaults to a persistent profile.
  If a user reports stale captures, recommend launching the MCP with
  `--isolated` so each crawl starts clean.
