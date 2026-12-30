"""Bundle the offline hover design studio for a second device."""
from pathlib import Path

web = Path(__file__).resolve().parent / "web"
dest = web.parents[2] / "build" / "delta-hover.html"
page = (web / "hover.html").read_text(encoding="utf-8-sig")
for name in ("words.js", "hover.js", "katex.min.js"):
    tag = f'<script src="{name}"></script>'
    code = (web / name).read_text(encoding="utf-8-sig")
    if page.count(tag) != 1 or "</script" in code.lower():
        raise ValueError(f"Cannot inline {name}")
    page = page.replace(tag, "<script>" + code + "</script>")
license_text = (web / "KaTeX-LICENSE.txt").read_text(encoding="utf-8")
dest.parent.mkdir(exist_ok=True)
dest.write_text(page + "\n<!-- " + license_text + " -->", encoding="utf-8")
print(dest)
