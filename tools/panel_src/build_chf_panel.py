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
        # t578u: two-sided band_position draws the low side (floor leak) with the same band standard, derived cuts from the data
        ("const {bands,dir}=chBands(ent);", "const {bands,dir}=chBands(ent); const lowB=chLowBands(ent);"),
        ("const all=fin.concat(tr,bands.map(b=>b.v));", "const all=fin.concat(tr,bands.map(b=>b.v),lowB.map(b=>b.v));"),
        ("const lv=(ent.thresholds&&ent.thresholds.levels)||{}; if(Number.isFinite(lv.range_low)", """lowB.forEach((b,i)=>{ const nx=lowB[i+1]; const y1=y(b.v), y2=nx?y(nx.v):bot; const a=Math.min(y1,y2), z=Math.max(y1,y2); const ln=CH_FILL[b.tier].replace(/[.0-9]+\\)$/,'.8)');
    s+=`<rect class="band band-low" data-level="${b.k}" x="${PL}" y="${a}" width="${PW}" height="${Math.max(0,z-a)}" fill="${CH_FILL[b.tier]}"/><line x1="${PL}" y1="${y1}" x2="${PL+PW}" y2="${y1}" stroke="${ln}" stroke-dasharray="4 4" vector-effect="non-scaling-stroke"/>`;
    leg.push(`<span class="bandlabel hc-t" style="color:var(--text2)"><span style="display:inline-block;width:10px;height:8px;background:${ln};margin-right:3px"></span>${b.label} ${Number(b.v).toFixed(2).replace('-','−')}</span>`); });
  const lv=(ent.thresholds&&ent.thresholds.levels)||{}; if(Number.isFinite(lv.range_low)"""),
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
