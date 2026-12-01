"""Write the analysis as one self-contained, offline HTML file."""
from __future__ import annotations

import html
import json

TEMPLATE = r"""<!DOCTYPE html>
<html lang="__LANG__">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:">
<meta name="referrer" content="no-referrer">
<title>__TITLE__</title>
<style>
.viz-root{color-scheme:light;--surface-0:#f6f6f4;--surface-1:#ffffff;--border:#e3e3e0;--grid:#ececea;
--text-primary:#191919;--text-secondary:#666666;--series-1:#257de0;--series-2:#f47230;--accent:#257de0;
--good:#0a7d1c;--warning:#9a6700;--critical:#c62f30;--chip:#f0f0ee}
@media (prefers-color-scheme:dark){.viz-root{color-scheme:dark;--surface-0:#111111;--surface-1:#191919;--border:#2e2e2e;
--grid:#262626;--text-primary:#efefef;--text-secondary:#9c9c9c;--series-1:#338ced;--series-2:#e76624;--accent:#6aabf1;
--good:#3ccf52;--warning:#fbb315;--critical:#eb6263;--chip:#242424}}
*{box-sizing:border-box}
body{margin:0;font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.viz-root{background:var(--surface-0);color:var(--text-primary);min-height:100vh}
.wrap{max-width:1120px;margin:0 auto;padding:28px 20px 60px}
header h1{font-size:26px;margin:0 0 4px;letter-spacing:-.01em}
header p{margin:0;color:var(--text-secondary)}
nav{position:sticky;top:0;z-index:5;background:var(--surface-0);border-bottom:1px solid var(--border);margin:18px -20px 0;padding:8px 20px;display:flex;gap:6px;flex-wrap:wrap}
nav a{color:var(--text-secondary);text-decoration:none;padding:4px 10px;border-radius:999px;font-size:14px}
nav a:hover,nav a:focus{background:var(--chip);color:var(--text-primary)}
section{margin-top:28px}
h2{font-size:19px;margin:0 0 12px}
.card{background:var(--surface-1);border:1px solid var(--border);border-radius:12px;padding:18px;overflow-x:auto;min-width:0}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin-top:20px}
.tile .label{color:var(--text-secondary);font-size:13px}
.tile .value{font-size:26px;font-weight:650;font-variant-numeric:tabular-nums;margin-top:2px}
.tile .sub{color:var(--text-secondary);font-size:12px}
.muted{color:var(--text-secondary)}
.small{font-size:13px}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
th,td{text-align:left;padding:7px 8px;border-bottom:1px solid var(--grid);vertical-align:top}
th{font-size:12px;color:var(--text-secondary);font-weight:600;text-transform:uppercase;letter-spacing:.03em}
td.num,th.num{text-align:right;white-space:nowrap}
.neg{color:var(--text-primary)}.pos{color:var(--good)}
.badge{display:inline-block;font-size:11px;padding:1px 7px;border-radius:999px;background:var(--chip);color:var(--text-secondary);margin:1px 4px 1px 0;white-space:nowrap}
.badge.warn{color:var(--warning)}.badge.crit{color:var(--critical)}.badge.ok{color:var(--good)}
.bars .row{display:grid;grid-template-columns:minmax(120px,220px) 1fr 110px;gap:10px;align-items:center;padding:5px 4px;border-radius:8px;cursor:pointer}
.bars .row:hover,.bars .row:focus{background:var(--chip);outline:none}
.bars .track{height:10px;border-radius:0 4px 4px 0;background:transparent;position:relative}
.bars .fill{height:10px;border-radius:0 4px 4px 0;background:var(--series-1);min-width:2px}
.bars .amt{text-align:right;font-variant-numeric:tabular-nums}
.chart{position:relative}
.chart svg{width:100%;height:auto;display:block}
.legend{display:flex;gap:16px;font-size:13px;color:var(--text-secondary);margin-bottom:6px}
.legend i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px;vertical-align:-1px}
.tooltip{position:absolute;pointer-events:none;background:var(--surface-1);border:1px solid var(--border);border-radius:8px;padding:6px 9px;font-size:13px;box-shadow:0 4px 14px rgba(0,0,0,.12);display:none;white-space:nowrap}
.filters{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px}
input,select,button{font:inherit;color:var(--text-primary);background:var(--surface-1);border:1px solid var(--border);border-radius:8px;padding:6px 10px}
button{cursor:pointer}
details{border-top:1px solid var(--grid);padding:8px 0}
summary{cursor:pointer}
.note{font-size:13px;color:var(--text-secondary);margin-top:10px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px}
@media (max-width:760px){.grid2{grid-template-columns:1fr}.tiles{grid-template-columns:1fr 1fr}.tile .value{font-size:21px}.card{padding:14px}.bars .row{grid-template-columns:110px 1fr 90px}}
.empty{color:var(--text-secondary);font-style:italic}
footer{margin-top:40px;font-size:12px;color:var(--text-secondary)}
</style>
</head>
<body>
<div class="viz-root"><div class="wrap" id="app"></div></div>
<script id="data" type="application/json">__DATA__</script>
<script>
(function(){
"use strict";
const D = JSON.parse(document.getElementById("data").textContent);
const L = D.language === "it" ? "it" : "en";
const T = {
 it:{title:"Dove vanno i tuoi soldi",period:"Periodo",from:"dal",to:"al",spent:"Spese",income:"Entrate",net:"Saldo",perMonth:"Spesa media al mese",
  bank:"Costi bancari",subs:"Ricorrenti",perYear:"all'anno",overview:"Panoramica",months:"Mese per mese",cats:"Per categoria",
  recurring:"Pagamenti ricorrenti",costs:"Quanto ti costa la banca",anomalies:"Da controllare",ded:"Possibili detrazioni 730",tx:"Movimenti",
  expenses:"Spese",showTable:"Mostra come tabella",hideTable:"Nascondi tabella",merchant:"Esercente",period2:"Frequenza",last:"Ultimo importo",
  yearly:"Costo annuo",next:"Prossimo",count:"Addebiti",date:"Data",amount:"Importo",category:"Categoria",description:"Descrizione",
  search:"Cerca…",allCats:"Tutte le categorie",allMonths:"Tutti i mesi",more:"Mostra altri",none:"Niente da segnalare.",
  priceUp:"aumento",trial:"prova diventata a pagamento",stopped:"forse disdetto",possible:"possibile abbonamento",
  internal:"giroconto",total:"Totale",files:"File analizzati",verified:"profilo verificato",generic:"riconoscimento automatico",
  balanceOk:"saldo progressivo coerente",balanceKo:"saldo progressivo non coerente: controlla il file",
  dedNote:"Sono candidati da verificare, non detrazioni certe: servono scontrini o fatture intestate, e valgono limiti e franchigie. Molte spese sanitarie sono già nel 730 precompilato.",
  privacy:"Report generato sul tuo computer da spending-lens. Funziona offline e non contatta nessun server: i dati restano in questo file.",
  types:{duplicate:"possibile doppio addebito",unusual:"importo insolito",large_new:"spesa grande nuova",foreign:"valuta estera"},
  yearEst:"stima annua",categorised:"movimenti classificati",items:"voci",clear:"Mostra tutto",sources:"Fonti"},
 en:{title:"Where your money goes",period:"Period",from:"from",to:"to",spent:"Spent",income:"Income",net:"Net",perMonth:"Average monthly spending",
  bank:"Bank costs",subs:"Recurring",perYear:"per year",overview:"Overview",months:"Month by month",cats:"By category",
  recurring:"Recurring payments",costs:"What your bank costs you",anomalies:"Worth a look",ded:"Possible 730 deductions (Italy)",tx:"Transactions",
  expenses:"Spending",showTable:"Show as table",hideTable:"Hide table",merchant:"Merchant",period2:"Frequency",last:"Last amount",
  yearly:"Yearly cost",next:"Next",count:"Charges",date:"Date",amount:"Amount",category:"Category",description:"Description",
  search:"Search…",allCats:"All categories",allMonths:"All months",more:"Show more",none:"Nothing to report.",
  priceUp:"price up",trial:"trial turned paid",stopped:"maybe cancelled",possible:"possible subscription",
  internal:"transfer",total:"Total",files:"Files analysed",verified:"verified profile",generic:"auto-detected",
  balanceOk:"running balance adds up",balanceKo:"running balance does not add up: check the file",
  dedNote:"Candidates to check, not certain deductions: you need receipts or invoices in your name, and limits and thresholds apply.",
  privacy:"Report generated on your computer by spending-lens. It works offline and contacts no server: your data stays in this file.",
  types:{duplicate:"possible double charge",unusual:"unusual amount",large_new:"large new payment",foreign:"foreign currency"},
  yearEst:"yearly estimate",categorised:"transactions categorised",items:"items",clear:"Show all",sources:"Sources"}
}[L];
const fmt = new Intl.NumberFormat(L==="it"?"it-IT":"en-GB",{style:"currency",currency:"EUR"});
const fmt0 = new Intl.NumberFormat(L==="it"?"it-IT":"en-GB",{style:"currency",currency:"EUR",maximumFractionDigits:0});
const df = d => new Date(d+"T00:00:00").toLocaleDateString(L==="it"?"it-IT":"en-GB",{day:"2-digit",month:"short",year:"numeric"});
const mf = m => new Date(m+"-01T00:00:00").toLocaleDateString(L==="it"?"it-IT":"en-GB",{month:"short",year:"2-digit"});
const esc = s => String(s==null?"":s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const S = D.summary, labels = S.labels;
const lab = c => labels[c] || c;
const app = document.getElementById("app");
const sumYearly = D.recurring.filter(r=>r.yearly_cost&&r.active).reduce((a,r)=>a+r.yearly_cost,0);

let h = `<header><h1>${T.title}</h1><p>${T.period} ${T.from} ${df(S.period.from)} ${T.to} ${df(S.period.to)} · ${Math.round(D.coverage.share*100)}% ${T.categorised}</p></header>
<nav aria-label="sections"><a href="#overview">${T.overview}</a><a href="#recurring">${T.recurring}</a><a href="#costs">${T.costs}</a><a href="#anomalies">${T.anomalies}</a><a href="#deductions">${T.ded}</a><a href="#transactions">${T.tx}</a></nav>
<section id="overview"><div class="tiles">
 <div class="card tile"><div class="label">${T.spent}</div><div class="value">${fmt0.format(S.totals.expenses)}</div></div>
 <div class="card tile"><div class="label">${T.income}</div><div class="value">${fmt0.format(S.totals.income)}</div></div>
 <div class="card tile"><div class="label">${T.net}</div><div class="value">${fmt0.format(S.totals.net)}</div></div>
 <div class="card tile"><div class="label">${T.perMonth}</div><div class="value">${fmt0.format(S.totals.monthly_expenses)}</div></div>
 <div class="card tile"><div class="label">${T.subs}</div><div class="value">${fmt0.format(sumYearly)}</div><div class="sub">${T.perYear}</div></div>
 <div class="card tile"><div class="label">${T.bank}</div><div class="value">${fmt0.format(D.bank_costs.yearly_estimate ?? D.bank_costs.total)}</div><div class="sub">${D.bank_costs.yearly_estimate!=null?T.yearEst:T.total}</div></div>
</div>
<div class="grid2" style="margin-top:16px">
 <div class="card"><h2>${T.months}</h2><div class="legend"><span><i style="background:var(--series-1)"></i>${T.expenses}</span><span><i style="background:var(--series-2)"></i>${T.income}</span></div>
  <div class="chart" id="chart"></div><button id="tbtn" class="small" style="margin-top:8px">${T.showTable}</button><div id="mtable" hidden></div></div>
 <div class="card"><h2>${T.cats}</h2><div class="bars" id="cats"></div></div>
</div></section>`;

// recurring
h += `<section id="recurring"><h2>${T.recurring}</h2><div class="card">`;
if (!D.recurring.length) h += `<p class="empty">${T.none}</p>`; else {
 h += `<table><thead><tr><th>${T.merchant}</th><th>${T.period2}</th><th class="num">${T.last}</th><th class="num">${T.yearly}</th><th>${T.next}</th></tr></thead><tbody>`;
 for (const r of D.recurring) {
  const b = [];
  if (r.price_change && r.price_change.pct>0) b.push(`<span class="badge warn">▲ ${T.priceUp} ${r.price_change.pct}%</span>`);
  if (r.trial_converted) b.push(`<span class="badge warn">${T.trial}</span>`);
  if (!r.active) b.push(`<span class="badge">${T.stopped}</span>`);
  if (r.confidence==="possible") b.push(`<span class="badge">${T.possible}</span>`);
  h += `<tr><td><strong>${esc(r.merchant)}</strong><div class="small muted">${esc(lab(r.category))} · ${r.count} ${T.count.toLowerCase()}</div>${b.join("")}</td>
  <td>${esc(r.period||"—")}</td><td class="num">${fmt.format(r.last_amount)}</td><td class="num">${r.yearly_cost?fmt.format(r.yearly_cost):"—"}</td><td>${r.next_expected&&r.active?df(r.next_expected):"—"}</td></tr>`;
 }
 h += `</tbody></table>`;
}
h += `</div></section>`;

// bank costs
h += `<section id="costs"><h2>${T.costs}</h2><div class="card">`;
if (!D.bank_costs.items.length) h += `<p class="empty">${T.none}</p>`; else {
 h += `<table><thead><tr><th>${T.category}</th><th class="num">${T.count}</th><th class="num">${T.total}</th></tr></thead><tbody>`;
 for (const i of D.bank_costs.items) h += `<tr><td>${esc(i.label)}<div class="small muted">${i.examples.map(esc).join(" · ")}</div></td><td class="num">${i.count}</td><td class="num">${fmt.format(i.total)}</td></tr>`;
 h += `<tr><td><strong>${T.total}</strong></td><td></td><td class="num"><strong>${fmt.format(D.bank_costs.total)}</strong></td></tr></tbody></table>`;
 if (D.bank_costs.yearly_estimate!=null) h += `<p class="note">${T.yearEst}: <strong>${fmt.format(D.bank_costs.yearly_estimate)}</strong></p>`;
}
h += `</div></section>`;

// anomalies
h += `<section id="anomalies"><h2>${T.anomalies}</h2><div class="card">`;
if (!D.anomalies.length) h += `<p class="empty">${T.none}</p>`; else {
 h += `<table><thead><tr><th>${T.date}</th><th>${T.description}</th><th class="num">${T.amount}</th></tr></thead><tbody>`;
 for (const a of D.anomalies.slice(0,60)) h += `<tr><td>${df(a.date)}</td><td><span class="badge ${a.type==="duplicate"?"crit":"warn"}">${esc(T.types[a.type]||a.type)}</span> ${esc(a.description)}<div class="small muted">${esc(a.why)}</div></td><td class="num">${fmt.format(a.amount)}</td></tr>`;
 h += `</tbody></table>`;
}
h += `</div></section>`;

// deductions
h += `<section id="deductions"><h2>${T.ded}</h2><div class="card"><p class="small muted" style="margin-top:0">${T.dedNote}</p>`;
if (!D.deductions.length) h += `<p class="empty">${T.none}</p>`;
for (const g of D.deductions) {
 h += `<details><summary><strong>${esc(g.label)} ${g.year}</strong> — ${fmt.format(g.total)} · ${g.count} ${T.items}</summary>
 <p class="small">${esc(g.rule)}</p><table><tbody>${g.items.map(i=>`<tr><td>${df(i.date)}</td><td>${esc(i.description)}</td><td class="num">${fmt.format(i.amount)}</td></tr>`).join("")}</tbody></table>
 <p class="note">${T.sources}: ${g.sources.map(esc).join(" · ")}</p></details>`;
}
h += `</div></section>`;

// transactions
const months = S.months.map(m=>m.month);
const cats = [...new Set(D.transactions.map(t=>t.category))].sort((a,b)=>lab(a).localeCompare(lab(b)));
h += `<section id="transactions"><h2>${T.tx}</h2><div class="card"><div class="filters">
 <input id="q" type="search" placeholder="${T.search}" aria-label="${T.search}">
 <select id="fc" aria-label="${T.category}"><option value="">${T.allCats}</option>${cats.map(c=>`<option value="${esc(c)}">${esc(lab(c))}</option>`).join("")}</select>
 <select id="fm" aria-label="${T.period}"><option value="">${T.allMonths}</option>${months.slice().reverse().map(m=>`<option value="${m}">${mf(m)}</option>`).join("")}</select>
 <button id="fx">${T.clear}</button></div>
 <table><thead><tr><th>${T.date}</th><th>${T.description}</th><th>${T.category}</th><th class="num">${T.amount}</th></tr></thead><tbody id="txb"></tbody></table>
 <p class="small muted" id="txc"></p><button id="txm" hidden>${T.more}</button></div></section>`;

// files
h += `<footer><p><strong>${T.files}:</strong> ${D.files.map(f=>`${esc(f.path)} — ${esc(f.profile_name)} (${f.verified?T.verified:T.generic}, ${f.transactions})${f.balance_check?` · ${f.balance_check.ok?"✓ "+T.balanceOk:"⚠ "+T.balanceKo}`:""}`).join("; ")}</p><p>${T.privacy}</p></footer>`;
app.innerHTML = h;

// monthly chart (grouped bars, one axis)
(function(){
 const el = document.getElementById("chart"), data = S.months;
 const W = 520, H = 240, P = {l:56,r:8,t:10,b:28};
 const max = Math.max(1, ...data.map(m=>Math.max(m.expenses,m.income)));
 const step = Math.pow(10, Math.floor(Math.log10(max))); const top = Math.ceil(max/step)*step;
 const iw = W-P.l-P.r, ih = H-P.t-P.b, gw = iw/Math.max(1,data.length), bw = Math.max(3, Math.min(18,(gw-6)/2));
 const y = v => P.t + ih - v/top*ih;
 let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${T.months}">`;
 for (let i=0;i<=4;i++){const v=top*i/4; s+=`<line x1="${P.l}" x2="${W-P.r}" y1="${y(v)}" y2="${y(v)}" stroke="var(--grid)" stroke-width="1"/><text x="${P.l-6}" y="${y(v)+4}" text-anchor="end" font-size="11" fill="var(--text-secondary)">${fmt0.format(v)}</text>`;}
 data.forEach((m,i)=>{
  const cx = P.l + gw*i + gw/2;
  const r = (x,v,c)=>{const hgt=Math.max(0,y(0)-y(v)); const rr=Math.min(4,hgt,bw/2);
   return `<path d="M${x},${y(0)} V${y(v)+rr} Q${x},${y(v)} ${x+rr},${y(v)} H${x+bw-rr} Q${x+bw},${y(v)} ${x+bw},${y(v)+rr} V${y(0)} Z" fill="${c}"/>`;};
  s += r(cx-bw-1, m.expenses, "var(--series-1)") + r(cx+1, m.income, "var(--series-2)");
  if (data.length<=14 || i%Math.ceil(data.length/12)===0) s+=`<text x="${cx}" y="${H-8}" text-anchor="middle" font-size="11" fill="var(--text-secondary)">${mf(m.month)}</text>`;
  s += `<rect class="hit" data-i="${i}" x="${P.l+gw*i}" y="${P.t}" width="${gw}" height="${ih}" fill="transparent"/>`;
 });
 s += `<line x1="${P.l}" x2="${W-P.r}" y1="${y(0)}" y2="${y(0)}" stroke="var(--text-secondary)" stroke-width="1"/></svg><div class="tooltip" id="tt"></div>`;
 el.innerHTML = s;
 const tt = document.getElementById("tt");
 el.querySelectorAll(".hit").forEach(r=>{
  r.addEventListener("mousemove",e=>{const m=data[+r.dataset.i]; const box=el.getBoundingClientRect();
   tt.innerHTML=`<strong>${mf(m.month)}</strong><br>${T.expenses}: ${fmt.format(m.expenses)}<br>${T.income}: ${fmt.format(m.income)}`;
   tt.style.display="block"; tt.style.left=Math.min(e.clientX-box.left+12, box.width-160)+"px"; tt.style.top=(e.clientY-box.top-10)+"px";});
  r.addEventListener("mouseleave",()=>{tt.style.display="none";});
  r.addEventListener("click",()=>{document.getElementById("fm").value=data[+r.dataset.i].month; render(true);});
 });
 const tb = document.getElementById("mtable"), btn = document.getElementById("tbtn");
 tb.innerHTML = `<table><thead><tr><th>${T.period}</th><th class="num">${T.expenses}</th><th class="num">${T.income}</th></tr></thead><tbody>${data.map(m=>`<tr><td>${mf(m.month)}</td><td class="num">${fmt.format(m.expenses)}</td><td class="num">${fmt.format(m.income)}</td></tr>`).join("")}</tbody></table>`;
 btn.addEventListener("click",()=>{tb.hidden=!tb.hidden; btn.textContent=tb.hidden?T.showTable:T.hideTable;});
})();

// category bars (single series)
(function(){
 const el = document.getElementById("cats"), list = S.categories, max = Math.max(1,...list.map(c=>c.total));
 el.innerHTML = list.map(c=>`<div class="row" tabindex="0" role="button" data-c="${esc(c.id)}" title="${esc(c.label)}"><span>${esc(c.label)}</span>
  <span class="track"><span class="fill" style="display:block;width:${(c.total/max*100).toFixed(1)}%"></span></span>
  <span class="amt">${fmt0.format(c.total)} <span class="small muted">${Math.round(c.share*100)}%</span></span></div>`).join("") || `<p class="empty">${T.none}</p>`;
 el.querySelectorAll(".row").forEach(r=>{const go=()=>{document.getElementById("fc").value=r.dataset.c; render(true);};
  r.addEventListener("click",go); r.addEventListener("keydown",e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();go();}});});
})();

// transactions table
let shown = 200;
function render(scroll){
 const q = document.getElementById("q").value.trim().toLowerCase(), c = document.getElementById("fc").value, m = document.getElementById("fm").value;
 const rows = D.transactions.filter(t=>(!c||t.category===c)&&(!m||t.date.startsWith(m))&&(!q||t.description.toLowerCase().includes(q)||t.merchant.toLowerCase().includes(q)));
 const tot = rows.filter(t=>!t.internal).reduce((a,t)=>a+t.amount,0);
 document.getElementById("txb").innerHTML = rows.slice(0,shown).map(t=>`<tr${t.internal?' class="muted"':""}><td>${df(t.date)}</td><td>${esc(t.description)}${t.internal?` <span class="badge">${T.internal}</span>`:""}${t.currency!=="EUR"?` <span class="badge">${esc(t.currency)}</span>`:""}</td><td class="small">${esc(lab(t.category))}</td><td class="num ${t.amount>0?"pos":"neg"}">${fmt.format(t.amount)}</td></tr>`).join("");
 document.getElementById("txc").textContent = `${rows.length} · ${T.total} ${fmt.format(tot)}`;
 document.getElementById("txm").hidden = rows.length <= shown;
 if (scroll) document.getElementById("transactions").scrollIntoView({behavior:"smooth"});
}
["q","fc","fm"].forEach(id=>document.getElementById(id).addEventListener("input",()=>{shown=200;render();}));
document.getElementById("fx").addEventListener("click",()=>{["q","fc","fm"].forEach(id=>document.getElementById(id).value="");shown=200;render();});
document.getElementById("txm").addEventListener("click",()=>{shown+=300;render();});
render();
})();
</script>
</body>
</html>
"""


def to_html(analysis: dict, files: list[dict]) -> str:
    payload = {k: v for k, v in analysis.items() if k != "uncategorised"}
    payload["files"] = files
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    title = "Dove vanno i tuoi soldi" if analysis.get("language") == "it" else "Where your money goes"
    return (TEMPLATE.replace("__LANG__", html.escape(analysis.get("language", "en")))
            .replace("__TITLE__", f"{title} · spending-lens").replace("__DATA__", data))
