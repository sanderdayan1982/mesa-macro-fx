"""Build the JPY command center from the shared seven-tab layout."""
from pathlib import Path

from tools.panel_src.build_chf_panel import build as build_reference

ROOT = Path(__file__).resolve().parents[2]


def build():
    layout = build_reference().split("// CHF layers", 1)[0]
    for name in ("fB", "fM", "fBB"):
        start = layout.index(f"const {name}=")
        layout = layout[:start] + layout[layout.index("\n", start)+1:]
    replacements = (
        ("CHF COMMAND CENTER", "JPY COMMAND CENTER"),
        ('class="hdr-logo">CHF', 'class="hdr-logo">JPY'),
        ('href="../jpy/">JPY', 'href="../jpy/" class="cur">JPY'),
        ('href="../chf/" class="cur">CHF', 'href="../chf/">CHF'),
        ("SNB operations · Confederation auctions · bank transmission · SARON",
         "Bank of Japan · Treasury · Price transmission · Rates · Portfolio flows"),
        ("Loading data/chf/", "Loading data/jpy/"),
        ("const CCY='chf'", "const CCY='jpy'"),
        ("(t569u)", "(t581u)"),
        ("4 rates", "4 rates → 5 portfolio flows"),
    )
    for old, new in replacements:
        layout = layout.replace(old, new)
    script = (ROOT / "tools/panel_src/jpy_layers.js").read_text(encoding="utf-8")
    return layout + script + "\n</script>\n</body>\n</html>\n"


if __name__ == "__main__":
    (ROOT / "jpy/index.html").write_text(build(), encoding="utf-8")
