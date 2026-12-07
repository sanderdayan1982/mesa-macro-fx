  // ── EXECUTIVE HEADER (t557u · NZD: ESAS settlement cash daily · OMO book · implied fiscal flow · funding m5) ──
  const sc0=e('central_bank','settlement_cash_daily'), spr=e('rates','funding_stress_5d'), omo=e('central_bank','omo_outstanding'), ff=e('fiscal','govt_cash_influence_residual_4w')||e('fiscal','govt_cash_influence_residual');
  const eraThin=spr&&spr.era_thin?`<span class="badge eramark" data-mark="era_thin" title="Short era: ${spr.era_observations} of ${(spr.thresholds||{}).min_n||120} observations since ${(spr.thresholds||{}).era_start||''}. STRESS is blocked; FRICTION allowed">ERA_THIN · ${spr.era_observations}/${(spr.thresholds||{}).min_n||120}</span>`:'';
  $('execHeader').innerHTML=`
    <div class="card g3"><div class="card-title">ESAS settlement cash (daily)</div><div class="kpi sm">${fB(sc0&&sc0.value)}</div>${delta(sc0)}<div class="card-src">${sc0?sc0.date:''} · D12 · ${sc0?lvlBadge(sc0.level_en||sc0.level,sc0.level):''}</div></div>
    <div class="card g3"><div class="card-title">Funding: overnight − OCR (m5)</div><div class="kpi sm">${fBps(spr&&spr.value)}</div><div class="card-src">${spr?lvlBadge(spr.level_en||spr.level,spr.level):''} ${eraThin} ${spr?'daily '+fBps(spr.daily_bps)+' · '+(spr.date||''):''}</div></div>
    <div class="card g3"><div class="card-title">OMO reverse repo book</div><div class="kpi sm">${fB(omo&&omo.value)}</div>${delta(omo)}<div class="card-src">${omo?omo.date:''} · D3 · weekly full allotment since 2-Apr-2026</div></div>
    <div class="card g3"><div class="card-title">Implied fiscal flow (4 weeks)</div><div class="kpi sm">${fM(ff&&ff.value)}</div><div class="card-src">${ff?ff.date:''} · approximation · ${fi?badge(EN(fi.signals,'label')||'—',fi.signals&&fi.signals.traffic_light==='GREEN'?'SAFE':fi.signals&&fi.signals.traffic_light==='RED'?'STRESS':'WATCH'):''}</div></div>`;

  // generic card per published entry (only FRESH / REFERENCE reach the JSON: publish_clean)
  const UNITF=ent=>{const u=String((ent&&ent.unit)||'');if(/^NZD millions/.test(u)) return /change|flow|dod|wow|net|residual|issued|maturing|sales|contribution|influence|effect/i.test(ent._k||'')?fM:fB;if(u==='bps') return fBps;if(u==='%') return /pct|mom|yoy|growth/i.test(ent._k||'')?fP:fR;if(u==='ratio') return fX;if(u==='z') return fZ;return v=>typeof v==='boolean'?(v?'yes':'no'):fN(v);};
  const SKIP=new Set(['balance_sheet_phase','b_confirmation','volume_confirmation','transmission_signal','mmt_note','china_exports_3m_yoy']);
  const blockCards=(blk,keys)=>{const b=D[blk]; if(!b) return ''; const seen=new Set(keys||[]); let out='';
    for(const sec of ['series','derived','series_v04']) for(const [k,v] of Object.entries(b[sec]||{})){ if(!v||typeof v!=='object'||SKIP.has(k)||seen.has(k)||!('value' in v)) continue; seen.add(k); v._k=k;
      const aprox=v.aproximada||/approximation/.test(v.label_en||'');
      out+=card(blk,k,EN(v,'label')||k,UNITF(v),{zero:/NZD millions|bps/.test(v.unit||''),nothr:!v.thresholds,showlvl:!!v.thresholds,sub:aprox?'<span class="badge aprox" data-mark="approximation">APPROXIMATION</span> '+(EN(v,'formula')||''):''}); }
    return out;};
  const firstCards=(blk,list)=>list.map(([k,t,f,o])=>{const v=e(blk,k); if(!v) return ''; v._k=k; return card(blk,k,t,f||UNITF(v),Object.assign({span:'g4'},o||{}));}).join('');

  let L='';
  // 1 · CENTRAL BANK
  L+=layerHdr(1,'Central bank liquidity — Reserve Bank of New Zealand','D12 ESAS settlement cash DAILY (T+1) + D3 OMO by operation · floor system: ODR = OCR (floor), ORRF = OCR + 50 (ceiling) · weekly full-allotment OMO at OCR + 10 since 2-Apr-2026 · R1/R3/D10 monthly = B reference (weight 0.15)',cb&&cb.signals,canon('central_bank'));
  { const ph=e('central_bank','balance_sheet_phase')||{};
    L+=`<div class="grid">${textCard('Balance-sheet phase (asset driving growth)',`<div class="kpi sm" data-phase="${ph.phase||''}">${ph.phase_en||ph.phase||'—'}</div><div class="card-src">OMO book Δ 4 weeks ${fM(ph.omo_book_change_4w)} · LSAP sales to NZDM 4 weeks ${fB(ph.lsap_sales_nzdm_4w)} · ${ph.date||''}<br>${EN(ph,'origin')||''}<br>${EN(ph,'rule')||''}</div>`,'g6')}
    ${bConf('central_bank','RBNZ balance sheet and flows, R1/R3/D10')}
    ${firstCards('central_bank',[['settlement_cash_daily','ESAS settlement cash — daily (D12)',fB,{big:true,showlvl:true}],['omo_outstanding','OMO reverse repo book (D3)',fB],['monetary_base_approx','Daily monetary base (approximation)',fB,{sub:'<span class="badge aprox" data-mark="approximation">APPROXIMATION</span> D12 settlement cash + R3 currency'}]])}
    ${firstCards('central_bank',[['lsap_sales_nzdm','RBNZ LSAP sales to NZDM — QT to NZDM: does not drain ESAS reserves',fM],['lsap_sales_lgfa','RBNZ LGFA bond sales — drain ESAS (separate series)',fM]])}
    ${blockCards('central_bank',['settlement_cash_daily','omo_outstanding','monetary_base_approx','lsap_sales_nzdm','lsap_sales_lgfa'])}</div>`; }
  // 2 · FISCAL
  const fiscalWeek=e('fiscal','govt_cash_influence_residual');
  L+=layerHdr(2,'Treasury / fiscal — implied Crown cash flow (residual) · NZDM issuance','Weekly residual (Sat→Fri, by settlement): ΔESAS − ΔOMO − net NZDM issuance − RBNZ LGFA sales cash effect − RBNZ repurchases · approximation (the NZ Treasury publishes no daily/weekly account) · monthly references D10/R3/D30/Treasury = B (0.15)',fi&&fi.signals,canon('fiscal'));
  L+=`<div class="grid">${textCard('Seasonal warning',`<div class="note" data-mark="seasonal"><b>Seasonality:</b> the implied fiscal flow is not seasonally adjusted. Provisional and terminal tax dates (28 Aug, 15 Jan, 7 May, 7 Apr) and GST months produce large weekly drains that reverse; read the 4-week and 13-week sums, not a single week.</div>`,'g12')}
    ${bConf('fiscal','monthly fiscal references, D10/R3/D30/Treasury')}
    ${firstCards('fiscal',[['govt_cash_influence_residual','Implied fiscal flow — weekly (approximation)',fM,{big:true,zero:true,sub:fiscalWeek?.week_label_en||''}],['govt_cash_influence_residual_4w','Implied fiscal flow — 4-week sum (approximation)',fM,{zero:true}],['govt_cash_influence_residual_13w','Implied fiscal flow — 13-week sum (approximation)',fM,{zero:true}]])}
    ${blockCards('fiscal',['govt_cash_influence_residual','govt_cash_influence_residual_4w','govt_cash_influence_residual_13w'])}
    ${shadowCard('fiscal')}
    ${textCard('Layer 2 alerts',alertsTable(fi&&fi.signals.alerts),'g12')}</div>`;
  // 3 · BANKING
  L+=layerHdr(3,'Banking transmission — price (A) and monthly volume (B)','A = price: approximate daily 2-year special mortgage and BKBM 90d − OCR, 28-day change, majority of 2 · B = C5/C50/S40/L1 monthly credit, money and deposits (weight 0.15, confirm or contradict only)',bk&&bk.signals,canon('banking'));
  { const ts=e('banking','transmission_signal')||{}, vc=e('banking','volume_confirmation')||e('banking','b_confirmation')||{}, bs=(D.banking&&D.banking.signals)||{};
    L+=`<div class="grid">${textCard('A · Price transmission (included in the vote)',`<div class="kpi sm">${ts.signal_en||ts.signal||'—'}</div><div class="card-src">direction ${EN(ts,'price_direction')||'—'} · ${EN(ts,'detail')||''}</div>`,'g6')}
    ${textCard('B · Volume confirmation (monthly · reference)',`<div class="kpi sm">${EN(vc,'state')||'—'}</div><div class="card-src">${EN(vc,'text')||''}${EN(vc,'flag')?'<br><b>'+EN(vc,'flag').replace(/_/g,' ')+'</b> · confidence '+(EN(bs,'confidence')||'—'):''}<br>B weight ${vc.weight!=null?vc.weight:0}</div>`,'g6')}
    ${blockCards('banking',[])}
    ${textCard('Layer 3 alerts',alertsTable(bk&&bk.signals.alerts),'g12')}</div>`; }
  // 4 · RATES
  L+=layerHdr(4,'Rates & money market — OCR corridor, BKBM, NZGB curve','Daily B2 · corridor: ODR = OCR (floor) · ORRF = OCR + 50 (ceiling) · overnight interbank is sparse: m5 = last 5 observations within ≤ 10 business days, fewer than 3 = no datum (gap in the chart, no vote)',rt&&rt.signals,canon('rates'));
  { const th=(spr&&spr.thresholds)||{};
    L+=`<div class="grid">${card('rates','funding_stress_5d','Funding stress: overnight − OCR, m5 (bp)',fBps,{big:true,showlvl:true,zero:true,span:'g6',sub:(eraThin||'')+' '+(th.p80!=null?'p80 '+fN(th.p80)+' · p97 '+fN(th.p97)+' · n '+th.n:'')+'<br>'+(th.stress_gates_en||'')})}
    ${textCard('OCR coherence (target_coherence)',`<div class="note">${(()=>{const o=e('rates','ocr'),d=e('rates','odr'),r=e('rates','orrf_rate');if(!o||!d||!r)return 'no datum';const ok=Math.abs(d.value-o.value)<1e-6&&Math.abs(r.value-(o.value+0.5))<1e-6;return (ok?'<b>COHERENT</b>':'<b>INCOHERENT</b>')+` · OCR ${fR(o.value)} · ODR ${fR(d.value)} (= OCR) · ORRF ${fR(r.value)} (= OCR + 50 bp) · ${o.date||''}`;})()}</div>`,'g6')}
    ${blockCards('rates',['funding_stress_5d'])}
    ${textCard('Layer 4 alerts',alertsTable(rt&&rt.signals.alerts),'g12')}</div>`; }
  // EXTERNAL · context only (t561u: gap 2, China demand; monthly Stats NZ, no vote)
  L+=layerHdr('E','External layer — context (no vote)','Stats NZ «Overseas merchandise trade» (monthly, provisional, CC BY 4.0) · goods exports to China, 3-month sum vs the same 3 months a year earlier · seasonal series, so only year-on-year',null,null);
  { const cx=e('rates','china_exports_3m_yoy');
    L+=`<div class="grid">${cx?card('rates','china_exports_3m_yoy','Goods exports to China — 3-month sum, year on year',fP,{span:'g6',zero:true,nothr:true,sub:'<span class="badge ctx" data-mark="monthly-context">MONTHLY · CONTEXT</span> month '+(cx.month||'')+' · provisional (Stats NZ) · 3 months '+fN(cx.three_month_sum_m)+' vs '+fN(cx.three_month_sum_prev_year_m)+' NZ$ m · no vote'}):textCard('Goods exports to China (context)','<div class="note">No current monthly datum (withheld past its real calendar; see quality.json)</div>','g6')}
    ${textCard('Gap 2 · source note',`<div class="note">The weekly Stats NZ «Effects of COVID-19 on trade» release ceased on 22-Dec-2021, so China demand is read monthly. Dairy exports by country are not in the monthly release (dairy is published in total only), so only total goods exports to China are shown.${cx&&cx.next_publication?' Next release: '+cx.next_publication+(cx.next_publication_source==='release_calendar'?' (Stats NZ release calendar, “Next release” block of the publication)':' (rule estimate: no calendar date yet)')+'.':''}</div>`,'g6')}</div>`; }
  $('layers').innerHTML=L;
