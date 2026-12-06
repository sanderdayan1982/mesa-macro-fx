"""t557u · genera nzd/index.html (panel NZD en inglés, 7 pestañas, estándar de gráficas t550u) a partir del panel AUD:
mismo andamiaje y ayudantes; capas 1–4, histórico y metodología propios del NZD (tools/panel_src/nzd_layers.js).
Uso: python tools/panel_src/build_nzd_panel.py"""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
A = open(os.path.join(ROOT, 'aud/index.html'), encoding='utf-8').read().split('\n')
assert A[357].strip().startswith('// ── EXECUTIVE HEADER'), A[357]
assert A[421].strip() == "$('layers').innerHTML=L;", A[421]
assert A[468].lstrip().startswith("$('histGrid')"), A[468][:40]
assert A[475].strip().startswith('// ── SYSTEM'), A[475]
lay = open(os.path.join(ROOT, 'tools/panel_src/nzd_layers.js'), encoding='utf-8').read().rstrip('\n').split('\n')
hist = r"""  $('histGrid').innerHTML=textCard('Central bank — daily ESAS settlement cash and OMO (90 d)',histTable('central_bank',['settlement_cash_daily','settlement_cash_dod','omo_outstanding','omo_reliance_share','monetary_base_approx'],[fB,fM,fB,fX,fB],90),'g6')
    +textCard('Rates — daily (60 d; funding m5 gaps shown as —)',histTable('rates',['funding_stress_5d','overnight_interbank_minus_ocr_bps','bank_bill_90d_minus_ocr_bps','band_position','curve_10y_2y_bps'],[fBps,fBps,fBps,fX,fBps],60),'g6')
    +textCard('Fiscal — weekly implied flow (approximation, 52 w)',histTable('fiscal',['govt_cash_influence_residual','govt_cash_influence_residual_4w','govt_cash_influence_residual_13w','bonds_issued_weekly','tbills_issued_weekly'],[fM,fM,fM,fB,fB],52),'g6')
    +textCard('Banking — daily price transmission (90 d)',histTable('banking',['mortgage_2y_approx'],[fR],90),'g6')
    +textCard('Signal log (central bank)',`<div style="max-height:300px;overflow:auto">${((cb&&cb.history.signal_log)||[]).slice().reverse().map(s=>`<div class="ops"><span>${s.date}</span><span style="color:var(--white)">${EN(s,'label')}</span><span>${s.score}</span><span>${EN(s,'detail')||EN(s,'note')||''}</span></div>`).join('')}</div>`,'g12');"""
out = A[:357] + lay + A[422:468] + hist.split('\n') + A[474:]
s = '\n'.join(out)
rep = [('<title>AUD COMMAND CENTER — Liquidity</title>', '<title>NZD COMMAND CENTER — Liquidity</title>'),
       ('<div class="hdr-logo">AUD</div>', '<div class="hdr-logo">NZD</div>'), ('<span class="hdr-title">AUD COMMAND CENTER</span>', '<span class="hdr-title">NZD COMMAND CENTER</span>'),
       ('<a href="../aud/" class="cur">AUD</a><a href="../nzd/">NZD</a>', '<a href="../aud/">AUD</a><a href="../nzd/" class="cur">NZD</a>'),
       ('Loading data/aud/*.json…', 'Loading data/nzd/*.json…'), ("// AUD COMMAND CENTER — frontend engine", "// NZD COMMAND CENTER — frontend engine (t557u)"),
       ("const CCY='aud';", "const CCY='nzd';"), ("'A$'+", "'NZ$'+"),
       ("'above the RBA demand range':R.inputs&&R.inputs.reserves_in_range?'inside 70–105bn':'below 70bn'}) · AONIA − target (5-day average)", "'settlement cash level above its band':R.inputs&&R.inputs.reserves_in_range?'settlement cash inside its band':'settlement cash below its band'}) · bank bill 30d − OCR"),
       ("['rates.funding_stress_5d','central_bank.es_balances_daily','central_bank.es_balances_dod','central_bank.reserves_wow_pct','central_bank.omo_share_of_es','central_bank.sf_repos_margin','central_bank.net_liquidity_wow_pct','rates.bbsw_minus_target_bps','rates.band_position','rates.curve_10y_2y_bps','fiscal.fiscal_flow_zscore']",
        "['rates.funding_stress_5d','central_bank.settlement_cash_daily','central_bank.settlement_cash_dod','central_bank.omo_reliance_share','central_bank.omo_outstanding_level','rates.bank_bill_30d_minus_ocr_bps','rates.bank_bill_90d_minus_ocr_bps','rates.band_position','rates.curve_10y_2y_bps']"),
       ("timeZone:'Australia/Sydney'", "timeZone:'Pacific/Auckland'"),
       ("+' · SYD '+syd", "+' · AKL '+syd"), ("a.download='AUD_CC_audit_'", "a.download='NZD_CC_audit_'")]
for a, b in rep:
    assert a in s, a
    s = s.replace(a, b)
i = s.index('<span class="hdr-sub">'); j = s.index('</span>', i)
s = s[:i] + '<span class="hdr-sub">RBNZ floor system (daily ESAS · weekly full-allotment OMO) · implied Crown cash flow / NZDM · price transmission · OCR corridor — MMT/Mosler desk' + s[j:]
i = s.index("+textCard('Methodology',"); j = s.index("\n", i)
meth = r"""+textCard('Methodology',`<div class="note"><b>Order t557u (NZD proxies)</b> · each layer = 0.85 × A (daily/weekly, votes) + 0.15 × B (monthly reference, votes only when current: CONFIRMS / NO CONTRADICTION / CONTRADICTS / NO NEW DATA; a contradiction flags &lt;LAYER&gt;_DIVERGENT and lowers confidence one level). Only FRESH or REFERENCE series reach the panel; anything withheld is listed in quality.json.<br><b>Central bank</b> = D12 ESAS settlement cash (daily) and the D3 OMO book (by operation). Daily monetary base = settlement cash + the latest published R3 currency (approximation). LSAP sales to NZDM do not drain ESAS (QT to NZDM); RBNZ LGFA bond sales do drain ESAS (separate series). Phase by the growing asset: QE 23-Mar-2020..23-Jul-2021, QT from Jul-2022, REPLENISHMENT from 2-Apr-2026 (weekly full-allotment OMO).<br><b>Fiscal</b> = implied weekly flow (approximation): ΔESAS − ΔOMO − net NZDM issuance (market only, settlement dates; RBNZ LSAP holdings subtracted from maturities) − RBNZ LGFA sales. Not seasonally adjusted.<br><b>Banking</b> A = approximate daily 2-year special mortgage (2Y swap + 12-month B21 margin) and BKBM 90d − OCR; B = monthly credit, money and deposits.<br><b>Rates</b> funding m5 = mean of the last 5 overnight observations within ≤ 10 business days; fewer than 3 → no datum (gap). Era from 2-Apr-2026: while n &lt; 120 (era_thin) STRESS is blocked and FRICTION (&gt; p80 and &gt; 0) is allowed; STRESS needs &gt; p97 + persistence + m5 ≥ +10 bp + day &gt; p80. OCR coherence: ODR = OCR, ORRF = OCR + 50 bp.<br>Sources: RBNZ and NZDM statistics (free, official), The Treasury monthly Crown financial statements.</div>`,'g12');"""
s = s[:i] + meth + s[j:]
# t562u: la regla «un hueco en history corta la línea» ya es general (tools/panel_src/t562u_gap_rule.py la aplica a aud/cad; nzd la hereda de aud)
assert 'const brk=' in s and "drw(SG(0),'seg'" in s, 'aud/index.html sin la regla general de huecos (t562u): ejecuta tools/panel_src/t562u_gap_rule.py'
open(os.path.join(ROOT, 'nzd/index.html'), 'w', encoding='utf-8').write(s)
print("nzd/index.html", len(s))
