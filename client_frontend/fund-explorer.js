"use strict";
// Demonstration-only catalog. Never present these figures as actual fund disclosures.
// Production: replace with validated fund master, NAV, returns and point-in-time holdings API.
const FUNDS = [
  {id:"SPY",name:"SPDR S&P 500 ETF Trust",category:"US Large Cap Core",return1y:13.8,benchmark:12.7,peerMedian:12.1,rank:35,aum:"Illustrative $600B",fee:"Illustrative 0.09%",inception:"1993",style:"Passive / Large blend",alloc:[["Technology",31],["Financials",14],["Healthcare",12],["Industrials",9],["Other",34]]},
  {id:"VTI",name:"Vanguard Total Stock Market ETF",category:"US Broad Equity",return1y:12.5,benchmark:12.1,peerMedian:11.9,rank:41,aum:"Illustrative $450B",fee:"Illustrative 0.03%",inception:"2001",style:"Passive / Broad market",alloc:[["Technology",29],["Financials",14],["Healthcare",11],["Industrials",11],["Other",35]]},
  {id:"QQQ",name:"Invesco QQQ Trust",category:"US Large Cap Growth",return1y:19.4,benchmark:17.1,peerMedian:15.3,rank:22,aum:"Illustrative $300B",fee:"Illustrative 0.20%",inception:"1999",style:"Passive / Growth",alloc:[["Technology",51],["Consumer discretionary",16],["Communications",15],["Healthcare",7],["Other",11]]},
  {id:"AGG",name:"iShares Core US Aggregate Bond ETF",category:"US Fixed Income",return1y:4.1,benchmark:4.0,peerMedian:3.8,rank:43,aum:"Illustrative $120B",fee:"Illustrative 0.03%",inception:"2003",style:"Passive / Investment grade",alloc:[["Treasuries",43],["Mortgage-backed",25],["Corporate",22],["Government-related",7],["Other",3]]},
  {id:"ESGU",name:"iShares ESG Aware MSCI USA ETF",category:"US ESG Equity",return1y:14.4,benchmark:13.8,peerMedian:12.9,rank:31,aum:"Illustrative $15B",fee:"Illustrative 0.15%",inception:"2016",style:"ESG-screened / Large blend",alloc:[["Technology",34],["Financials",13],["Healthcare",12],["Consumer discretionary",10],["Other",31]]}
];
const PALETTE=["#7dd3c7","#62a4d3","#f9c572","#b59cda","#6d879a"];
const $=selector=>document.querySelector(selector);
const state={selected:FUNDS[0],period:"1Y",newsRequest:0};
const svgNS="http://www.w3.org/2000/svg";
const formatPercent=n=>(n>=0?"+":"")+n.toFixed(2)+"%";
function el(tag,classes,text){
  const node=document.createElement(tag);
  if(classes)node.className=classes;
  if(text!==undefined)node.textContent=text;
  return node;
}
function svg(tag,attributes){
  const node=document.createElementNS(svgNS,tag);
  Object.entries(attributes).forEach(([key,value])=>node.setAttribute(key,String(value)));
  return node;
}
function renderDirectory(){
  const term=$("#fund-search").value.trim().toLowerCase();
  const matches=FUNDS.filter(f=>[f.id,f.name,f.category].some(v=>v.toLowerCase().includes(term)));
  $("#matches").textContent=matches.length+" matching demo fund"+(matches.length===1?"":"s");
  const tbody=$("#fund-results");tbody.replaceChildren();
  if(!matches.length){
    const row=el("tr");const cell=el("td","","No matching funds in the demonstration catalog.");
    cell.colSpan=4;row.append(cell);tbody.append(row);return;
  }
  for(const fund of matches){
    const tr=el("tr");tr.setAttribute("aria-selected",String(state.selected.id===fund.id));
    const name=el("td");const strong=el("strong","",fund.id);const sub=el("span","",fund.name);name.append(strong,sub);
    const category=el("td","",fund.category);
    const performance=el("td","",formatPercent(fund.return1y));
    const choose=el("td");const button=el("button","",state.selected.id===fund.id?"Selected":"View");
    button.type="button";button.setAttribute("aria-label","View "+fund.name);
    button.addEventListener("click",()=>selectFund(fund.id));
    choose.append(button);tr.append(name,category,performance,choose);tbody.append(tr);
  }
}
function renderMetrics(fund){
  const container=$("#fund-metrics");container.replaceChildren();
  for(const [label,value] of [
    ["Demo 1Y total return",formatPercent(fund.return1y)],
    ["Demo benchmark",formatPercent(fund.benchmark)],
    ["Demo peer rank",String(fund.rank)+"/100"],
    ["Expense ratio",fund.fee]
  ]){
    const card=el("div","metric");card.append(el("span","",label),el("strong","",value));container.append(card);
  }
}
function buildSeries(target,period,variant){
  const lengths={"1M":8,"3M":13,"1Y":25,"3Y":37,"5Y":61};
  const scales={"1M":.12,"3M":.28,"1Y":1,"3Y":2.7,"5Y":4.4};
  const count=lengths[period];const scale=scales[period];
  return Array.from({length:count},(_,i)=>{
    const t=i/(count-1);
    const wave=Math.sin(t*Math.PI*5+variant)*1.0+Math.sin(t*Math.PI*11+variant)*.45;
    const amplitude=(1-t)*.8+t*.8;
    return target*scale*t+wave*amplitude*scale;
  }).map((v,i,a)=>i===0?0:i===a.length-1?target*scale:v);
}
function renderChart(fund){
  const root=$("#performance-chart");
  Array.from(root.children).filter(n=>!["title","desc"].includes(n.tagName.toLowerCase())).forEach(n=>n.remove());
  const a=buildSeries(fund.return1y,state.period,0.8);
  const b=buildSeries(fund.benchmark,state.period,2.1);
  const values=a.concat(b,0);const min=Math.min(...values)-2;const max=Math.max(...values)+2;
  const left=48,top=17,width=612,height=207;
  const project=(value,index,total)=>[left+index/(total-1)*width,top+(max-value)/(max-min)*height];
  for(let i=0;i<5;i++){
    const value=min+(max-min)*i/4;const y=project(value,0,2)[1];
    root.append(svg("line",{x1:left,y1:y,x2:left+width,y2:y,stroke:"#597586","stroke-opacity":".32"}));
    const text=svg("text",{x:43,y:y+4,fill:"#c1d0dc","font-size":"12","text-anchor":"end"});
    text.textContent=value.toFixed(0)+"%";root.append(text);
  }
  for(const [points,color] of [[b,"#f9c572"],[a,"#7dd3c7"]]){
    const path=svg("polyline",{points:points.map((n,i)=>project(n,i,points.length).map(v=>v.toFixed(2)).join(",")).join(" "),fill:"none",stroke:color,"stroke-width":"3","stroke-linejoin":"round","stroke-linecap":"round"});
    root.append(path);
  }
  $("#chart-description").textContent="Simulated "+state.period+" cumulative performance. Fund: "+formatPercent(a[a.length-1])+"; illustrative benchmark: "+formatPercent(b[b.length-1])+".";
}
function renderAllocation(fund){
  const pie=$("#allocation-pie"),legend=$("#allocation-legend");legend.replaceChildren();
  let position=0;const stops=[];
  for(let i=0;i<fund.alloc.length;i++){
    const [label,weight]=fund.alloc[i];const color=PALETTE[i];
    stops.push(color+" "+position+"% "+(position+weight)+"%");
    position+=weight;
    const row=el("div");const swatch=el("span","swatch");swatch.style.backgroundColor=color;
    row.append(swatch,el("span","",label),el("strong","",weight+"%"));legend.append(row);
  }
  pie.style.background="conic-gradient("+stops.join(",")+")";
  pie.setAttribute("aria-label",fund.alloc.map(([label,weight])=>label+" "+weight+" percent").join(", "));
  const characteristics=$("#fund-characteristics");characteristics.replaceChildren();
  for(const [name,value] of [["Fund inception year",fund.inception],["Style",fund.style],["Net assets",fund.aum],["Universe",fund.category]]){
    const wrapper=el("div");wrapper.append(el("dt","",name),el("dd","",value));characteristics.append(wrapper);
  }
}
function renderPeers(fund){
  const container=$("#peer-stats");container.replaceChildren();
  for(const [name,value] of [["Synthetic peer median",formatPercent(fund.peerMedian)],["Demo excess return",formatPercent(fund.return1y-fund.benchmark)],["Synthetic percentile rank",fund.rank+" (1=best)"]]){
    const node=el("div");node.append(el("span","",name),el("strong","",value));container.append(node);
  }
}
function selectFund(id){
  const fund=FUNDS.find(f=>f.id===id);if(!fund)return;
  state.selected=fund;state.newsRequest++;
  $("#fetch-news").disabled=false;
  $("#selected-ticker").textContent=fund.id+" · US fund research";
  $("#selected-name").textContent=fund.name;
  $("#selected-category").textContent=fund.category;
  $("#news-status").textContent="Select Fetch fund news to request current headlines for "+fund.id+".";
  $("#news-results").replaceChildren();
  renderDirectory();renderMetrics(fund);renderChart(fund);renderAllocation(fund);renderPeers(fund);
}
function newsBase(){
  // Same-origin by default. A separate FastAPI service may set this before the script loads.
  const base=window.RAGWAR_NEWS_API_BASE||"";
  if(base && !/^https:\/\/[a-z0-9.-]+(:\d+)?$/i.test(base))throw new Error("Invalid configured news API origin");
  return base;
}
async function fetchNews(){
  const fund=state.selected;const request=++state.newsRequest;
  const button=$("#fetch-news"),status=$("#news-status"),results=$("#news-results");
  results.replaceChildren();status.textContent="Retrieving attributed headlines for "+fund.id+"…";
  button.disabled=true;
  try{
    const response=await fetch(newsBase()+"/api/funds/"+encodeURIComponent(fund.id)+"/news",{headers:{"Accept":"application/json"},signal:AbortSignal.timeout(12000)});
    if(!response.ok)throw new Error("News service returned "+response.status);
    const payload=await response.json();
    if(request!==state.newsRequest)return;
    if(!payload||payload.ticker!==fund.id||!Array.isArray(payload.items))throw new Error("Unexpected news response");
    const items=payload.items.slice(0,10);
    if(!items.length){status.textContent="No verified headlines found for this fund.";return;}
    status.textContent=items.length+" sourced headline(s) retrieved. Check the underlying articles before drawing conclusions.";
    for(const item of items){
      if(typeof item.url!=="string"||!/^https:\/\//i.test(item.url))continue;
      const article=el("article","news-item");
      const link=el("a","",String(item.title||"Open source article"));
      link.href=item.url;link.target="_blank";link.rel="noopener noreferrer";
      const meta=el("small","",[item.source,item.published_at].filter(Boolean).join(" · "));
      article.append(link,meta);results.append(article);
    }
  }catch(error){
    if(request!==state.newsRequest)return;
    status.textContent="News unavailable. Start the optional backend and verify the source connection. No headlines were fabricated.";
  }finally{
    if(request===state.newsRequest)button.disabled=false;
  }
}
$("#fund-search").addEventListener("input",renderDirectory);
$("#period-select").addEventListener("change",event=>{state.period=event.target.value;renderChart(state.selected);});
$("#fetch-news").addEventListener("click",fetchNews);
selectFund("SPY");
