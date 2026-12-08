// GBP command center.
// t578u: low side of a two-sided band (floor leak): keys *_low with their levels_en label, ordered from the anchor downwards
function chLowBands(ent){ const th=ent.thresholds||{}, lv=th.levels||{}, le=th.levels_en||{}; if(!th.two_sided) return [];
  return Object.keys(lv).filter(k=>/_low$/.test(k)&&Number.isFinite(lv[k])).map(k=>({k,tier:/watch/i.test(k)?1:3,v:lv[k],label:le[k]||k})).sort((a,b)=>b.v-a.v); }
const layerNames={central_bank:'Central bank',fiscal:'Treasury',banking:'Price transmission',rates:'Rates and money market'};
const B_STATE={'CONFIRMA':'CONFIRMS','SIN CONTRADICCIÓN':'NO CONTRADICTION','CONTRADICE':'CONTRADICTS','SIN DATO NUEVO':'NO NEW DATA'};
const DIR={INYECTA:'INJECTION',DRENA:'DRAIN',ESTABLE:'STABLE'};
const escapeHTML=value=>String(value??'').replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
const metricLevel=e=>e.level_en||({NORMAL:'NORMAL',FRICTION:'FRICTION','NO DATA':'',WATCH:'WATCH',STRESS:'STRESS',CRISIS:'CRISIS','FLOOR LEAK':'FLOOR LEAK','FLOOR LEAK WATCH':'FLOOR LEAK WATCH'}[e.level]||'');
const freshness=s=>s==='reference'?'REFERENCE':s==='held_source_regression'?'HELD · SOURCE REGRESSED':'FRESH';  // t611u §1.1: never «fresh»
function sterling(bn){
  const tn=Math.abs(bn)>=1000, digits=tn?2:1;
  return '£'+(tn?bn/1000:bn).toLocaleString('en-GB',{minimumFractionDigits:digits,maximumFractionDigits:digits})+(tn?' tn':' bn');
}
function format(value,unit){
  if(value==null||!Number.isFinite(value)) return '';
  if(unit==='GBP millions') return sterling(value/1000);
  if(unit==='GBP billions') return sterling(value);
  if(unit==='%') return fR(value);
  return unit==='bps'?fBps(value):fN(value);
}
const cleanText=value=>escapeHTML(String(value??'').replace(/\b(SAFE|STALE|DEGRADED|PROXY)\b/gi,term=>term.toUpperCase()==='SAFE'?'NORMAL':''));
const fmtDateTime=v=>String(v||'').slice(0,16).replace('T',' ');
function textCard(title,html,span='g6'){
  return `<div class="card ${span}"><div class="card-hdr"><div class="card-title">${escapeHTML(title)}</div></div>${html}</div>`;
}
function table(headers,rows){
  if(!rows.length) return '<div class="note">None</div>';
  return `<div style="overflow:auto"><table><thead><tr>${headers.map(x=>`<th>${escapeHTML(x)}</th>`).join('')}</tr></thead><tbody>${rows.map(row=>`<tr>${row.map(x=>`<td>${escapeHTML(x)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
}
function financingOperations(operations){
  if(!operations?.length) return '';
  const amount=(value,options={})=>value==null?'—':value.toLocaleString('en-GB',options);
  const rows=operations.map(row=>[
    row.settlement_date,row.isin,row.kind,
    amount(row.own_clean_m,{maximumFractionDigits:6}),
    amount(row.dmo_control_m),
    amount(row.difference_m,{signDisplay:'exceptZero',maximumSignificantDigits:15}),
    amount(row.own_accrued_m,{maximumFractionDigits:6}),
    amount(row.own_settlement_m,{maximumFractionDigits:6}),
  ]);
  const comparison=table(['Settlement','ISIN','Operation','Own clean cash',financingText.control_en,
    'Difference (own clean cash minus DMO)','Own accrued interest','Own settlement cash'],rows);
  const note=operations.some(row=>row.kind==='syndication'&&row.dmo_control_m!=null)
    ?`<p class="note">${escapeHTML(financingText.syndication_note_en)}</p>`:'';
  return textCard('Gilt settlement cash (£ million)',`
    <div class="card-src"><a href="#gbp-financing-glossary">${escapeHTML(financingText.method_en)}</a></div>
    ${comparison}${note}
    <p class="note" id="gbp-financing-glossary"><strong>Glossary</strong> ·
      <a href="${escapeHTML(financingText.formula_url)}">GBP_21 · DMO settlement formula</a>.
      Clean cash is the clean price times nominal divided by 100, with the settlement index ratio for index-linked gilts.
      Settlement cash includes accrued interest.</p>`,'g12');
}
function weeklyControl(web,series){
  if(!web?.rows?.length) return '';
  const names=Object.fromEntries(Object.values(series||{}).map(x=>[x.source_id,x.label_en||x.label]));
  const amount=value=>value==null?'pending':value.toLocaleString('en-GB',{maximumFractionDigits:3});
  const rows=web.rows.map(row=>[row.date,names[row.code]||row.code,amount(row.web_m),amount(row.iadb_control_m),
    row.difference_m==null?'pending':row.difference_m.toLocaleString('en-GB',{signDisplay:'exceptZero',maximumFractionDigits:3})]);
  return textCard('Weekly Report (£ million)',`<div class="card-src">${escapeHTML(web.label_en)}</div>`
    +table(['Reference date','Series','Weekly Report (web)',web.control_label_en,'Difference (IADB minus web)'],rows),'g12');
}
function voteBreakdown(item){
  if(!item?.text_en) return '';
  const amount=value=>value==null?'no observation':value.toLocaleString('en-GB',{signDisplay:'exceptZero',maximumFractionDigits:3});
  const rows=(item.weeks||[]).map(row=>[row.date,amount(row.residual),amount(row.net_financing),amount(row.fiscal_flow_ex_financing),amount(row.apf_sales)]);
  return textCard(item.label_en,`<p class="note">${escapeHTML(item.text_en)}</p><p class="note">${escapeHTML(item.piece3_en)}</p>`
    +table(['Week to','Exchequer residual (vote)','Net Treasury financing (piece 2)','Fiscal flow ex financing (piece 1)','APF sales (piece 3, outside the vote)'],rows),'g12');
}
const gbpDay=iso=>{const [y,m,d]=iso.split('-').map(Number);return d+' '+['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][m-1];};
function provisionalEstimate(estimate,error){
  if(!estimate?.line_en&&!error?.weeks_measured) return '';
  const spec=typeof provisionalText==='undefined'?{}:provisionalText;
  const col=key=>spec.columns?.[key+'_en']||key;
  const amount=(value,signed=false)=>value==null?'—':value.toLocaleString('en-GB',{signDisplay:signed?'exceptZero':'auto',maximumFractionDigits:0});
  const percent=value=>value==null?'—':value.toLocaleString('en-GB',{maximumFractionDigits:1})+'%';
  const line=estimate?.line_en?`<div class="card-src">${escapeHTML(estimate.line_en)}</div>`:'';
  const summary=error?.weeks_measured?table([col('weeks_measured'),col('mean_abs_error'),col('mean_error_share'),col('max_abs_error'),col('sign_hit_pct')].flat(),
    [[error.weeks_measured,amount(error.mean_abs_error_m),percent(error.mean_abs_error_pct_of_official),
      amount(error.max_abs_error_m)+(error.max_abs_error_week?' ('+gbpDay(error.max_abs_error_week)+')':''),percent(error.sign_hit_pct)]]):'';
  const weekly=(error?.rows||[]).map(row=>[row.week,row.estimate_m==null?'—':amount(row.estimate_m,true),amount(row.official_m,true),
    row.error_m==null?'—':amount(row.error_m,true),row.sign_hit==null?'—':row.sign_hit?'✓':'✗',
    [spec.status_en?.[row.status]||row.status,row.reason_en].filter(Boolean).join(' · ')]);
  return textCard('Provisional estimate',line+(summary?`<div class="card-src">${escapeHTML(error.label_en)}</div>`+summary:'')
    +(weekly.length?table([col('week'),col('estimate'),col('official'),col('error'),col('sign'),col('status')],weekly):''),'g12');
}
function refreshBusinessDays(generated, calendar, now=new Date()){
  if(!generated||!calendar?.daily_utc) return null;
  const first=new Date(generated), day=new Date(first);
  if(!Number.isFinite(+day)) return null;
  const [h,m]=calendar.daily_utc.split(':').map(Number);
  day.setUTCHours(h,m,0,0);
  day.setUTCDate(day.getUTCDate()+1);
  const closed=new Set(calendar.holidays||[]);
  let count=0;
  while(day<=now){
    if(day.getUTCDay()%6!==0&&!closed.has(day.toISOString().slice(0,10))) count++;
    day.setUTCDate(day.getUTCDate()+1);
  }
  return count;
}
function eventBars(e){
  const grouped=new Map();
  const calendar=e.calendar;
  if(Array.isArray(calendar)&&calendar.length) return barsChart(calendar,{fmt:fN});
  for(const row of e.scheduled||[]){
    const d=row.maturity_date||row.settlement_date||row.date;
    if(d) grouped.set(d,(grouped.get(d)||0)+1);
  }
  return grouped.size?barsChart([...grouped].sort().slice(0,12),{fmt:fN}):'';
}
function metricCard(block,key,e){
  if(!['fresh','reference','held_source_regression'].includes(e.status)||held(block,key)||key==='b_confirmation'||key==='direction_a') return '';
  const label=escapeHTML(e.label_en||e.label);
  const level=metricLevel(e);
  const details=[e.date&&'Reference date '+e.date,e.published&&'Publication '+e.published,e.scheduled_publication&&'Release schedule '+e.scheduled_publication,e.settlement_date&&'Settlement '+e.settlement_date,
                 e.iadb_publication_due_at&&'IADB deadline '+fmtDateTime(e.iadb_publication_due_at)+' London',
                 e.b_confirmation_en,e.method_en,e.context_en,e.next_event_en].filter(Boolean);  // t611u: context and next official event
  const levels=e.thresholds?.levels||{};
  const textThresholds=Object.entries(levels).filter(([,v])=>typeof v==='string')
    .map(([k,v])=>escapeHTML(k==='SAFE'?'NORMAL':k)+' '+escapeHTML(v)).join(' · ');
  const limits=e.markers?.map(m=>`<a href="${escapeHTML(m.url)}">${escapeHTML(m.date+' · '+m.label_en)}</a>`).join('<br>')||'';
  const review=e.review_due?`<div class="card-src">Era review at ${e.review_due.min_sessions} sessions · about ${escapeHTML(e.review_due.estimated)}</div>`:'';
  const chart=e.history&&!e.data_version?`<div class="chart" data-chart="history">${hchart(e,{zero:e.unit==='bps'||key==='band_position'})}</div>`:'';
  const prices=e.price_inputs?table(['Price input','Reference date','Value'],Object.entries(e.price_inputs)
    .map(([key,row])=>[D.banking?.derived?.[key]?.label_en||key,row.date,format(row.value,D.banking?.derived?.[key]?.unit)])):'';
  const buckets=e.bucket_sales?table(['Settlement','Sector','Cash'],e.bucket_sales
    .map(row=>[row.settlement_date,row.bucket,sterling(row.cash_m/1000)])):'';
  const weekly=e.coverage?table(['Observed sessions','Expected sessions','Week complete'],
    [[e.coverage.sessions,e.coverage.expected_sessions,e.coverage.partial_week?'No':'Yes']]):'';
  const value=e.value==null?'':format(e.value,e.unit);
  return `<article class="card ${e.observations||e.auctions||e.scheduled?'g6':'g3'}" data-metric="${block}.${key}">
    <div class="card-hdr"><div class="card-title">${label}</div>
    <div>${badge(freshness(e.status))} ${level?lvlBadge(level,level):''}</div></div>
    ${value?`<div class="kpi sm">${escapeHTML(value)}</div>`:''}
    ${e.status==='held_source_regression'&&e.note_en?`<div class="note" data-held="source_regression">${escapeHTML(e.note_en)}</div>`:''}
    <div class="card-src">${escapeHTML(details.join(' · '))}</div>${chart}
    ${textThresholds?`<div class="note">${textThresholds}</div>`:''}${review}${limits?`<div class="card-src">${limits}</div>`:''}
    ${chart?'':eventBars(e)}${weekly}${prices}${buckets}</article>`;
}
function render(){
  const r=D.regime||{}, q=D.quality||{}, a=D.agent||{}, g=r.regimes||{};
  const label=g.general?.confirmed_en||r.regime_en||(g.general?.confirmed||r.regime||'NO SIGNAL').replaceAll('_',' ');
  const asOf=r.as_of||'';
  const days=refreshBusinessDays(r.generated_at,q.refresh_calendar);
  $('regimePill').textContent=label;
  $('regimePill').className='regime '+(r.traffic_light||'NONE');
  $('asOf').textContent=asOf?'As of '+asOf:'';
  $('genAt').textContent=r.generated_at?'Updated '+fmtDateTime(r.generated_at)+' UTC':'';
  $('confPill').textContent='DATA QUALITY '+(q.system?.average??'—');
  $('modelPill').textContent=(r.blocks_used??0)+' OF 4 LAYERS';
  $('wat').textContent='LONDON '+new Date().toLocaleTimeString('en-GB',{timeZone:'Europe/London',hour:'2-digit',minute:'2-digit'});
  $('msg').className=days>1?'msg alert':'msg info';
  $('msg').textContent=days>1?`Data generated ${days} business refresh days ago`:'';
  const latest=a.liquidity_bulletin_en?.latest||{};
  $('execHeader').innerHTML=Object.entries(latest).map(([block,row])=>{
    const deltaText=[5,20].flatMap(n=>row[`change_${n}_sessions`]==null?[]:[n+' sessions '+format(row[`change_${n}_sessions`],row.unit)]).join(' · ');
    return textCard(layerNames[block],`<div class="card-sub">${escapeHTML(row.label_en)} · ${escapeHTML(row.date)}</div>
      <div class="kpi sm">${escapeHTML(format(row.value,row.unit))}</div><div class="card-src">${escapeHTML(deltaText)}</div>`,'g3');
  }).join('');
  $('layers').innerHTML=Object.entries(layerNames).map(([block,title])=>{
    const b=D[block]||{}, signals=b.signals||{}, mix=signals.mix||{};
    const entries={...(b.series||{}),...(b.derived||{})};
    const operations=block==='fiscal'?voteBreakdown(b.vote_breakdown)+provisionalEstimate(b.derived?.exchequer_residual_provisional,b.provisional_error)+financingOperations(b.financing_operations):block==='central_bank'?weeklyControl(b.weekly_report_web,b.series):'';
    const confirmation=signals.b_confirmation_en||'NO NEW DATA';
    return `<h2 class="layer-title">${title}</h2><div class="note">A · ${DIR[mix.a_direction]||'NO DATA'} · B · ${confirmation}${signals.flags?.some(f=>f.endsWith('_DIVERGENTE'))?' · DIVERGENT':''}</div>
      <div class="grid">${Object.entries(entries).map(([k,entry])=>metricCard(block,k,entry)).join('')}${operations}</div>`;
  }).join('');
  const layers=Object.entries(layerNames).map(([b,name])=>{
    const s=D[b]?.signals||{}, mix=s.mix||{};
    return [name,g[b]?.confirmed||DIR[mix.a_direction],D[b]?.as_of,s.score,B_STATE[s.b_confirmation],({alta:'High',media:'Medium',baja:'Low'})[s.confidence]];
  });
  $('regimeGrid').innerHTML=textCard('Confirmed regime',`<div class="kpi sm">${escapeHTML(label)}</div>`+
    table(['Layer','Direction','Observation','Score','Reference','Confidence'],layers),'g12')
    +textCard('Scenarios',table(['Scenario','Matched','Conditions'],(r.scenarios||[]).map(x=>[x.name,x.active?'Yes':'No',x.met??''])),'g12');
  const alerts=D.alerts?.alerts||[];
  $('alertsGrid').innerHTML=textCard('Alerts',table(['Date','Layer','Metric','Severity','State'],alerts.map(x=>{
    const [b,k]=(x.metric||'').split('.');
    return [fmtDateTime(x.timestamp),layerNames[b],e(b,k)?.label_en||k,x.severity,x.status];
  })),'g12');
  const log=Object.entries(a.daily_log_en||{});
  $('agentGrid').innerHTML=textCard('Daily log',log.map(([,line])=>`<p class="note">${cleanText(line)}</p>`).join(''),'g12')
    +textCard('Liquidity bulletin',`<p class="note">${cleanText(a.liquidity_bulletin_en?.cb_message)}</p><p class="note">${cleanText(a.liquidity_bulletin_en?.treasury_message)}</p>`+table(['Layer','Series','Observation','Value'],Object.entries(latest).map(([b,x])=>[layerNames[b],x.label_en,x.date,format(x.value,x.unit)])),'g12');
  const events=D.calendar?.upcoming||[];
  $('calGrid').innerHTML=textCard('Upcoming releases and operations',table(['Date','London','WAT','Event','Settlement','Status','Source'],
    events.map(x=>[x.date,x.time_local,x.time_wat,x.title_en||x.title,x.settlement_date,x.tentative?'Tentative':'Confirmed',x.source_url]))
    +Object.values(D.calendar?.schedule_notes||{}).map(x=>`<p class="note"><a href="${escapeHTML(x.source_url)}">${escapeHTML(x.label_en)}</a></p>`).join(''),'g12');
  $('histGrid').innerHTML=Object.entries(layerNames).map(([b,name])=>{
    const series={...(D[b]?.series||{}),...(D[b]?.derived||{})};
    const rows=Object.values(series).filter(x=>!x.data_version).flatMap(x=>(x.history?.dates||[]).slice(-5)
      .map((d,i,ds)=>[[x.label_en||x.label,x.method_en].filter(Boolean).join(' · '),d,format(x.history.values[x.history.values.length-ds.length+i],x.unit)]));
    return textCard(name,table(['Series','Observation','Value'],rows));
  }).join('');
  $('sysGrid').innerHTML=textCard('Withheld series',table(['Series','Layer','Latest observation','Expected publication','Excluded since','Reason'],
    (q.retenidas||[]).map(x=>[x.serie_en||x.clave,layerNames[x.bloque],x.ultimo_dato,x.debia_publicarse,x.fuera_del_voto_desde,x.causa_en])),'g12')
    +textCard('Quality checks',table(['Date','Code','Finding'],(q.checks||[]).map(x=>[x.date,x.code,x.cause_en])),'g6')
    +textCard('Framework',`<p class="note">${cleanText(D.central_bank?.signals?.repo_led)}</p><p class="note">Discount Window Facility has no daily or weekly observation.</p><p class="note">Ways and Means is a fixed facility balance. The Weekly Report does not publish an Exchequer cash account.</p>`,'g6')
    +textCard('Operations calendars',table(['Series','Finding'],Object.entries(q.event_calendars||{}).map(([key,x])=>[key,x.calendar_unknown_en])),'g6')
    ;
}
function exportJSON(){
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([JSON.stringify(D,null,2)],{type:'application/json'}));
  a.download='GBP_CC_audit_'+new Date().toISOString().slice(0,10)+'.json';
  a.click();
  URL.revokeObjectURL(a.href);
}
async function loadAll(force=false){
  const files=['central_bank','fiscal','banking','rates','regime','calendar','quality','alerts','agent'];
  const data=await Promise.all(files.map(file=>getJSON(file,force)));
  D=Object.fromEntries(files.map((file,i)=>[file,data[i]]));
  if(!D.regime){
    $('msg').textContent='GBP data could not be loaded.';
    $('regimePill').textContent='NO SIGNAL';
    return;
  }
  render();
}
loadAll();
setInterval(()=>{if(!document.hidden) loadAll();},15*60*1000);
