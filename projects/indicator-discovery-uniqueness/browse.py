"""Create a standalone, offline view of the local discovery index."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGE = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>Bamboo TA · Discovery</title>
<style>
body{font:15px system-ui;margin:4vw;color:#193936;background:#f3f6f1}
h1{font-size:clamp(22px,4vw,36px);margin:0} header{color:#24624c;font-weight:700;letter-spacing:2px}
input,select,button{padding:10px;border:1px solid #acc1b4;background:white;border-radius:6px;margin:3px}
button{cursor:pointer}button:disabled{opacity:.5}table{width:100%;border-collapse:collapse;background:white}
td,th{padding:12px 9px;border-bottom:1px solid #dde7e3;text-align:left}th{background:#154f43;color:white}
tr:hover{background:#e2eee8}summary{cursor:pointer}pre{white-space:pre-wrap;max-width:52vw;overflow-wrap:anywhere}
nav{margin:16px 0}section{overflow:auto}small{color:#436755}strong{padding:10px}
</style>
<header>BAMBOO TA · LOCAL RESEARCH</header>
<h1>Indicator Discovery &amp; Uniqueness</h1>
<p>Research candidates only. Open a title for market details. Similarity ranges from 0 to 1.
A low score does not establish a new formula or a trading advantage.</p>
<nav><input id="query" type="search" aria-label="Search" placeholder="ID, title, family, component">
<select id="stage" aria-label="Scope"><option value="all">Full screening</option>
<option value="first">Initial cohort · original verdict</option></select>
<select id="decision" aria-label="Decision"></select>
<button id="prev">Previous</button><button id="next">Next</button><strong id="count"></strong></nav>
<section><table><thead><tr><th>ID</th><th>Title / output</th><th>Review status</th>
<th>Reference</th><th>Similarity</th><th>Peer</th><th>ms</th></tr></thead><tbody id="results"></tbody></table></section>
<p>Reference, peer and output details use the full screening. The initial cohort filter restores only its decision.
Market order: BTC/USDT daily, ETH/USDT daily, BTC/USDT 4h. Regimes −1 / 0 / 1 indicate falling, sideways and rising markets.</p>
<script type="application/json" id="data">DATA_HERE</script>
<script>
const el=id=>document.getElementById(id), rows=JSON.parse(el("data").textContent);
let page=0;
el("decision").add(new Option("All decisions",""));
for(const name of [...new Set(rows.flatMap(r=>[r.decision,r.first_decision]).filter(Boolean))].sort())
  el("decision").add(new Option(name,name));
el("decision").value="priority_review";
function draw(){
 const first=el("stage").value==="first", status=r=>first?r.first_decision:r.decision;
 const query=el("query").value.toLowerCase(), decision=el("decision").value;
 const found=rows.filter(r=>status(r)&&(!decision||status(r)===decision)&&
  [r.id,r.name,r.algorithm_family,r.components].join(" ").toLowerCase().includes(query));
 const start=page*50, list=el("results");list.replaceChildren();
 el("prev").disabled=!page;el("next").disabled=start+50>=found.length;
 el("count").textContent=(found.length?start+1:0)+"–"+Math.min(start+50,found.length)+" / "+found.length;
 for(const r of found.slice(start,start+50)){
  const m=r.matches.find(x=>x.label===r.focus), tr=list.insertRow();
  tr.insertCell().textContent=r.id;
  const details=document.createElement("details"), title=document.createElement("summary");
  title.textContent=r.name;details.append(title);
  details.ontoggle=()=>{if(details.open&&details.children.length===1){
    const pre=document.createElement("pre");pre.textContent=JSON.stringify(r,null,2);details.append(pre)}};
  const cell=tr.insertCell();cell.append(details);
  const caption=document.createElement("small");caption.textContent=r.focus||r.state;cell.append(caption);
  for(const item of [status(r),m?.reference,m?.similarity.toFixed(3),
    m?.peer?m.peer[0]+" ("+m.peer_similarity.toFixed(3)+")":null,r.ms])
    tr.insertCell().textContent=item??"—";
 }
}
for(const id of ["query","stage","decision"])el(id).oninput=()=>{page=0;draw()};
el("prev").onclick=()=>{page--;draw()};el("next").onclick=()=>{page++;draw()};draw();
</script></html>"""


def render(rows):
    payload = json.dumps(rows, allow_nan=False).replace("<", r"\u003c")
    return PAGE.replace("DATA_HERE", payload)


if __name__ == "__main__":
    data = json.loads((HERE / "local/discovery.json").read_text())
    with (HERE / "local/index.html").open("x", encoding="utf-8") as file:
        file.write(render(data["rows"]))
