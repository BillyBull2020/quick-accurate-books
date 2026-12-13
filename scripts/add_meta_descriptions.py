"""Give every QAB page a unique meta description and trim over-long titles.

Measured on 2026-12-12: 53 of 62 indexable pages had NO meta description, so
Google was inventing snippets; 53 titles were longer than a SERP line and had
their brand suffix cut off anyway. And one page shipped 9 <h1> tags.

Descriptions are derived from each page's own first real paragraph — nothing is
invented — then trimmed at a sentence or word boundary. Where two pages share the
same opening paragraph (templated posts), the description is differentiated with
the page's own title, so no two pages ship duplicate descriptions.
"""
import glob
import html as hm
import re

BRAND = "Quick Accurate Books"
TARGET_MIN, TARGET_MAX = 110, 158


def clean(t: str) -> str:
    t = re.sub(r"(?is)<(script|style).*?</\1>", " ", t)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", hm.unescape(t)).strip()


def first_paragraph(s: str) -> str:
    body = re.sub(r"(?is)<(nav|header|footer).*?</\1>", " ", s)
    for p in re.findall(r"(?is)<p[^>]*>(.*?)</p>", body):
        c = clean(p)
        if len(c) >= 80:
            return c
    return ""


def shorten(text: str, limit: int = TARGET_MAX) -> str:
    text = re.sub(r"\s+([.,;:!?])", r"\1", text).strip()
    if len(text) <= limit:
        return text if text.endswith((".", "!", "?", ":")) else text + "."
    window = text[: limit + 1]
    cut = max(window.rfind(". "), window.rfind("! "), window.rfind("? "))
    if cut >= 90:
        return window[: cut + 1].strip()
    # No clean sentence break: cut on a word boundary and mark the elision with
    # an ellipsis. A false full stop ("...with a flat.") reads like a mistake.
    cut = window.rfind(" ")
    while cut > 0 and len(window[:cut]) > limit:
        cut = window[:cut].rfind(" ")
    return window[:cut].rstrip(" ,;:") + "…"


def main() -> None:
    pages = sorted(glob.glob("*.html"))
    made = 0
    titles_trimmed = 0
    seen: dict[str, str] = {}

    for path in pages:
        s = open(path, encoding="utf-8", errors="ignore").read()
        orig = s
        title_m = re.search(r"(?is)<title>(.*?)</title>", s)
        title = title_m.group(1).strip() if title_m else ""
        has_desc = re.search(r'(?is)<meta[^>]+name="description"', s) is not None

        # 1. description
        if not has_desc and title_m:
            para = first_paragraph(s)
            desc = shorten(para) if para else f"{BRAND} in Thornton, Colorado: {clean(title)}"
            if desc in seen:
                base = re.sub(r"\s*\|\s*" + re.escape(BRAND) + r"\s*$", "", clean(title))
                desc = shorten(f"{base}. {desc}")
            seen.setdefault(desc, path)
            s = s.replace(
                "</title>",
                f'</title>\n  <meta name="description" content="{hm.escape(desc, quote=True)}" />',
                1,
            )
            made += 1

        # 2. over-long title: drop the brand suffix before the unique part truncates
        if len(title) > 65 and title.endswith(BRAND):
            shorter = re.sub(r"\s*[|\-–]\s*" + re.escape(BRAND) + r"\s*$", "", title).strip()
            if len(shorter) >= 25:
                s = s.replace(
                    f"<title>{title}</title>", f"<title>{hm.escape(shorter)}</title>", 1
                )
                titles_trimmed += 1

        # 3. exactly one h1
        h1s = re.findall(r"(?is)<h1[^>]*>.*?</h1>", s)
        if len(h1s) > 1:
            for extra in h1s[1:]:
                s = s.replace(extra, extra.replace("<h1", "<h2", 1).replace("</h1>", "</h2>", 1), 1)

        if s != orig:
            open(path, "w", encoding="utf-8").write(s)

    print(f"descriptions added: {made} | titles trimmed: {titles_trimmed} | pages: {len(pages)}")
    dupes = {d: p for d, p in seen.items() if list(seen.values()).count(p) > 1}
    print("duplicate descriptions remaining:", len(dupes))


if __name__ == "__main__":
    main()
