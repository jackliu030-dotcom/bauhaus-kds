# -*- coding: utf-8 -*-
"""生成 03-knowledge/units/_index.json（派生，不手改）。"""
import io, os, json, collections
import kds_common as K


def main():
    tabs = K.evidence_tables()
    entries = []
    for c in K.cards():
        rels = K.relations_of(c["body"])
        entries.append(dict(
            ku_id=c["ku_id"], slug=c["slug"], type=c["fm"].get("type"),
            sub_type=c["fm"].get("sub_type"), role=c["fm"].get("role"),
            title=c["fm"].get("title"), name_en=c["fm"].get("name_en"),
            location=c["fm"].get("location"),
            sources=[s.get("doc_id") for s in (c["fm"].get("sources") or [])],
            evidence_status=c["fm"].get("evidence_status"),
            confidence=c["fm"].get("confidence"),
            evidence_rows=len(tabs.get(c["ku_id"], {}).get("rows", [])),
            relations=len(rels),
            relation_targets=sorted({r["target"] for r in rels}),
            path=os.path.relpath(c["path"], os.path.dirname(K.UNITS)).replace("\\", "/"),
        ))
    by_type = collections.Counter(e["type"] for e in entries)
    out = dict(generated="2026-12-03", total=len(entries),
               by_type=dict(sorted(by_type.items())),
               by_status=dict(collections.Counter(e["evidence_status"] for e in entries)),
               units=entries)
    path = os.path.join(K.UNITS, "_index.json")
    with io.open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print("索引 %d 条 → %s" % (len(entries), os.path.relpath(path, K.ROOT)))
    print("按类型：", dict(sorted(by_type.items())))
    print("按状态：", out["by_status"])


if __name__ == "__main__":
    main()
