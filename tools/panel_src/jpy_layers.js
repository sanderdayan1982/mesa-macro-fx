// JPY command center.
// t578u: low side of a two-sided band (floor leak): keys *_low with their levels_en label, ordered from the anchor downwards
function chLowBands(ent){ const th=ent.thresholds||{}, lv=th.levels||{}, le=th.levels_en||{}; if(!th.two_sided) return [];
  return Object.keys(lv).filter(k=>/_low$/.test(k)&&Number.isFinite(lv[k])).map(k=>({k,tier:/watch/i.test(k)?1:3,v:lv[k],label:le[k]||k})).sort((a,b)=>b.v-a.v); }
const layerNames={central_bank:'Central bank',fiscal:'Treasury',banking:'Price transmission',rates:'Rates and money market',portfolio_flows:'Portfolio flows'};
const B_STATE={'CONFIRMA':'CONFIRMS','SIN CONTRADICCIÓN':'NO CONTRADICTION','CONTRADICE':'CONTRADICTS','SIN DATO NUEVO':'NO NEW DATA'};
const DIR={INYECTA:'INJECTION',DRENA:'DRAIN',ESTABLE:'STABLE'};
const escapeHTML=value=>String(value??'').replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
const metricLevel=e=>e.level_en||({NORMAL:'NORMAL',FRICTION:'FRICTION','NO DATA':'',WATCH:'WATCH',STRESS:'STRESS',CRISIS:'CRISIS','FLOOR LEAK':'FLOOR LEAK','FLOOR LEAK WATCH':'FLOOR LEAK WATCH'}[e.level]||'');
const freshness=s=>s==='reference'?'REFERENCE':'FRESH';
// t587u/t588u: one rule for the bulletin and the panel. Below ¥1,000 bn → bn with 1 decimal; from ¥1,000 bn → tn with 2 decimals.
const fYen=(bn)=>{ if(bn==null||!Number.isFinite(Number(bn))) return ''; const v=Number(bn), tn=Math.abs(v)>=1000;
  return '¥'+(tn?v/1000:v).toLocaleString('en-US',{minimumFractionDigits:tn?2:1,maximumFractionDigits:tn?2:1})+(tn?' tn':' bn'); };
const format=(value,unit)=>unit==='%'?fR(value):unit==='bps'?fBps(value):String(unit).startsWith('JPY 100m')?(value==null?'':fYen(Number(value)/10)):unit==='JPY billion'?(value==null?'':fYen(value)):fN(value);
const cleanText=value=>escapeHTML(String(value??'').replace(/\b(SAFE|STALE|DEGRADED|PROXY)\b/gi,term=>term.toUpperCase()==='SAFE'?'NORMAL':''));
const fmtDateTime=v=>String(v||'').slice(0,16).replace('T',' ');
function textCard(title,html,span='g6'){
  return `<div class="card ${span}"><div class="card-hdr"><div class="card-title">${escapeHTML(title)}</div></div>${html}</div>`;
}
function table(headers,rows){
  if(!rows.length) return '<div class="note">None</div>';
  return `<div style="overflow:auto"><table><thead><tr>${headers.map(x=>`<th>${escapeHTML(x)}</th>`).join('')}</tr></thead><tbody>${rows.map(row=>`<tr>${row.map(x=>`<td>${escapeHTML(x)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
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
function schedules(e){
  if(e.observations?.length){
    const rows=e.observations.slice(-6).reverse().flatMap(r=>{
      const prefix=[r.date,r.ct?'Yes':'No',r.cp?'Yes':'No',r.repo_supply_en];
      return r.operations.length?r.operations.map(o=>[...prefix,o.side,o.term_days,o.rate_pct??'',o.spread_bps??'']):[[...prefix,'','','','']];
    });
    return table(['Date','CT','CP','Repo provision','Side','Days','Rate (%)','Spread (bp)'],rows);
  }
  if(e.auctions?.length){
    return table(['Auction','ISIN','Days','Settlement','Maturity','Yield (%)','Rate spread (bp)'],
      e.auctions.slice(-5).reverse().map(x=>[x.date,x.isin,x.term_days,x.settlement_date,x.maturity_date,x.yield_pct,x.spread_bps??'']));
  }
  if(e.scheduled?.length){
    return eventBars(e)+table(['Auction','ISIN','Settlement','Maturity'],e.scheduled.slice(0,10).map(x=>[x.date,x.isin,x.settlement_date,x.maturity_date]));
  }
  return eventBars(e);
}
function metricCard(block,key,e){
  if(!['fresh','reference'].includes(e.status)||held(block,key)||key==='b_confirmation'||key==='direction_a') return '';
  const label=escapeHTML(e.label_en||e.label);
  const level=metricLevel(e);
  const details=[e.date&&'Observed '+e.date,e.published&&'Published '+e.published,e.scheduled_publication&&'Release schedule '+e.scheduled_publication,e.settlement_date&&'Settlement '+e.settlement_date,
                 e.margin_pct_points!=null&&('Twelve-month spread '+e.margin_pct_points.toFixed(3)+' pp'),
                 e.b_confirmation_en].filter(Boolean);
  const levels=e.thresholds?.levels||{};
  const textThresholds=Object.entries(levels).filter(([,v])=>typeof v==='string')
    .map(([k,v])=>escapeHTML(k==='SAFE'?'NORMAL':k)+' '+escapeHTML(v)).join(' · ');
  const limits=e.markers?.map(m=>`<a href="${escapeHTML(m.url)}">${escapeHTML(m.date+' · '+m.label_en)}</a>`).join('<br>')||'';
  const review=e.review_due?`<div class="card-src">Era review at ${e.review_due.min_sessions} sessions · about ${escapeHTML(e.review_due.estimated)}</div>`:'';
  const chart=e.history&&!e.data_version?`<div class="chart" data-chart="history">${hchart(e,{zero:e.unit==='bps'})}</div>`:'';
  const weekly=e.reconciliation?table(['Settlement leg','JPY 100 million'],Object.entries(e.reconciliation)):'';
  const reconciled=e.reconciliation_rows?.length?table(['Period end','Opening balance','Net flow','Expected','Published','Residual','State'],
    e.reconciliation_rows.slice(-3).reverse().map(row=>[row.date,...['opening_balance','net_flow','expected_balance','published_balance','residual'].map(key=>format(row[key],e.unit)),B_STATE[row.state]])):'';
  const prices=e.price_inputs?table(['Price input','Observed','Condition'],Object.entries(e.price_inputs)
    .map(([key,row])=>[(D.rates?.derived?.[key]?.label_en||key),row.date,row.level])):'';
  const phases=e.transaction_phases?table(['Instrument','Observed','Flow','Median magnitude','State'],Object.entries(e.transaction_phases)
    .map(([key,x])=>[key.replaceAll('_',' '),x.date,format(x.value,'JPY 100m'),format(x.median_abs,'JPY 100m'),x.state])):'';
  const value=e.value==null?'':format(e.value,e.unit);
  return `<article class="card ${e.observations||e.auctions||e.scheduled?'g6':'g3'}" data-metric="${block}.${key}">
    <div class="card-hdr"><div class="card-title">${label}</div>
    <div>${badge(freshness(e.status))} ${level?lvlBadge(level,level):''}</div></div>
    ${value?`<div class="kpi sm">${escapeHTML(value)}</div>`:''}
    <div class="card-src">${escapeHTML(details.join(' · '))}</div>${chart}
    ${textThresholds?`<div class="note">${textThresholds}</div>`:''}${review}${limits?`<div class="card-src">${limits}</div>`:''}
    ${schedules(e)}${weekly}${reconciled}${prices}${phases}</article>`;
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
  $('modelPill').textContent=(r.blocks_used??0)+' OF 5 LAYERS';
  $('wat').textContent='TOKYO '+new Date().toLocaleTimeString('en-GB',{timeZone:'Asia/Tokyo',hour:'2-digit',minute:'2-digit'});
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
    const confirmation=signals.b_confirmation_en||'NO NEW DATA';
    return `<h2 class="layer-title">${title}</h2><div class="note">A · ${DIR[mix.a_direction]||'NO DATA'} · B · ${confirmation}${signals.flags?.some(f=>f.endsWith('_DIVERGENTE'))?' · DIVERGENT':''}</div>
      <div class="grid">${Object.entries(entries).map(([k,entry])=>metricCard(block,k,entry)).join('')}</div>`;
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
  const log=Object.entries(a.daily_log_en||{}).filter(([,line])=>line&&!/no (?:published )?data|not published by the source/i.test(line));
  $('agentGrid').innerHTML=textCard('Daily log',log.map(([,line])=>`<p class="note">${cleanText(line)}</p>`).join(''),'g12')
    +textCard('Liquidity bulletin',table(['Layer','Series','Observation','Value'],Object.entries(latest).map(([b,x])=>[layerNames[b],x.label_en,x.date,format(x.value,x.unit)])),'g12');
  const events=D.calendar?.upcoming||[];
  $('calGrid').innerHTML=textCard('Upcoming releases and operations',table(['Date','Time JST','Event','Settlement','Status','Source'],
    events.map(x=>[x.date,x.time_local,x.title_en||x.title,x.settlement_date,x.tentative?'Tentative':'Published',x.source_url])),'g12');
  $('histGrid').innerHTML=Object.entries(layerNames).map(([b,name])=>{
    const series={...(D[b]?.series||{}),...(D[b]?.derived||{})};
    const rows=Object.entries(series).filter(([,x])=>!x.data_version).flatMap(([,x])=>(x.history?.dates||[]).slice(-5).map((d,i,ds)=>[(x.label_en||x.label),d,format(x.history.values[x.history.values.length-ds.length+i],x.unit)]));
    return textCard(name,table(['Series','Observation','Value'],rows));
  }).join('');
  $('sysGrid').innerHTML=textCard('Withheld series',table(['Series','Layer','Latest observation','Expected publication','Excluded since','Reason'],
    (q.retenidas||[]).map(x=>[x.serie_en||x.clave,layerNames[x.bloque],x.ultimo_dato,x.debia_publicarse,x.fuera_del_voto_desde,x.causa_en])),'g12')
    +textCard('Quality checks',table(['Date','Finding'],(q.checks||[]).map(x=>[x.date,x.cause_en])),'g6')
    +textCard('Operations calendars',table(['Series','Finding'],Object.entries(q.event_calendars||{}).map(([key,x])=>[key,x.calendar_unknown_en])),'g6')
    ;
}
function exportJSON(){
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([JSON.stringify(D,null,2)],{type:'application/json'}));
  a.download='JPY_CC_audit_'+new Date().toISOString().slice(0,10)+'.json';
  a.click();
  URL.revokeObjectURL(a.href);
}
async function loadAll(force=false){
  const files=['central_bank','fiscal','banking','rates','portfolio_flows','regime','calendar','quality','alerts','agent'];
  const data=await Promise.all(files.map(file=>getJSON(file,force)));
  D=Object.fromEntries(files.map((file,i)=>[file,data[i]]));
  if(!D.regime){
    $('msg').textContent='JPY data could not be loaded.';
    $('regimePill').textContent='NO SIGNAL';
    return;
  }
  render();
}
loadAll();
setInterval(()=>{if(!document.hidden) loadAll();},15*60*1000);
