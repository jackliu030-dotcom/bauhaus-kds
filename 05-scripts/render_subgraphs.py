# -*- coding: utf-8 -*-
"""从 graph.json 渲染 3 张局部高分辨率子图（PNG），供纸面报告插图使用。"""
import io, os, json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import networkx as nx

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRAPH = os.path.join(ROOT, "03-knowledge", "graph.json")
OUT = os.path.join(ROOT, "06-ui-preview", "figures")

COL = {"person": "#8c5a3c", "institution": "#3f6f8a", "place": "#6f8f5a", "building": "#a8752f",
       "work": "#9a4b52", "publication": "#5b5f8a", "term": "#7a6f9c", "concept": "#4f7f7a",
       "procedure": "#8a7a4f", "event": "#b0603a", "culture": "#7d5a8a"}
ZH = {"person": "人物", "institution": "机构", "place": "地点", "building": "建筑", "work": "作品",
      "publication": "出版物", "term": "术语", "concept": "观念", "procedure": "工序",
      "event": "事件", "culture": "文化"}

FIGURES = [
    dict(name="fig1-vorkurs-chain", title="图 1  预备课程的知识来源链（Topic: vorkurs-sources）",
         nodes=["friedrich-froebel", "franz-cizek", "adolf-holzel", "ernst-schneider",
                "johannes-itten", "vorkurs", "color-contrast-exercise", "mazdaznan",
                "paul-klee", "georg-muche", "gertrud-grunow", "josef-albers",
                "german-expressionism", "werklehre"]),
    dict(name="fig2-politics", title="图 2  政治压力下的迁址与闭校（Topic: politics-and-relocation）",
         nodes=["bauhaus", "weimar", "dessau", "berlin", "bernau", "walter-gropius",
                "hannes-meyer", "ludwig-mies-van-der-rohe", "founding-1919", "exhibition-1923",
                "move-to-dessau-1925", "meyer-dismissal-1930", "closure-1933",
                "haus-am-horn", "adgb-trade-union-school", "bauhaus-dessau-building"]),
    dict(name="fig3-exile", title="图 3  流亡与再制度化（Topic: exile-reinstitutionalization）",
         nodes=["bauhaus", "black-mountain-college", "harvard-gsd", "yale-university",
                "new-bauhaus-chicago", "hfg-ulm", "josef-albers", "anni-albers",
                "laszlo-moholy-nagy", "walter-gropius", "marcel-breuer", "max-bill",
                "tomas-maldonado", "vorkurs", "materials-and-form-course", "werklehre",
                "ulm-model", "basic-design", "chicago", "ulm", "scholl-foundation"]),
]


def short(t):
    return t.split("（")[0]


def main():
    os.makedirs(OUT, exist_ok=True)
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    g = json.load(io.open(GRAPH, encoding="utf-8"))
    meta = {n["id"]: n for n in g["nodes"]}
    for fig in FIGURES:
        keep = [n for n in fig["nodes"] if n in meta]
        G = nx.Graph()
        for n in keep:
            G.add_node(n, type=meta[n]["type"])
        for e in g["edges"]:
            if e["subject"] in keep and e["object"] in keep:
                G.add_edge(e["subject"], e["object"])
        pend = [(e["subject"], e["object"]) for e in g.get("pending_edges", [])
                if e["subject"] in keep and e["object"] in keep
                and not G.has_edge(e["subject"], e["object"])]
        pos = nx.spring_layout(G, k=0.95, iterations=400, seed=7)
        fig_w, fig_h = (11.2, 7.6) if len(keep) > 18 else (10.4, 7.0)
        plt.figure(figsize=(fig_w, fig_h), dpi=300)
        for u, v in pend:
            plt.plot([pos[u][0], pos[v][0]], [pos[u][1], pos[v][1]],
                     color="#a98a5f", lw=1.0, alpha=0.6, ls=(0, (4, 4)), zorder=1)
        for u, v in G.edges():
            plt.plot([pos[u][0], pos[v][0]], [pos[u][1], pos[v][1]],
                     color="#8d867a", lw=0.9, alpha=0.55, zorder=1)
        deg = dict(G.degree())
        for n in G.nodes():
            r = 320 + 90 * deg[n]
            plt.scatter(*pos[n], s=r, color=COL[meta[n]["type"]], edgecolors="#fbfaf7",
                        linewidths=1.6, zorder=2)
            plt.text(pos[n][0], pos[n][1] + 0.052, short(meta[n]["title"]), fontsize=9.2,
                     ha="center", va="bottom", color="#2f2b26", zorder=3)
        types = sorted({meta[n]["type"] for n in G.nodes()})
        handles = [Line2D([0], [0], marker="o", color="none", markerfacecolor=COL[t],
                          markersize=9, label=ZH[t]) for t in types]
        plt.legend(handles=handles, loc="lower right", frameon=False, fontsize=9, ncol=2)
        plt.axis("off")
        plt.tight_layout()
        path = os.path.join(OUT, fig["name"] + ".png")
        plt.savefig(path, dpi=300, facecolor="#fbfaf7", bbox_inches="tight")
        plt.close()
        print("图已生成：%s（节点 %d，已放行边 %d，待判读边 %d）" % (
            os.path.relpath(path, ROOT), G.number_of_nodes(), G.number_of_edges(), len(pend)))


if __name__ == "__main__":
    main()
