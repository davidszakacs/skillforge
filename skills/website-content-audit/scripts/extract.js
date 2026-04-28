// Bundled in-page extractor for the website-content-audit skill.
//
// Hand the contents of this file (as a single arrow function expression) to
// Playwright MCP's `browser_evaluate` once per page. Returns a single JSON
// object capturing every channel listed in SPEC.md §4.
//
// Constraints:
//   - Read-only DOM inspection. No network I/O. No `eval`. No mutation
//     beyond the controlled scroll the caller may have already done.
//   - Pure browser globals: `document`, `window`, `getComputedStyle`,
//     `URL`. No bundler, no external dependencies.
//   - Returns plain JSON-serializable data only.

() => {
  const MAX_TEXT_CHARS = 200_000; // Safety cap on visible-text dump per page.
  const MAX_LINKS = 2_000;
  const TRACKING_PARAMS = new Set([
    "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
    "fbclid", "gclid", "gbraid", "wbraid", "msclkid", "yclid", "mc_cid",
    "mc_eid", "ref", "ref_src", "_hsenc", "_hsmi", "hsCtaTracking",
  ]);

  const stripTracking = (urlStr) => {
    try {
      const u = new URL(urlStr, location.href);
      for (const k of [...u.searchParams.keys()]) {
        if (TRACKING_PARAMS.has(k)) u.searchParams.delete(k);
      }
      u.hash = "";
      return u.toString();
    } catch { return urlStr; }
  };

  // -- Metadata --------------------------------------------------------------
  const metaTags = [...document.querySelectorAll("meta")].map((m) => ({
    name: m.getAttribute("name") || null,
    property: m.getAttribute("property") || null,
    httpEquiv: m.getAttribute("http-equiv") || null,
    content: m.getAttribute("content") || null,
  }));

  const pickGroup = (prefix, attr) => {
    const out = {};
    for (const m of document.querySelectorAll(`meta[${attr}^="${prefix}"]`)) {
      const k = m.getAttribute(attr).slice(prefix.length);
      out[k] = m.getAttribute("content") || "";
    }
    return out;
  };

  const jsonld = [];
  for (const s of document.querySelectorAll('script[type="application/ld+json"]')) {
    try { jsonld.push(JSON.parse(s.textContent)); }
    catch (e) { jsonld.push({ _parse_error: String(e), _raw: s.textContent.slice(0, 2000) }); }
  }

  const canonical = document.querySelector('link[rel="canonical"]')?.href || null;

  const meta = {
    final_url: location.href,
    title: document.title || "",
    lang: document.documentElement.getAttribute("lang") || null,
    description:
      document.querySelector('meta[name="description"]')?.getAttribute("content") || null,
    canonical,
    tags: metaTags,
    opengraph: pickGroup("og:", "property"),
    twitter: pickGroup("twitter:", "name"),
    jsonld,
  };

  // -- Visible text + heading hierarchy --------------------------------------
  // Walk the DOM in document order; emit headings explicitly, paragraphs as
  // text blocks. Skip <script>, <style>, <noscript>, <template>, and elements
  // that are visually hidden.
  const isVisible = (el) => {
    if (!(el instanceof Element)) return true;
    const cs = getComputedStyle(el);
    if (cs.display === "none" || cs.visibility === "hidden" || +cs.opacity === 0) return false;
    if (el.hasAttribute("hidden") || el.getAttribute("aria-hidden") === "true") return false;
    return true;
  };
  const SKIP_TAGS = new Set(["SCRIPT", "STYLE", "NOSCRIPT", "TEMPLATE", "SVG", "CANVAS"]);
  const HEADING_TAGS = new Set(["H1", "H2", "H3", "H4", "H5", "H6"]);
  const BLOCK_TAGS = new Set([
    "P", "LI", "BLOCKQUOTE", "DT", "DD", "PRE", "FIGCAPTION", "TD", "TH", "SUMMARY",
  ]);

  const headings = [];
  const blocks = [];
  let textCharCount = 0;

  const walk = (node) => {
    if (textCharCount >= MAX_TEXT_CHARS) return;
    if (node.nodeType === 1) {
      if (SKIP_TAGS.has(node.tagName)) return;
      if (!isVisible(node)) return;
      if (HEADING_TAGS.has(node.tagName)) {
        const level = parseInt(node.tagName.slice(1), 10);
        const txt = (node.textContent || "").trim().replace(/\s+/g, " ");
        if (txt) {
          headings.push({ level, text: txt });
          blocks.push("#".repeat(level) + " " + txt);
          textCharCount += txt.length;
        }
        return;
      }
      if (BLOCK_TAGS.has(node.tagName)) {
        const txt = (node.textContent || "").trim().replace(/\s+/g, " ");
        if (txt) {
          blocks.push(txt);
          textCharCount += txt.length;
        }
        return;
      }
    }
    for (const child of node.childNodes || []) walk(child);
  };
  walk(document.body || document.documentElement);

  const content = {
    headings,
    text: blocks.join("\n\n").slice(0, MAX_TEXT_CHARS),
    text_chars: Math.min(textCharCount, MAX_TEXT_CHARS),
    truncated: textCharCount >= MAX_TEXT_CHARS,
  };

  // -- Forms -----------------------------------------------------------------
  const labelFor = (input) => {
    if (input.id) {
      const lbl = document.querySelector(`label[for="${CSS.escape(input.id)}"]`);
      if (lbl) return lbl.textContent.trim().replace(/\s+/g, " ");
    }
    const wrap = input.closest("label");
    if (wrap) {
      const clone = wrap.cloneNode(true);
      clone.querySelectorAll("input,select,textarea,button").forEach((n) => n.remove());
      return clone.textContent.trim().replace(/\s+/g, " ");
    }
    return input.getAttribute("aria-label") || input.getAttribute("placeholder") || null;
  };

  const forms = [...document.querySelectorAll("form")].map((f, i) => ({
    index: i,
    name: f.getAttribute("name") || f.getAttribute("id") || null,
    action: f.getAttribute("action") ? new URL(f.getAttribute("action"), location.href).href : null,
    method: (f.getAttribute("method") || "get").toLowerCase(),
    enctype: f.getAttribute("enctype") || null,
    fields: [...f.querySelectorAll("input,select,textarea")].map((el) => ({
      tag: el.tagName.toLowerCase(),
      type: (el.getAttribute("type") || (el.tagName === "TEXTAREA" ? "textarea" : "text")).toLowerCase(),
      name: el.getAttribute("name") || null,
      id: el.id || null,
      label: labelFor(el),
      placeholder: el.getAttribute("placeholder") || null,
      required: el.hasAttribute("required"),
      value: el.tagName === "SELECT"
        ? [...el.querySelectorAll("option")].map((o) => ({
            value: o.value, label: (o.textContent || "").trim(), selected: o.selected,
          }))
        : (el.getAttribute("value") || null),
    })),
  }));

  // -- Links -----------------------------------------------------------------
  const seedHost = location.hostname;
  // eTLD+1 is computed in the agent layer; here we just record the hostname
  // and let the caller classify cross-host links.
  const allLinks = [...document.querySelectorAll("a[href]")].slice(0, MAX_LINKS).map((a) => {
    let absolute = a.href;
    try { absolute = new URL(a.getAttribute("href"), location.href).href; } catch { /* ignore */ }
    const cleaned = stripTracking(absolute);
    let host = "";
    try { host = new URL(cleaned).hostname; } catch { /* ignore */ }
    return {
      href: cleaned,
      raw_href: a.getAttribute("href"),
      text: (a.textContent || "").trim().replace(/\s+/g, " ").slice(0, 240),
      title: a.getAttribute("title") || null,
      target: a.getAttribute("target") || null,
      rel: a.getAttribute("rel") || null,
      host,
      same_host: host === seedHost,
    };
  });

  // -- Navigation menus ------------------------------------------------------
  const collectLinks = (root) =>
    [...root.querySelectorAll("a[href]")].map((a) => ({
      href: stripTracking(a.href),
      text: (a.textContent || "").trim().replace(/\s+/g, " "),
    })).filter((l) => l.text);

  const primaryNavRoot =
    document.querySelector("nav[aria-label*='primary' i], nav[role='navigation'], header nav, nav")
    || document.querySelector("header");
  const footerRoot = document.querySelector("footer");

  const nav = {
    primary: primaryNavRoot ? collectLinks(primaryNavRoot).slice(0, 100) : [],
    footer: footerRoot ? collectLinks(footerRoot).slice(0, 200) : [],
  };

  // -- Images / embeds / documents ------------------------------------------
  const images = [...document.querySelectorAll("img")].map((img) => ({
    src: img.currentSrc || img.src || null,
    alt: img.getAttribute("alt"),
    width: img.naturalWidth || null,
    height: img.naturalHeight || null,
    loading: img.getAttribute("loading") || null,
  }));

  const embeds = [
    ...[...document.querySelectorAll("iframe")].map((el) => ({
      kind: "iframe",
      src: el.src || null,
      title: el.getAttribute("title") || null,
      width: el.getAttribute("width") || null,
      height: el.getAttribute("height") || null,
    })),
    ...[...document.querySelectorAll("video")].map((el) => ({
      kind: "video",
      src: el.currentSrc || el.src || null,
      poster: el.getAttribute("poster") || null,
      sources: [...el.querySelectorAll("source")].map((s) => ({ src: s.src, type: s.type })),
    })),
    ...[...document.querySelectorAll("audio")].map((el) => ({
      kind: "audio",
      src: el.currentSrc || el.src || null,
      sources: [...el.querySelectorAll("source")].map((s) => ({ src: s.src, type: s.type })),
    })),
  ];

  const DOC_EXT = /\.(pdf|docx?|xlsx?|pptx?|csv|rtf|odt|ods|odp)(\?|$)/i;
  const documents = allLinks.filter((l) => DOC_EXT.test(l.href)).map((l) => ({
    href: l.href, text: l.text, ext: (l.href.match(DOC_EXT) || [])[1]?.toLowerCase() || null,
  }));

  // -- Design tokens ---------------------------------------------------------
  const sample = (selector) => {
    const el = document.querySelector(selector);
    if (!el) return null;
    const cs = getComputedStyle(el);
    return {
      selector,
      color: cs.color,
      background: cs.backgroundColor,
      font_family: cs.fontFamily,
      font_size: cs.fontSize,
      font_weight: cs.fontWeight,
      line_height: cs.lineHeight,
      letter_spacing: cs.letterSpacing,
    };
  };

  // CSS custom properties declared on :root — useful design-system signal.
  const rootCs = getComputedStyle(document.documentElement);
  const cssVars = {};
  // CSSStyleDeclaration doesn't enumerate custom props; sniff via inline styles
  // and stylesheet rules. Best-effort.
  for (const sheet of [...document.styleSheets]) {
    let rules;
    try { rules = sheet.cssRules; } catch { continue; }
    if (!rules) continue;
    for (const r of rules) {
      if (r.selectorText === ":root" && r.style) {
        for (let i = 0; i < r.style.length; i++) {
          const prop = r.style.item(i);
          if (prop.startsWith("--")) cssVars[prop] = r.style.getPropertyValue(prop).trim();
        }
      }
    }
  }

  const design_tokens = {
    samples: [
      sample("body"),
      sample("h1"), sample("h2"), sample("h3"),
      sample("p"), sample("a"), sample("button"),
    ].filter(Boolean),
    css_variables: cssVars,
    body_background: rootCs.backgroundColor,
  };

  return { meta, content, forms, nav, links: allLinks, images, embeds, documents, design_tokens };
}
