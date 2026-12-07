"""Build the CHF command center from the NZD layout and history chart."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]


def build():
    template = (ROOT / "nzd/index.html").read_text(encoding="utf-8")
    data = template[:template.index("function tripleRegimeCard(")]
    for first, last in (
        ("const JW=", "function delta("),
        ("function shadowCard(", "// ── SVG sparkline"),
        ("// ── SVG sparkline", "// ── t550u:"),
        ("// ── metric card", None),
    ):
        start = data.index(first)
        stop = data.index(last, start) if last else len(data)
        data = data[:start] + data[stop:]
    replacements = (
        ("NZD COMMAND CENTER", "CHF COMMAND CENTER"),
        ('class="hdr-logo">NZD', 'class="hdr-logo">CHF'),
        ('href="../chf/">CHF', 'href="../chf/" class="cur">CHF'),
        ('href="../nzd/" class="cur">NZD', 'href="../nzd/">NZD'),
        ("RBNZ floor system (daily ESAS · weekly full-allotment OMO) · implied Crown cash flow / NZDM · price transmission · OCR corridor — MMT/Mosler desk", "SNB operations · Confederation auctions · bank transmission · SARON"),
        ("Loading data/nzd/", "Loading data/chf/"),
        ("const CCY='nzd'", "const CCY='chf'"),
        ("'NZ$'+", "'CHF '+"),
        ("(t557u)", "(t569u)"),
        ('title="Model confidence indicates each leg’s engine version (v0.3/v0.4) and basis (accounting data, proxy, or one-sided data), from data/mesa/jefe.json.completeness."', 'title="Eligible layers and publication cadence"'),
        ("lv.range_low!=null&&lv.range_high!=null", "Number.isFinite(lv.range_low)&&Number.isFinite(lv.range_high)"),
        ("const mid=Math.floor", """for(const marker of (ent.markers||[])){
    if(marker.date<dates[0]||marker.date>dates[n-1]) continue;
    const i=dates.findIndex(d=>d>=marker.date);
    if(i>=0) s+=`<line class="era-marker" data-date="${escapeHTML(marker.date)}" x1="${x(i)}" x2="${x(i)}" y1="${PT}" y2="${H-PB}" stroke="var(--gold)" stroke-dasharray="3 3"><title>${escapeHTML(marker.label_en)}</title></line>`;
  }
  const mid=Math.floor"""),
    )
    for original, replacement in replacements:
        data = data.replace(original, replacement)
    data = re.sub(r"font-size:(?:[5-9](?:\.\d+)?)px", "font-size:10px", data)
    lines = (ROOT / "tools/panel_src/chf_layers.js").read_text(encoding="utf-8")
    return data + lines + "\n</script>\n</body>\n</html>\n"


if __name__ == "__main__":
    (ROOT / "chf/index.html").write_text(build(), encoding="utf-8")
