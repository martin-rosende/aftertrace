"""Publish only the deterministic built-in fixture with a link back to its source."""
from pathlib import Path

from aftertrace.cli import demo, render

page = render(demo()).replace(
    "<footer>",
    """<nav aria-label="Project" style="margin-top:22px;display:flex;gap:18px;align-items:center;flex-wrap:wrap">
<a href="https://github.com/martin-rosende/aftertrace#try-it-in-a-minute" style="color:#56e1ce">Run on your machine ↗</a>
<a href="https://github.com/martin-rosende/aftertrace" style="color:white">View source on GitHub ↗</a>
</nav><footer>""",
)
assert "Run on your machine" in page
Path("docs/index.html").write_text(page, encoding="utf-8")
