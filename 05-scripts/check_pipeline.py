# -*- coding: utf-8 -*-
"""统一只读检查：格式 → 证据 → 判读覆盖 → 状态 → 派生一致性。退出码非零表示未通过。"""
import io, os, json, sys
import kds_common as K
import validate as V

def main():
    fails, warns = [], []

    # 1 格式与关系域值域
    rc = V.main()
    if rc:
        fails.append("validate.py 报出机械错误")

    reg = K.registry()
    tabs = K.evidence_tables()
    cl = K.claim_reviews()
    rv = K.reviews()
    rr = K.relation_reviews()
    cards = K.cards()

    # 2 判读覆盖
    all_ev = {r["evidence_id"] for t in tabs.values() for r in t["rows"]}
    no_review = all_ev - set(rv)
    if no_review:
        fails.append("未判读证据 %d 条" % len(no_review))
    dangling = set(rv) - all_ev
    if dangling:
        fails.append("判读引用不存在的证据 %d 条" % len(dangling))
    bad_outcome = [c for c, rec in cl.items() if rec.get("outcome") != "supported"]
    if bad_outcome:
        warns.append("负面判读 %d 条（partial/unsupported/unverifiable），不计为通过" % len(bad_outcome))

    # 3 状态一致
    diffs = []
    for c in cards:
        st, cf = K.derive_status(c["ku_id"], tabs.get(c["ku_id"], {}).get("rows", []), cl, reg)
        if (st, cf) != (c["fm"].get("evidence_status"), c["fm"].get("confidence")):
            diffs.append(c["ku_id"])
    if diffs:
        fails.append("派生状态未写回 %d 张卡" % len(diffs))

    # 4 关系门禁覆盖
    edges = set()
    preds = K.predicates()
    order = {p: i for i, p in enumerate(preds)}
    def canon(p):
        inv = preds[p]["inverse"]
        if inv == p:
            return p, False
        return (p, False) if order[p] < order[inv] else (inv, True)
    for c in cards:
        for r in K.relations_of(c["body"]):
            cp, fl = canon(r["predicate"])
            s, o = (r["target"], c["slug"]) if fl else (c["slug"], r["target"])
            if preds[cp]["inverse"] == cp:
                s, o = sorted([s, o])
            edges.add((cp, s, o))
    ungated = edges - set(rr)
    if ungated:
        fails.append("未过门禁的关系 %d 条" % len(ungated))
    pend = [k for k, v in rr.items() if v.get("verdict") != "supported"]
    if pend:
        warns.append("待判读关系 %d 条，不计入图谱正式边" % len(pend))

    # 5 派生文件一致性
    ipath = os.path.join(K.UNITS, "_index.json")
    if not os.path.exists(ipath):
        fails.append("缺 units/_index.json")
    else:
        idx = json.load(io.open(ipath, encoding="utf-8"))
        if idx["total"] != len(cards):
            fails.append("知识元索引过期：%d ≠ %d" % (idx["total"], len(cards)))
    rpath = os.path.join(K.ROOT, "03-knowledge", "relations.json")
    if not os.path.exists(rpath):
        fails.append("缺 relations.json")
    else:
        rel = json.load(io.open(rpath, encoding="utf-8"))
        if rel["total"] != len(edges):
            fails.append("图谱导出过期：%d ≠ %d" % (rel["total"], len(edges)))
    spath = os.path.join(K.STRUCT, "_index.json")
    if not os.path.exists(spath):
        fails.append("缺 structure/_index.json")

    # 6 来源行数核对
    sl = K.source_lines(reg)
    for sid, m in reg.items():
        n = len([l for l in sl[sid] if l.strip()])
        if m["text_end_line"] != len(sl[sid]):
            warns.append("来源 %s 登记末行 %d ≠ 实际 %d" % (sid, m["text_end_line"], len(sl[sid])))

    print("=== 机械检查汇总 ===")
    print("来源 %d 个；知识元 %d 个；证据行 %d 条；陈述判读 %d 条；关系边 %d 条（放行 %d / 待判读 %d）"
          % (len(reg), len(cards), len(all_ev), len(cl), len(edges),
             len(edges) - len(pend), len(pend)))
    if fails:
        for f in fails:
            print("  [FAIL]", f)
    if warns:
        for w in warns:
            print("  [WARN]", w)
    if not fails:
        print("机械检查通过（不含语义正确性）。")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
