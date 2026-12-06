"""t562u (orden de Sander, 6-dic-2026) · regla GENERAL de las gráficas: un hueco en history CORTA la línea, nunca la une.
Dos tipos de hueco: (1) un valor sin dato (null) y (2) fechas que faltan (salto de fechas mayor que el paso normal de la serie:
diaria > 7 días, semanal > 11, mensual > 42, trimestral > 110, o > 1,6 × la mediana); t563u: solo las series de la lista EXPLÍCITA config charts.event_series (eventos, escalones: subastas, repos, bandas; la ingesta marca chart.event_series) se cortan únicamente con un null; el umbral automático de t562u se retira. Se aplica a hchart de cad/aud (y nzd, que se
genera desde aud con tools/panel_src/build_nzd_panel.py). Sin tocar ningún JSON de datos. Idempotente.
Uso: python tools/panel_src/t562u_gap_rule.py"""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

BRK = ("const brk=(()=>{const t=dates.map(d=>Date.parse(String(d).slice(0,10))),d=[],b=new Set();"
       "for(let i=1;i<t.length;i++) if(isFinite(t[i])&&isFinite(t[i-1])) d.push((t[i]-t[i-1])/864e5);"
       "if(d.length<2) return b; const s=d.slice().sort((a,c)=>a-c),m=s[Math.floor(s.length/2)],lim=m<=1.5?7:m<=8?11:m<=35?42:m<=100?110:m*1.6;"
       "for(let i=1;i<t.length;i++) if(isFinite(t[i])&&isFinite(t[i-1])&&(t[i]-t[i-1])/864e5>lim) b.add(i); return (ent.chart&&ent.chart.event_series)?new Set():b;})();")
SEG = ("const SG=k=>{const g=[[]]; for(let i=k;i<n;i++){ if(vals[i]==null){ if(g[g.length-1].length) g.push([]); continue; } "
       "if(i>k&&brk.has(i)&&g[g.length-1].length) g.push([]); g[g.length-1].push(x(i)+','+y(vals[i])); } return g.filter(a=>a.length); };"
       "const drw=(g,cls,w,c,o)=>g.map(a=>a.length>1?`<polyline class=\"${cls}\" points=\"${a.join(' ')}\" fill=\"none\" stroke=\"${c}\"${o} stroke-width=\"${w}\" stroke-linejoin=\"round\" vector-effect=\"non-scaling-stroke\"/>`"
       ":`<line class=\"${cls} one\" x1=\"${a[0].split(',')[0]}\" y1=\"${a[0].split(',')[1]}\" x2=\"${a[0].split(',')[0]}\" y2=\"${a[0].split(',')[1]}\" stroke=\"${c}\"${o} stroke-width=\"${w*2.4}\" stroke-linecap=\"round\" vector-effect=\"non-scaling-stroke\"/>`).join('');"
       "const ngap=vals.filter(v=>v==null).length+brk.size;")
P = [
 ("const h=ent.history||{}, dates=h.dates||[], vals=(h.values||[]).map(Number); const n=vals.length; if(n<1) return",
  "const h=ent.history||{}, dates=h.dates||[], vals=(h.values||[]).map(v=>v==null||v===''||!Number.isFinite(Number(v))?null:Number(v)); const n=vals.length; const fin=vals.filter(v=>v!=null); " + BRK + " if(n<1||!fin.length) return"),
 ("const all=vals.concat(tr,bands.map(b=>b.v));", "const all=fin.concat(tr,bands.map(b=>b.v));"),
 ("""const col=opts.color||'var(--blue)'; s+=`<polyline points="${vals.map((v,i)=>x(i)+','+y(v)).join(' ')}" fill="none" stroke="${col}" stroke-width="1.4" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>`;""",
  "const col=opts.color||'var(--blue)'; " + SEG + """ s+=drw(SG(0),'seg',1.4,col,''); if(ngap) s+=`<desc data-gaps="${ngap}">gaps</desc>`;"""),
 ("""s+=`<polyline class="last5" points="${vals.slice(k0).map((v,i)=>x(k0+i)+','+y(v)).join(' ')}" fill="none" stroke="#fff" stroke-opacity=".9" stroke-width="2.4" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>`;""",
  """s+=drw(SG(k0),'last5',2.4,'#fff',' stroke-opacity=".9"');"""),
 ("[vals[n-1]].concat(tr).map((v,i)=>x(n-1+i)+','+y(v))", "[fin[fin.length-1]].concat(tr).map((v,i)=>x(n-1+i)+','+y(v))"),
 ("""for(let i=k0;i<n;i++) s+=`<line class="last5pt\"""", """for(let i=k0;i<n;i++) if(vals[i]!=null) s+=`<line class="last5pt\""""),
 ("""● ${fN(vals[n-1])} · ${dates[n-1]||''}</span>`;""", """● ${fN(fin[fin.length-1])} · ${dates[n-1]||''}${ngap?' · gaps = no datum':''}</span>`;"""),
]


def patch(s: str) -> str:
    if "const brk=" in s:
        return s
    for a, b in P:
        assert s.count(a) == 1, a[:90]
        s = s.replace(a, b)
    return s


if __name__ == "__main__":
    for c in ("aud", "cad"):
        p = os.path.join(ROOT, c, "index.html")
        t = open(p, encoding="utf-8").read()
        u = patch(t)
        if u != t:
            open(p, "w", encoding="utf-8").write(u)
        print(c, "patched" if u != t else "unchanged", t.count("\n") == u.count("\n"))
