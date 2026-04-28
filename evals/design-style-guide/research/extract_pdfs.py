"""One-off PDF extractor for the design-style-guide prior-art research.

Run with: uv run --with pypdf python evals/design-style-guide/research/extract_pdfs.py
Outputs per-PDF Markdown into evals/design-style-guide/research/pdf-extracts/
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[3]
PDF_DIR = ROOT / "temp"
OUT_DIR = ROOT / "evals" / "design-style-guide" / "research" / "pdf-extracts"
OUT_DIR.mkdir(parents=True, exist_ok=True)

PDFS = [
    "Bolt-December-2025-low.pdf",
    "brightline-2023.pdf",
    "Discord_BrandGuideline_051421.pdf",
    "GitHub-2026.pdf",
    "Sidney-univ-2023.pdf",
    "Truppe-2025.pdf",
]


def looks_like_heading(line: str) -> bool:
    """Heuristic: short, mostly uppercase or title-case, no terminal punctuation."""
    s = line.strip()
    if not s or len(s) > 80:
        return False
    if s.endswith((".", ",", ":", ";")):
        return False
    letters = [c for c in s if c.isalpha()]
    if not letters:
        return False
    upper_ratio = sum(1 for c in letters if c.isupper()) / len(letters)
    if upper_ratio > 0.7:
        return True
    # Title-case-ish (≥ half words start uppercase) and short
    words = s.split()
    if len(words) <= 8 and sum(1 for w in words if w[:1].isupper()) >= len(words) // 2 + 1:
        return True
    return False


def extract_one(pdf_path: Path) -> dict:
    reader = PdfReader(str(pdf_path))
    n_pages = len(reader.pages)
    pages_text: list[str] = []
    for i, page in enumerate(reader.pages):
        try:
            t = page.extract_text() or ""
        except Exception as e:
            t = f"<<extract error on page {i + 1}: {e}>>"
        pages_text.append(t)

    # Try the bookmark/outline tree first (most accurate IA)
    outline_lines: list[str] = []

    def walk(items, depth=0):
        for it in items:
            if isinstance(it, list):
                walk(it, depth + 1)
            else:
                title = getattr(it, "title", None) or str(it)
                outline_lines.append(f"{'  ' * depth}- {title}")

    try:
        walk(reader.outline)
    except Exception as e:
        outline_lines.append(f"<<outline error: {e}>>")

    # Heading-like lines per page (cap to keep output sane)
    headings_by_page: list[tuple[int, list[str]]] = []
    for i, txt in enumerate(pages_text):
        page_headings = []
        for line in txt.splitlines():
            if looks_like_heading(line):
                page_headings.append(line.strip())
                if len(page_headings) >= 6:
                    break
        if page_headings:
            headings_by_page.append((i + 1, page_headings))

    # First-page text often holds cover info (title, version, year)
    first_page = pages_text[0][:1500] if pages_text else ""

    # Color-value heuristic: hex codes, RGB triples, CMYK, Pantone
    color_hits: dict[str, set[str]] = {
        "hex": set(),
        "rgb": set(),
        "cmyk": set(),
        "pantone": set(),
    }
    full_text = "\n".join(pages_text)
    for m in re.finditer(r"#([0-9A-Fa-f]{6})\b", full_text):
        color_hits["hex"].add(m.group(0).upper())
    for m in re.finditer(
        r"\bR\s*[:=]?\s*(\d{1,3})\s*[,/ ]\s*G\s*[:=]?\s*(\d{1,3})\s*[,/ ]\s*B\s*[:=]?\s*(\d{1,3})\b",
        full_text,
        flags=re.IGNORECASE,
    ):
        color_hits["rgb"].add(f"R{m.group(1)} G{m.group(2)} B{m.group(3)}")
    for m in re.finditer(
        r"\bC\s*[:=]?\s*(\d{1,3})\s*[,/ ]\s*M\s*[:=]?\s*(\d{1,3})\s*[,/ ]\s*Y\s*[:=]?\s*(\d{1,3})\s*[,/ ]\s*K\s*[:=]?\s*(\d{1,3})\b",
        full_text,
        flags=re.IGNORECASE,
    ):
        color_hits["cmyk"].add(f"C{m.group(1)} M{m.group(2)} Y{m.group(3)} K{m.group(4)}")
    for m in re.finditer(r"\bPantone\s+[\w\-]+\b", full_text, flags=re.IGNORECASE):
        color_hits["pantone"].add(m.group(0))

    # Image / font name signals from page resources (best-effort, no images extracted)
    fonts_seen: set[str] = set()
    images_per_page: list[int] = []
    for page in reader.pages:
        try:
            res = page.get("/Resources", {})
            if hasattr(res, "get_object"):
                res = res.get_object()
            fonts = res.get("/Font", {}) if res else {}
            if hasattr(fonts, "get_object"):
                fonts = fonts.get_object()
            for _key, font_ref in (fonts.items() if hasattr(fonts, "items") else []):
                try:
                    fobj = font_ref.get_object() if hasattr(font_ref, "get_object") else font_ref
                    base = fobj.get("/BaseFont")
                    if base:
                        fonts_seen.add(str(base).lstrip("/"))
                except Exception:
                    pass
            xobj = res.get("/XObject", {}) if res else {}
            if hasattr(xobj, "get_object"):
                xobj = xobj.get_object()
            n_images = 0
            for _key, ref in (xobj.items() if hasattr(xobj, "items") else []):
                try:
                    obj = ref.get_object() if hasattr(ref, "get_object") else ref
                    if obj.get("/Subtype") == "/Image":
                        n_images += 1
                except Exception:
                    pass
            images_per_page.append(n_images)
        except Exception:
            images_per_page.append(0)

    return {
        "file": pdf_path.name,
        "pages": n_pages,
        "outline": outline_lines,
        "first_page_text": first_page,
        "headings_by_page": headings_by_page,
        "color_hits": {k: sorted(v) for k, v in color_hits.items()},
        "fonts": sorted(fonts_seen),
        "images_per_page_summary": {
            "total": sum(images_per_page),
            "max_on_a_page": max(images_per_page) if images_per_page else 0,
            "pages_with_images": sum(1 for n in images_per_page if n > 0),
        },
    }


def write_markdown(rec: dict) -> Path:
    name = rec["file"]
    md = OUT_DIR / (Path(name).stem + ".md")
    out = []
    out.append(f"# {name}\n")
    out.append(f"- **Pages:** {rec['pages']}")
    img = rec["images_per_page_summary"]
    out.append(
        f"- **Images:** {img['total']} total across {img['pages_with_images']} pages "
        f"(max {img['max_on_a_page']} on a single page)"
    )
    if rec["fonts"]:
        out.append(f"- **Embedded fonts ({len(rec['fonts'])}):** " + ", ".join(rec["fonts"][:30]))
    out.append("")

    out.append("## Outline / bookmarks")
    if rec["outline"]:
        out.extend(rec["outline"])
    else:
        out.append("_(no PDF outline / bookmarks present)_")
    out.append("")

    out.append("## Cover (first-page text excerpt)")
    out.append("```")
    out.append(rec["first_page_text"].strip() or "(empty)")
    out.append("```\n")

    out.append("## Heading-like lines per page (heuristic)")
    if rec["headings_by_page"]:
        for page_no, headings in rec["headings_by_page"][:80]:
            out.append(f"- **p.{page_no}** — " + " · ".join(headings))
    else:
        out.append("_(no heading-like lines detected)_")
    out.append("")

    out.append("## Color values mentioned in the PDF (heuristic)")
    ch = rec["color_hits"]
    out.append(f"- **HEX ({len(ch['hex'])}):** " + (", ".join(ch["hex"][:60]) or "_none_"))
    out.append(f"- **RGB ({len(ch['rgb'])}):** " + (", ".join(ch["rgb"][:30]) or "_none_"))
    out.append(f"- **CMYK ({len(ch['cmyk'])}):** " + (", ".join(ch["cmyk"][:30]) or "_none_"))
    out.append(f"- **Pantone ({len(ch['pantone'])}):** " + (", ".join(ch["pantone"][:30]) or "_none_"))
    out.append("")

    md.write_text("\n".join(out), encoding="utf-8")
    return md


def main() -> None:
    summary = []
    for name in PDFS:
        path = PDF_DIR / name
        if not path.exists():
            print(f"MISSING: {path}")
            continue
        try:
            rec = extract_one(path)
            md = write_markdown(rec)
            summary.append({
                "file": name,
                "pages": rec["pages"],
                "outline_entries": len(rec["outline"]),
                "fonts": len(rec["fonts"]),
                "images_total": rec["images_per_page_summary"]["total"],
                "hex_colors": len(rec["color_hits"]["hex"]),
                "wrote": str(md.relative_to(ROOT)),
            })
            print(f"OK  {name}  pages={rec['pages']}  -> {md.relative_to(ROOT)}")
        except Exception as e:
            print(f"FAIL {name}: {e}")
            summary.append({"file": name, "error": str(e)})

    (OUT_DIR / "_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nSummary written to {(OUT_DIR / '_summary.json').relative_to(ROOT)}")


if __name__ == "__main__":
    main()
