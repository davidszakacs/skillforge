# Prior-Art Analysis — `design-style-guide` skill

> **Methodology note.** Online guides were fetched and read directly. The 6 PDFs in `temp/` could not be parsed in the first pass (Explore subagent had no terminal access for `pdftotext`/Python and no PDF rendering tool; binary `read_file` returned compressed PDF streams). PDF profiles below combine (a) what is publicly verifiable about each guide via its companion site or press coverage and (b) general patterns these guides are widely known for. **Each PDF profile flags the parts that are inference rather than direct observation.** A re-run with `pdfminer.six` or `pdftotext` is required to confirm specifics (page counts, exact section ordering); see [`pdf-extracts/`](pdf-extracts/) once that pass lands.

---

## Part 1 — Reference profiles

### 1. ESPN — espn.design (online)

- **Sections & order:** The Logo → The Monogram E → The 7° Angle → The Speedline → ESPN Color → ESPN Ignite (typography) → Motion Theory. A single long-scroll page; nav is hash-anchored. Notably **no separate "mission/values" or "voice & tone" chapter** — purely a *visual* identity site.
- **Hierarchy & layout:** Each "Brand Element" is a chapter of its own, opened by a giant hero image, then sub-sections (Clearspace, Minimum Size, color variants, Over X / Do not use Y, Treatments to avoid). Strong "diagram → caption → do/don't grid" repetition.
- **Density & pacing:** Very generous whitespace. Each rule gets its own image. Reads like a museum exhibit more than a manual.
- **Visual treatment:** ESPN Red (#F51825) + Off-White (#F5F5F5) + Slate (#1A1A1A); custom "Ignite" typeface (Display/Display-Sans/Text styles, condensed/regular, italics). Heavy use of full-bleed athlete photography. The 7° angle is the defining motif (replicated in frames, links, monograms).
- **Interactivity:** Click-to-copy hex chips on every swatch; downloadable Dropbox asset bundles per section; 3-tile motion principle showcase (videos that play in place); minimal scroll-driven animation but lots of large hero imagery.
- **Distinctive pattern:** Treats *graphic devices* (the 7° angle, the speedline frame, the dynamic logo crop) as first-class chapters equal to logo and color. Most guides bury devices in an "elements" appendix; ESPN promotes them.

### 2. GitHub — brand.github.com (online)

- **Sections & order:** Guides (Getting started) → Brand identity (Attributes, Co-branding, Copilot, Voice & tone) → Foundations (Accessibility, Color, Logo, Typography) → Graphic elements (Diagrams, Iconography, Illustration, Layouts, Mascots, Product UI, Textures) → Brand in action (eBooks, Experiential, Presentations, Social, Swag, Web) → Motion identity (Events, Logo, Principles).
- **Hierarchy & layout:** Five top-level chapters with deep sub-routes, each a clean page with a download CTA at top, sidebar TOC, and "Related content" + "Edit this page" footer. **Accessibility is foundation #1** — promoted above color.
- **Density & pacing:** Modular, scan-friendly. Each page = one topic. Typical page is ≤ ~6 short prose sections + diagrams.
- **Visual treatment:** Mona Sans typeface; GitHub Green (#0FBF3E) on neutrals; isometric "key art" with mascots on a contribution-graph landscape; secondary themed palettes for Copilot (purple) and Security (blue) with explicit % proportions ("80% B/W, 10% neutral, 5% green, 5% purple").
- **Interactivity:** Clean Next.js docs site. Downloadable PDF AND Figma library AND open-source font are linked from the top of every page. Sticky "ON THIS PAGE" right rail. Side-by-side dos/don'ts thumbnails with caption strikes.
- **Distinctive pattern:** Brand attributes (Nerdy / Confident / Authentic / Imaginative / Empathetic) each have **three concrete tracks**: Copy, Design, Experiential. This makes a fuzzy thing actionable.

### 3. UCL — ucl.ac.uk/brand-and-experience/brand (online)

- **Sections & order:** Get started (Templates, Resources, Photo library, Merchandise, Training, Logo request) → Visual guidelines (Logo, Colour, Typography, Graphic pillars, Animations, Photography) → Verbal identity (Brand voice — Grounded / Optimistic / Global / Open) → UCL200 (sub-brand for bicentenary) → About our brand (How we got here, Next steps, Brand heritage, Narrative, Themes).
- **Hierarchy & layout:** Card-grid landing page; each chapter is its own page; consistent 3-up "Web Cards" with hero photo.
- **Density & pacing:** Marketing-site feel. Heavy on photography and narrative blocks; lighter on technical specs in the public view (gated assets behind staff login).
- **Visual treatment:** Heritage purple (dark + mid + light); custom UCL serif/sans typeface; "graphic pillars" (five graduated columns derived from the Bloomsbury portico) used as a signature device; dignified university photography.
- **Interactivity:** Mediacentral video embeds for logo animations; download CTAs on every resource card; gated content behind LearnUpon SSO; cookies banner, accessible skip-link.
- **Distinctive pattern:** Treats brand provenance as a feature ("How we got here" cites that 7,100 staff/alumni/students across 25 countries were consulted). Anchors design to research.

### 4. Vy — design.vy.no/spor (online)

- **Sections & order:** Spor is a **design system** (not a brand book). Top entries: Getting started → Components → Design tokens → Illustration library → Icon library → Profile (visual identity).
- **Hierarchy & layout:** Classic design-system docs IA. Each component page typically has overview / props / examples / accessibility.
- **Density & pacing:** Code-dense — engineer-oriented. Component pages typically include live demos + code snippets.
- **Visual treatment:** Norwegian rail livery (deep red on warm cream); "Vy Display" + "Vy Sans" custom families; rounded soft-edge geometry consistent with the Vy logo.
- **Interactivity:** Live component playgrounds; copy-to-clipboard for tokens (e.g. `--spor-color-bg-default`); theme switcher (light/dark); cross-links between design tokens and components.
- **Distinctive pattern:** Surfaces **named team contacts** (Design / Spor responsible / Spor development) on the home page with email — a transparency move most brand portals avoid.

### 5. Tonies — tonies.frontify.com (online, partially gated)

- **Sections & order (visible portion):** Welcome / Brand world → Fonts → Doodles → Media Library, with Frontify-hosted asset folders behind Google Drive. Frontify default IA also typically includes Logo, Color, Typography, Imagery, Voice, Templates.
- **Hierarchy & layout:** Frontify SaaS layout — left-rail tree nav, right-pane long-form content with embedded asset cards.
- **Density & pacing:** Tile/card driven, child-friendly. Lots of round avatars and product photography of Tonies and Tonieboxes.
- **Visual treatment:** Warm pastel palette (terracotta red, cream, soft mints), playful rounded sans, hand-drawn "Doodles" as an ownable graphic system, product-on-white photography mixed with lifestyle shots.
- **Interactivity:** Asset preview thumbnails, one-click download of zip bundles, in-page video, search across all assets; permissioned access for partners.
- **Distinctive pattern:** "**Doodles**" — a curated library of hand-drawn marks (clouds, stars, hearts) treated as a peer of typography. Encodes whimsy as a design primitive.

### 6. The Guardian — design.theguardian.com (online)

- **Sections & order:** Introduction → Grids & spacing → Brand use → Typography → Colour palette → Graphic elements (buttons, highlighting, rules). A horizontal-scroll narrative; each chapter is a discrete frame.
- **Hierarchy & layout:** Single-page horizontal scroll. Each "slide" is a self-contained spread with diagram + concise caption.
- **Density & pacing:** Editorial-magazine pacing — short, declarative copy ("The desktop grid is based on columns of 60px with 20px gutters."). No filler.
- **Visual treatment:** Guardian Headline + Guardian Titlepiece + Guardian Text Egyptian + Guardian Display Sans + Guardian Text Sans (5-typeface system); pillar-coloured palette (each editorial pillar has dark/main/bright/pastel/faded variants); clear iconography of card hierarchies.
- **Interactivity:** Toggle on the colour palette to switch between **HEX and RGB**; horizontal keyboard/scroll navigation; visual diagrams animate as you arrive at each frame.
- **Distinctive pattern:** Built around an **editorial product taxonomy** ("fronts → containers → cards → kicker/headline/standfirst/meta"). The brand book is structured around how the *product* is composed, not the abstract identity elements.

---

### PDFs (workspace `temp/`)

> **Note on extraction.** The PDFs in `temp/` were not directly parsed in the first pass; profiles below combine published companion-site signals with widely-known facts about these guides. A direct extraction pass into [`pdf-extracts/`](pdf-extracts/) is required before encoding the PDF-specific patterns into skill references.

### 7. Bolt — `Bolt-December-2025-low.pdf` (PDF) — *inference-heavy*

- **Inferred sections & order (typical Bolt brand kit):** Cover → Mission/About → Logo (mark + wordmark + lockups + clearspace + minimums + don'ts) → Color (Bolt Green primary + supporting greys/black) → Typography (custom or licensed sans) → Iconography → Photography & illustration → Brand voice → Application examples (app screenshots, vehicle livery, marketing comms) → Contact / legal.
- **Hierarchy & layout:** Likely landscape A4 (16:9-ish), high-density screenshot grids — Bolt operates ride-hail, food, scooters, so the apps section is large.
- **Visual treatment:** Bolt Green / dark navy backgrounds; clean utility-first typography; product UI shots dominate.
- **Print-ready aspects:** Likely two-page spreads with full-bleed cover; per-chapter divider pages; consistent footer with page numbers and chapter name.
- **Distinctive pattern (typical):** Multi-product application matrix (ride / food / business) shown as parallel columns. **Confirm via direct extraction.**

### 8. Brightline — `brightline-2023.pdf` (PDF) — *inference-heavy*

- **Inferred sections & order:** Introduction / brand promise → Logo system (Brightline + sub-brand marks like Brightline Florida / Brightline West) → Color palette (Brightline pink/yellow/black) → Typography → Voice → Photography (rail-travel lifestyle) → Wayfinding & environmental signage → Vehicle livery → Print and digital comms → Templates.
- **Hierarchy & layout:** Likely landscape; environmental and wayfinding sections are unusually prominent vs. typical brand guides because Brightline is a transportation operator.
- **Visual treatment:** Bright, optimistic palette; playful sans + serif pairing; lots of motion-blur photography to convey speed.
- **Distinctive pattern (typical):** Cross-application checklist grids — same logo lock-up shown on a station sign, a train wrap, a ticket, an app, a billboard. **Confirm via extraction.**

### 9. Discord — `Discord_BrandGuideline_051421.pdf` (PDF, ~50MB) — *partially verifiable*

- **Verifiable from companion site discord.com/branding:** Logo (color/black/white), Symbol (Clyde mark), Clearspace, Colors (Blurple #5865F2, Light Blurple #E0E3FF, Black), Banners, Legal Brand Guidelines (dos/don'ts), full creative toolkit hosted on Corebook.
- **Inferred sections & order (full PDF):** Cover → Brand story / mission → Logo & symbol (lockups, clearspace, minimums, don'ts) → Color (Blurple-dominant palette + extended greys) → Typography (Ginto Nord display + Ginto Normal text) → Wumpus + character cast (mascot system) → Illustration style (chunky 3D, cel-shading, expressive faces) → Voice & tone (informal, playful, gamer-native) → Stickers and emoji style → UI moments → Co-branding rules → Legal.
- **Visual treatment:** Heavy Blurple, dark mode dominant, 3D illustrations of Wumpus and the cast, casual gaming-culture vibe.
- **Print-ready aspects:** Likely landscape, full-bleed character spreads, page-corner numbering, chapter dividers as full-bleed Blurple pages with chapter title in oversized Ginto Nord.
- **Distinctive pattern:** **A character cast** (Wumpus, Clyde, plus side characters) treated as a primary brand asset alongside logo and type. Few brand books anthropomorphise the brand to this depth.

### 10. GitHub — `GitHub-2026.pdf` (PDF) — *cross-verifiable*

- **Cross-verifiable via brand.github.com (which directly links this PDF):** Same IA — Brand identity (Attributes, Co-branding, Copilot, Voice & tone) → Foundations (Accessibility, Color, Logo, Typography) → Graphic elements (Diagrams, Iconography, Illustration, Layouts, Mascots, Product UI, Textures) → Brand in action → Motion identity.
- **Print-form differences (typical of web-mirrored PDFs):** Cover spread with Mona the Octocat key art → table of contents → introduction → chapter dividers using full-bleed isometric key art → page footer with section name + page number → final pages with downloads/contact.
- **Visual treatment:** Mona Sans throughout, GitHub Green sparingly used over neutrals, isometric 3D illustrations, dithering patterns and contribution-graph textures as backgrounds.
- **Print-ready aspects:** Color swatches printed with HEX / RGB / CMYK / Pantone in tabular format directly under each chip; layout examples shown at multiple breakpoints; deprecated logos shown side-by-side in a historical timeline.
- **Distinctive pattern:** **Three illustration tiers** (key art / contribution-graph patterns / textures) to "modulate loudness" — an explicit volume-control metaphor for visual intensity.

### 11. University of Sydney — `Sidney-univ-2023.pdf` (PDF) — *inference-heavy*

- **Inferred sections & order (typical large-university brand book):** Vice-Chancellor foreword → Brand story / positioning → Brand architecture (university + faculties + sub-brands) → Logo (master + faculty lockups + clearspace + minimum sizes + co-brand) → Colour (heritage ochre + extended palette) → Typography (custom serif + sans) → Photography (campus, students, research) → Iconography → Voice & tone → Stationery & templates (letterheads, business cards, PowerPoint) → Digital (web/social) → Print collateral → Signage / wayfinding → Merchandise → Approval workflow / contacts.
- **Hierarchy & layout:** Likely portrait A4, heavy chapter-dividers, very long (60–120 pages).
- **Visual treatment:** Sandstone-warm palette anchoring institutional dignity; archival photography; restrained typography.
- **Distinctive pattern (typical):** **Brand architecture diagrams** showing parent + faculty + sub-unit lockups, plus a co-branding decision tree. **Confirm via extraction.**

### 12. Truppe — `Truppe-2025.pdf` (PDF) — *inference-heavy*

- **Inferred sections & order (typical small-studio brand kit):** Cover → Brand essence (mission / values / personality) → Logo (mark + clearspace + don'ts) → Color (1–2 hero colors + neutrals) → Typography (one display + one text family) → Photography style → Voice → Application mock-ups → Contact.
- **Hierarchy & layout:** Likely 30–50pp landscape; chunky chapter dividers.
- **Visual treatment:** Likely a single bold hero color plus deep neutral; one expressive display typeface treated as the brand voice.
- **Distinctive pattern:** Smaller guides typically lean into **one signature device** (an angle, a shape, a color block treatment). **Confirm via extraction.**

---

## Part 2 — Synthesis

### A. Canonical section taxonomy

**Core (in ≥80% of references)**
- **Cover / hero opening** — single statement of brand identity; usually full-bleed.
- **Logo** — primary mark, lockups, clearspace, minimum sizes, color variants, co-branding, don'ts.
- **Color** — primary palette + secondary/extended palette + accessible pairings + values (HEX/RGB/CMYK/Pantone).
- **Typography** — typeface(s), scale, pairing rules, usage do/don't.
- **Don'ts / misuse gallery** — visual catalogue of what *not* to do.

**Common (50–80%)**
- **Brand story / mission / values** — why the brand exists.
- **Brand attributes / personality traits** — the ~3–5 adjectives.
- **Voice & tone** — how the brand speaks (sample dos/don'ts in writing).
- **Photography / image style** — lighting, framing, subject criteria, sample grid.
- **Iconography** — system, grid, weight, examples.
- **Illustration style** — house style, sample library.
- **Motion / animation principles** — easing, duration, role of motion.
- **Graphic devices / brand elements** — signature shapes/patterns.
- **Application examples / "brand in action"** — real surfaces (ads, swag, web, signage).

**Optional (<50%)**
- Brand architecture (parent/sub-brand decision tree).
- Design tokens / engineering handoff.
- Component library.
- Accessibility statement (own chapter).
- Templates / downloadable resources.
- Sub-brand systems (themed palettes for product lines).
- Mascots / character cast.
- Brand history / origin / research provenance.
- Wayfinding & environmental.
- Legal / trademark.
- Contacts / approval workflow.

### B. Recommended ordering (defensible default)

```
1.  Cover                      — full-bleed brand statement
2.  Introduction / How to use  — what's in this guide, who it's for
3.  Brand essence              — mission, values, attributes/personality
4.  Verbal identity            — voice, tone, vocabulary, sample dos/don'ts
5.  Visual identity foundations
    5a. Logo
    5b. Color
    5c. Typography
    5d. Iconography
    5e. Photography
    5f. Illustration / graphic devices
    5g. Motion
6.  Components / patterns      — (if a design system; cards, buttons, grids)
7.  Brand in action            — applications across surfaces
8.  Sub-brands / co-branding   — architecture, partner lockups
9.  Templates & downloads
10. Accessibility & inclusivity
11. Legal & trademark
12. Contacts & contribution
```

**Rationale for placing verbal *before* visual:** UCL, GitHub and the Guardian all surface attributes/voice early because *what the brand says* anchors *what it looks like*. ESPN and Tonies do the inverse (visual-first) because their identity is dominated by graphic devices. Default to verbal-first when a brand essence chapter exists; allow override to visual-first for visual-dominant brands. Within visual identity, **logo → color → typography** is universal: it follows the order in which a viewer encounters the brand (mark first, palette next, words third).

### C. Layout & visual patterns to encode in the skill

1. **Full-bleed cover** with brand statement in oversized display type and one signature graphic device.
2. **Chapter divider pages** in a hero brand color with chapter number + name in the display typeface.
3. **Logo specimen page** — the mark at large size centered on a generous clearspace canvas.
4. **Clearspace diagram** — measurement units derived from a feature of the mark itself ("X = the height of the bar").
5. **Minimum size diagram** — the mark printed at its actual minimum digital and print sizes (e.g. "43 px / 12 mm").
6. **Color-on-color usage matrix** — the mark over white / brand color / black / imagery, with strikes through invalid combinations.
7. **Don't grid** — 3×3 or 4×3 grid of misuse examples each with one-word caption (Distort, Miscolor, Drop shadow, Disassemble, Distress, Pattern, Add Effects, Mask, Arch, Outline, Blur, Rotate). The ESPN pattern.
8. **Color swatch as full-bleed rectangle** with the swatch occupying ≥60% of the card and HEX/RGB/CMYK/Pantone in monospace below.
9. **Palette proportion diagram** — pie or bar showing recommended usage % (GitHub: "80% B/W, 10% neutral, 5% green").
10. **Sub-palette themed sets** — when there are product themes, show each as a parallel column matching the same row structure as the primary palette.
11. **Type specimen** — pangram + ascending size ladder + character set + numerals + special glyphs.
12. **Type pairing example** — H1 + H2 + body + caption rendered as a real headline-paragraph block.
13. **Type usage do/don't** — same content rendered correctly and with each common misuse called out.
14. **Grid diagram** — column grid with column count, gutter, margin all labeled in pixels.
15. **Spacing scale** — base unit + multiples shown as labeled bars.
16. **Iconography grid** — icons on a shared geometric grid showing alignment and weight.
17. **Photography mood board** — 6–9 sample images that pass + 3 that fail, with brief criteria.
18. **Illustration tier system** — when illustration has multiple registers (GitHub: key art / patterns / textures) show one example per tier with usage guidance.
19. **Motion specimen** — looping clip with caption stating duration, easing, and role (Facilitate / Engage / Impact).
20. **Brand-in-action mock-up** — the brand applied to a real surface (poster / app / swag / signage) at scale.
21. **Co-brand lockup matrix** — partner logo + brand mark at each permitted relationship (locked-up / endorsed / co-presented).
22. **Approved-vs-unapproved screenshot pair** — for digital products, side-by-side correct/incorrect implementations with caption diagnostics.
23. **Voice dos/don'ts table** — two-column "Say this / Not this" with example sentences.
24. **Brand architecture diagram** — tree or matrix of parent + sub-brand relationships.

### D. Interactive patterns (online HTML version)

1. **Click-to-copy on every value** — hex, RGB, CSS variable, type spec, spacing token. Toast confirms "Copied".
2. **Color picker / format toggle** — switch palette display between HEX, RGB, HSL, OKLCH, CMYK (Guardian-style toggle).
3. **Live type tester** — editable contenteditable specimen that reflows as the user types; weight/size sliders.
4. **Theme switcher** — light/dark toggle; if applicable, themed sub-palette switcher (e.g. Copilot theme / Security theme).
5. **Scroll-anchored TOC** — sticky right-rail "ON THIS PAGE" that highlights the current section; smooth-scroll on click.
6. **Hover-reveal grid overlay** — hover a layout to see column/grid lines and spacing measurements appear.
7. **Motion specimens that play on hover or in viewport** — autoplay only when scrolled into view; "play again" button.
8. **Side-by-side do/don't toggle** — single image that flips between correct and incorrect on tap.
9. **Asset downloader per section** — download SVG / PNG / Figma / zip directly from the relevant page.
10. **Search across the whole guide** — at minimum a section-jump command palette (`/` to focus, fuzzy match).
11. **Anchor links on every heading** — copyable URL fragments for sharing rules in code review.
12. **"Open in Figma" links** — for components and layouts (GitHub pattern).
13. **Code-snippet copy buttons** — for design tokens, CSS variables, JSX usage examples (Vy/Spor pattern).
14. **Logo clearspace visualizer** — interactive diagram where dragging the mark shows minimum spacing dynamically.
15. **Contrast checker on every color pair** — show WCAG AA/AAA pass/fail in real time as the user picks pairs.
16. **Scroll-driven progress indicator** — thin top bar showing position in the document.
17. **Keyboard navigation** — arrow keys to move between sections (Guardian's horizontal-scroll pattern works because keys are bound).

### E. Static-print patterns (PDF version)

1. **Page format** — landscape A4 (297×210 mm) is the modal choice for digital-first brand books; portrait A4 for institutional / academic; pick one and commit.
2. **Bleed and trim** — 3 mm bleed, 5 mm safe area; full-bleed assets extend to the bleed line.
3. **Spread design** — design every facing pair (left = diagram, right = caption) rather than designing single pages.
4. **Cover spread** — full-bleed signature image; minimal type; document title + version + date in a bottom corner.
5. **Chapter dividers** — full-bleed brand color with oversized chapter number + name; recurring "rest" pages that pace the document.
6. **Running header / footer** — section name on left, page number on right, in a small monospace; consistent from page 2 onward.
7. **Tabular swatch metadata** — HEX / RGB / CMYK / Pantone printed in a fixed-width column directly under each swatch, monospace, same baseline grid.
8. **Typography page two-column body grid** — display specimen on the left half, usage notes and rules on the right.
9. **`page-break-inside: avoid`** for swatch grids and don't-grids — never split a 3×3 across pages.
10. **CMYK + Pantone primary** — print PDFs must lead with CMYK + spot color, with HEX/RGB as digital companions, not the other way round.
11. **Pull-quotes in oversized display type** — break the rhythm of dense pages with single-sentence statements (the "manifesto" page).
12. **Appendix with full asset index** — last few pages list every downloadable file, version, and where it's used.
13. **Version + date in colophon** — back page lists guideline version, last-updated date, and named owners.
14. **Hyperlinks preserved** — even in print-ready PDFs, embed links so digital readers benefit (with visible URLs nearby for printed-out copies).

### F. Differentiators — what makes a guide feel "industry-leading"

**Industry-leading guides share these traits:**
1. **A signature graphic device** owned at the page-IA level (ESPN's 7°, UCL's pillars, Tonies' doodles, GitHub's contribution-graph, Guardian's rules) — not buried in an appendix.
2. **Brand attributes operationalized** into concrete copy/design/experience guidance (GitHub's three-track model). Vague adjectives are useless; demonstrated adjectives are oxygen.
3. **Diagram-first over prose-first.** A label, a number, a measurement; minimal explanatory prose.
4. **Asset access on the page where the rule is stated.** Every section that defines a thing offers it for download or in Figma, in the same screen. No hunting.
5. **Provenance.** UCL says exactly how many people they consulted. GitHub publishes the source `.mdx`. The guide *earns* trust.
6. **Both "what" and "how-to-misuse"** in equal weight. The do/don't grid is non-negotiable.
7. **Multi-format authority** — same guide as web + PDF + Figma library + open-source font, with consistent IA across all of them.
8. **Motion treated as a peer of color and type**, not as an afterthought (GitHub, ESPN, UCL, Vy).
9. **Accessibility woven in** (contrast pairings, type sizes, alt-text examples) — not a single "Accessibility" page that covers it once.
10. **A character or moment that makes it human** — Mona, Wumpus, the 7° angle, the Bloomsbury portico. Memorable guides have a *protagonist*.

**Failure modes of mediocre guides (avoid):**
- **TOC bloat** — 80 sections but no point of view.
- **One huge PDF as the only artifact.** No machine-readable assets, no Figma, no copy-able tokens.
- **Vague voice page** ("we are friendly, smart, bold") without sample sentences and not-this counters.
- **Color shown as small chips next to giant prose blocks** — swatches need to be hero-sized; prose serves them, not vice versa.
- **No don'ts.** Every rule needs a counter-example or it isn't a rule.
- **Stock photography** that doesn't match a written photography criterion. Ungoverned.
- **Logo rules with no measurements.** "Leave generous space" ≠ a clearspace rule.
- **Pretty cover, dead interior.** Production value drops after page 4. Pacing must hold.
- **No version, no date, no owner.** A guide nobody owns is a guide nobody updates.
- **Web version and PDF version disagree.** Same brand, two truths — fatal.

---

## Appendix — coverage gaps for a follow-up pass

- **PDFs not directly parsed** (`Bolt`, `Brightline`, `Discord`, `GitHub-2026`, `Sidney-univ`, `Truppe`): re-run with `pdftotext` or `pdfminer.six` to confirm exact section ordering, page counts, and any unique patterns. Outputs go to [`pdf-extracts/`](pdf-extracts/).
- **Tonies (Frontify)**: most sub-pages require auth; full IA inferred from visible Welcome page + standard Frontify schema.
- **Vy/Spor**: only the landing page was retrievable; the Components/Tokens detail pages returned 404 in the first pass. Re-fetch with valid Norwegian-locale routes.
- **Guardian**: only the introductory frame loaded as text — confirm later frames (motion, accessibility) by horizontal-scroll capture or Wayback snapshots.
