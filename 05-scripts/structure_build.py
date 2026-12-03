# -*- coding: utf-8 -*-
"""结构层：校验成员存在性，渲染 structure/*.md 并生成 _index.json。"""
import io, os, json
import kds_common as K

AUTH = os.path.join(K.ROOT, "04-processing", "authoring", "structure.yml")
LAYERS = [("topics", "Topic", "topics"), ("themes", "Theme", "themes"),
          ("dimensions", "Dimension", "dimensions"), ("domains", "Domain", "domains")]


def main():
    data = K.load_yaml(AUTH)
    cards = {c["slug"]: c for c in K.cards()}
    idx = {}
    errs = []

    for key, label, folder in LAYERS:
        outdir = os.path.join(K.STRUCT, folder)
        os.makedirs(outdir, exist_ok=True)
        items = []
        for it in data.get(key) or []:
            miss = [m for m in it["members"] if m not in cards and not any(
                m == x["slug"] for k2, _, _ in LAYERS for x in (data.get(k2) or []))]
            if miss:
                errs.append("%s/%s 成员不存在：%s" % (key, it["slug"], ", ".join(miss)))
            items.append(dict(slug=it["slug"], title=it["zh"], question=it["question"],
                              members=it["members"], finding=it["finding"],
                              path="%s/%s.md" % (folder, it["slug"])))
            lines = ["---", "layer: %s" % key, "slug: %s" % it["slug"],
                     "title: %s" % it["zh"], "members: %d" % len(it["members"]), "---", "",
                     "# %s · %s" % (label, it["zh"]), "",
                     "**研究问题**：%s" % it["question"], ""]
            if it.get("boundary"):
                lines += ["**边界**：%s" % it["boundary"], ""]
            lines += ["**成员**", ""]
            for m in it["members"]:
                if m in cards:
                    c = cards[m]
                    lines.append("- [%s](../%s/%s.md)（%s）" % (
                        c["fm"]["title"], c["typedir"], m, c["fm"]["type"]))
                else:
                    lines.append("- [%s](../%s.md)（上层节点）" % (m, m))
            lines += ["", "**发现**", "", it["finding"], ""]
            with io.open(os.path.join(outdir, it["slug"] + ".md"), "w",
                         encoding="utf-8", newline="\n") as fh:
                fh.write("\n".join(lines))
        idx[key] = items

    with io.open(os.path.join(K.STRUCT, "_index.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(dict(generated="2026-12-03",
                       counts={k: len(v) for k, v in idx.items()}, layers=idx),
                  fh, ensure_ascii=False, indent=1)

    print("结构索引：", {k: len(v) for k, v in idx.items()})
    for e in errs:
        print("  [E]", e)
    return 1 if errs else 0


if __name__ == "__main__":
    raise SystemExit(main())
