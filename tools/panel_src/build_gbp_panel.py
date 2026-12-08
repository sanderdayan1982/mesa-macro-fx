"""Build the GBP command center using the shared seven-tab layout."""
import json
from pathlib import Path

from tools.panel_src.build_jpy_panel import build as build_reference

ROOT = Path(__file__).resolve().parents[2]


def build():
    layout = build_reference().split("// JPY command center.", 1)[0]
    replacements = (
        ("JPY COMMAND CENTER", "GBP COMMAND CENTER"),
        ('class="hdr-logo">JPY', 'class="hdr-logo">GBP'),
        ('href="../gbp/">GBP', 'href="../gbp/" class="cur">GBP'),
        ('href="../jpy/" class="cur">JPY', 'href="../jpy/">JPY'),
        ("Bank of Japan · Treasury · Price transmission · Rates · Portfolio flows",
         "Bank of England · Treasury · Price transmission · Rates and money market"),
        ("Loading data/jpy/", "Loading data/gbp/"),
        ("const CCY='jpy'", "const CCY='gbp'"),
        ("(t581u)", "(t597u)"),
        ("4 rates → 5 portfolio flows", "4 rates"),
    )
    for old, new in replacements:
        layout = layout.replace(old, new)
    cfg = json.loads((ROOT / "config/gbp.json").read_text(encoding="utf-8"))
    texts = cfg["t597u"]["treasury_financing"]["control_text"]
    english = {key: texts[key] for key in ("method_en", "control_en", "syndication_note_en", "formula_url")}
    script = (ROOT / "tools/panel_src/gbp_layers.js").read_text(encoding="utf-8")
    script = "const financingText = " + json.dumps(english, ensure_ascii=False) + ";\n" + script
    provisional = cfg["t606u"]["provisional"]  # t607u: English column and status texts of the provisional-estimate error table
    script = "const provisionalText = " + json.dumps(
        {"columns": {k: v for k, v in provisional["columns"].items() if k.endswith("_en")}, "status_en": provisional["status_en"]},
        ensure_ascii=False) + ";\n" + script
    return layout + script + "\n</script>\n</body>\n</html>\n"


if __name__ == "__main__":
    (ROOT / "gbp/index.html").write_text(build(), encoding="utf-8")
