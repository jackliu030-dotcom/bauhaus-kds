# -*- coding: utf-8 -*-
"""关系规范化与图谱：卡片关系区 → 去重 → 门禁 → relations.json / graph.json / graph.html"""
import io, os, json, collections
import kds_common as K

KNOW = os.path.join(K.ROOT, "03-knowledge")


def main():
    preds = K.predicates()
    cards = K.cards()
    by_slug = {c["slug"]: c for c in cards}
    reviews = K.relation_reviews()

    raw = []
    for c in cards:
        for r in K.relations_of(c["body"]):
            raw.append(dict(subject=c["slug"], predicate=r["predicate"], object=r["target"],
                            source=r["source"], line=r["line"], note=r["note"],
                            pending=r["pending"]))

    # 规范化：反向谓词折算为规范方向，同一对端点只保留一条
    order = {p: i for i, p in enumerate(preds)}

    def canon(pred):
        inv = preds[pred]["inverse"]
        if inv == pred:
            return pred, False
        return (pred, False) if order[pred] < order[inv] else (inv, True)

    edges, dropped = {}, []
    for r in raw:
        cpred, flip = canon(r["predicate"])
        s, o = (r["object"], r["subject"]) if flip else (r["subject"], r["object"])
        if preds[cpred]["inverse"] == cpred:
            s, o = sorted([s, o])
        key = (cpred, s, o)
        if key in edges:
            dropped.append(r)
            continue
        edges[key] = dict(subject=s, predicate=cpred, object=o,
                          source=r["source"], line=r["line"], note=r["note"],
                          pending=r["pending"])

    out, gated, missing = [], [], []
    for key, e in edges.items():
        rec = reviews.get(key)
        verdict = rec["verdict"] if rec else "pending"
        if not rec:
            missing.append(key)
        row = dict(subject=e["subject"], predicate=e["predicate"], object=e["object"],
                   subject_title=by_slug[e["subject"]]["fm"]["title"],
                   object_title=by_slug[e["object"]]["fm"]["title"],
                   subject_type=by_slug[e["subject"]]["fm"]["type"],
                   object_type=by_slug[e["object"]]["fm"]["type"],
                   source_id=e["source"], source_span="L%d" % e["line"],
                   basis=e["note"], verdict=verdict, reviewed=bool(rec and rec.get("reviewed")))
        out.append(row)
        if verdict == "supported":
            gated.append(row)

    with io.open(os.path.join(KNOW, "relations.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(dict(generated="2026-12-03", total=len(out),
                       supported=len(gated), pending=len(out) - len(gated),
                       predicates=len(preds), edges=out), fh, ensure_ascii=False, indent=1)

    pend = [r for r in out if r["verdict"] != "supported"]
    nodes = []
    degree = collections.Counter()
    for e in gated:
        degree[e["subject"]] += 1
        degree[e["object"]] += 1
    for c in cards:
        nodes.append(dict(id=c["slug"], title=c["fm"]["title"], type=c["fm"]["type"],
                          sub_type=c["fm"].get("sub_type"),
                          degree=degree.get(c["slug"], 0)))
    graph = dict(generated="2026-12-03", nodes=nodes, edges=gated, pending_edges=pend,
                 stats=dict(nodes=len(nodes), edges=len(gated), pending=len(pend)))
    with io.open(os.path.join(KNOW, "graph.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(graph, fh, ensure_ascii=False, indent=1)

    html = HTML.replace("__DATA__", json.dumps(graph, ensure_ascii=False))
    with io.open(os.path.join(KNOW, "graph.html"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(html)

    print("关系边 %d 条（去重丢弃 %d 条重复记录）；门禁放行 %d，待判读 %d。"
          % (len(out), len(dropped), len(gated), len(out) - len(gated)))
    print("节点 %d 个；平均度 %.2f" % (len(nodes), 2.0 * len(gated) / max(len(nodes), 1)))
    if missing:
        print("未在门禁台账登记：%d 条" % len(missing))
    iso = [n["title"] for n in nodes if n["degree"] == 0]
    if iso:
        print("孤立节点：", "、".join(iso))


HTML = r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>包豪斯专题知识图谱</title>
<style>
 body{margin:0;background:#f7f6f3;font-family:"Microsoft YaHei","PingFang SC",system-ui,sans-serif;color:#22201d}
 header{padding:18px 26px 10px}
 h1{margin:0;font-size:19px;font-weight:600;letter-spacing:.5px}
 .meta{font-size:12px;color:#6b665e;margin-top:6px}
 #wrap{position:relative}
 canvas{display:block;width:100%;height:calc(100vh - 96px);background:#f7f6f3}
 .legend{position:absolute;left:26px;bottom:22px;font-size:12px;line-height:1.9;color:#4a463f}
 .legend i{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px}
 #tip{position:absolute;pointer-events:none;background:#fffdf8;border:1px solid #d9d4c8;
      padding:6px 9px;font-size:12px;border-radius:4px;display:none;box-shadow:0 2px 8px rgba(0,0,0,.08)}
</style></head><body>
<header>
 <h1>包豪斯与德国现代设计教育 · 知识元关系图谱</h1>
 <div class="meta" id="meta"></div>
</header>
<div id="wrap">
 <canvas id="cv"></canvas>
 <div class="legend" id="lg"></div>
 <div id="tip"></div>
</div>
<script>
const G = __DATA__;
const COL = {person:"#8c5a3c",institution:"#3f6f8a",place:"#6f8f5a",building:"#a8752f",
             work:"#9a4b52",publication:"#5b5f8a",term:"#7a6f9c",concept:"#4f7f7a",
             procedure:"#8a7a4f",event:"#b0603a",culture:"#7d5a8a"};
const cv=document.getElementById("cv"), ctx=cv.getContext("2d"), tip=document.getElementById("tip");
let W=0,H=0,DPR=window.devicePixelRatio||1;
function resize(){W=cv.clientWidth;H=cv.clientHeight;cv.width=W*DPR;cv.height=H*DPR;ctx.setTransform(DPR,0,0,DPR,0,0);}
window.addEventListener("resize",()=>{resize();});
resize();
const N=G.nodes.map((n,i)=>({...n,x:W/2+Math.cos(i*2.399)*Math.min(W,H)*0.34,
  y:H/2+Math.sin(i*2.399)*Math.min(W,H)*0.34,vx:0,vy:0,r:3+Math.sqrt(n.degree)*2.1}));
const idx={};N.forEach(n=>idx[n.id]=n);
const E=G.edges.map(e=>({s:idx[e.subject],t:idx[e.object],p:e.predicate})).filter(e=>e.s&&e.t);
const P=(G.pending_edges||[]).map(e=>({s:idx[e.subject],t:idx[e.object]})).filter(e=>e.s&&e.t);
document.getElementById("meta").textContent =
  G.stats.nodes+" 个知识元 · "+G.stats.edges+" 条已放行关系 · "+G.stats.pending+" 条待判读（虚线）· 生成于 "+G.generated;
const types=[...new Set(G.nodes.map(n=>n.type))];
document.getElementById("lg").innerHTML=types.map(t=>
  '<div><i style="background:'+(COL[t]||"#888")+'"></i>'+t+'</div>').join("");
let alpha=1;
function tick(){
  for(let i=0;i<N.length;i++){const a=N[i];
    for(let j=i+1;j<N.length;j++){const b=N[j];
      let dx=b.x-a.x,dy=b.y-a.y,d2=dx*dx+dy*dy+0.01,d=Math.sqrt(d2);
      if(d<420){const f=1400/d2;dx/=d;dy/=d;a.vx-=dx*f;a.vy-=dy*f;b.vx+=dx*f;b.vy+=dy*f;}}}
  E.forEach(e=>{let dx=e.t.x-e.s.x,dy=e.t.y-e.s.y,d=Math.sqrt(dx*dx+dy*dy)+0.01;
    const f=(d-105)*0.012;dx/=d;dy/=d;e.s.vx+=dx*f;e.s.vy+=dy*f;e.t.vx-=dx*f;e.t.vy-=dy*f;});
  N.forEach(n=>{n.vx+=(W/2-n.x)*0.0016;n.vy+=(H/2-n.y)*0.0016;
    n.vx*=0.86;n.vy*=0.86;n.x+=n.vx*alpha;n.y+=n.vy*alpha;
    n.x=Math.max(28,Math.min(W-28,n.x));n.y=Math.max(24,Math.min(H-24,n.y));});
  alpha=Math.max(0.28,alpha*0.995);
}
function draw(){
  ctx.clearRect(0,0,W,H);
  ctx.lineWidth=0.7;
  ctx.setLineDash([4,4]);
  P.forEach(e=>{ctx.strokeStyle="rgba(150,120,90,0.38)";
    ctx.beginPath();ctx.moveTo(e.s.x,e.s.y);ctx.lineTo(e.t.x,e.t.y);ctx.stroke();});
  ctx.setLineDash([]);
  E.forEach(e=>{ctx.strokeStyle="rgba(90,84,74,0.20)";
    ctx.beginPath();ctx.moveTo(e.s.x,e.s.y);ctx.lineTo(e.t.x,e.t.y);ctx.stroke();});
  N.forEach(n=>{ctx.beginPath();ctx.arc(n.x,n.y,n.r,0,6.2832);
    ctx.fillStyle=COL[n.type]||"#888";ctx.fill();
    ctx.strokeStyle="#f7f6f3";ctx.lineWidth=1.2;ctx.stroke();});
  ctx.font="11px 'Microsoft YaHei',sans-serif";ctx.textAlign="center";
  N.forEach(n=>{if(n.degree>=4){ctx.fillStyle="#3a3630";
    ctx.fillText(n.title.split("（")[0],n.x,n.y-n.r-4);}});
}
let hover=null;
cv.addEventListener("mousemove",ev=>{
  const r=cv.getBoundingClientRect(),mx=ev.clientX-r.left,my=ev.clientY-r.top;
  hover=N.find(n=>Math.hypot(n.x-mx,n.y-my)<n.r+5);
  if(hover){tip.style.display="block";tip.style.left=(mx+12)+"px";tip.style.top=(my+10)+"px";
    tip.textContent=hover.title+"（"+hover.type+"，度 "+hover.degree+"）";}
  else tip.style.display="none";
});
function loop(){tick();draw();requestAnimationFrame(loop);}
loop();
</script></body></html>
"""


if __name__ == "__main__":
    main()
