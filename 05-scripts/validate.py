# -*- coding: utf-8 -*-
"""卡片格式与关系域/值域校验。退出码非零表示存在机械错误。"""
import sys, os, re
import kds_common as K

TYPES = {"person", "family", "institution", "political-entity", "civilization", "culture",
         "place", "building", "work", "publication", "archival-item", "term", "concept",
         "event", "procedure"}
SUBTYPES = {
    "person": {"architect", "designer", "painter", "sculptor", "craftsperson", "educator",
               "theorist", "administrator", "patron", "industrialist"},
    "institution": {"school", "academy", "association", "museum", "publisher", "firm",
                    "foundation", "university", "research-institute", "other"},
    "place": {"city", "district", "site", "region"},
    "building": {"school-building", "factory", "house", "exhibition-building",
                 "apartment-block", "school-campus"},
    "work": {"furniture", "lighting", "textile", "painting", "graphic", "metalwork",
             "architectural-model"},
    "publication": {"book", "periodical", "series", "manifesto"},
    "term": {"pedagogical-term", "aesthetic-term", "technical-term", "institutional-term"},
    "concept": {"aesthetic-doctrine", "pedagogical-doctrine", "style-designation", "worldview"},
    "event": {"founding", "exhibition", "relocation", "closure", "appointment", "dismissal"},
    "procedure": {"teaching-procedure", "workshop-procedure", "production-procedure"},
    "culture": {"movement", "style-culture", "professional-culture"},
}
REQUIRED = ["title", "name_en", "type", "sources", "created", "updated"]
ROLES = {"subject", "actor", "context", "source_document"}


def main():
    errs, warns = [], []
    reg = K.registry()
    preds = K.predicates()
    sl = K.source_lines(reg)
    cards = K.cards()
    by_slug = {c["slug"]: c for c in cards}

    for c in cards:
        fm, where = c["fm"], c["ku_id"]
        for f in REQUIRED:
            if not fm.get(f):
                errs.append("%s 缺必填元数据 %s" % (where, f))
        if fm.get("type") not in TYPES:
            errs.append("%s type 非法：%s" % (where, fm.get("type")))
        st = SUBTYPES.get(fm.get("type") or "", set())
        if fm.get("sub_type") and fm["sub_type"] not in st:
            errs.append("%s sub_type 非法：%s" % (where, fm["sub_type"]))
        if fm.get("role") not in ROLES:
            errs.append("%s role 非法：%s" % (where, fm.get("role")))
        docs = [s.get("doc_id") for s in (fm.get("sources") or [])]
        for d in docs:
            if d not in reg:
                errs.append("%s 来源 %s 未登记" % (where, d))
        if fm.get("evidence_status") not in {"unverified", "source_backed",
                                             "partially_verified", "externally_verified"}:
            errs.append("%s evidence_status 非法：%s" % (where, fm.get("evidence_status")))
        if fm.get("confidence") not in {"low", "medium", "high"}:
            errs.append("%s confidence 非法：%s" % (where, fm.get("confidence")))

        # 关系：谓词受控 + domain/range
        for r in K.relations_of(c["body"]):
            p = preds.get(r["predicate"])
            if not p:
                errs.append("%s 谓词未受控：%s" % (where, r["predicate"]))
                continue
            tgt = by_slug.get(r["target"])
            if not tgt:
                errs.append("%s 关系目标卡不存在：%s" % (where, r["target"]))
                continue
            if tgt["fm"].get("type") not in p["range"]:
                errs.append("%s %s 的 range 不符：%s 为 %s" % (
                    where, r["predicate"], r["target"], tgt["fm"].get("type")))
            if fm.get("type") not in p["domain"]:
                errs.append("%s %s 的 domain 不符：%s 为 %s" % (
                    where, r["predicate"], c["slug"], fm.get("type")))
            if r["source"] not in sl:
                errs.append("%s 关系引用未知来源 %s" % (where, r["source"]))
            elif not (1 <= r["line"] <= len(sl[r["source"]])):
                errs.append("%s 关系行号越界 %s L%d" % (where, r["source"], r["line"]))

    # 证据表
    tabs = K.evidence_tables()
    for ku, tab in tabs.items():
        if tab["bad"]:
            for p, ln, n in tab["bad"]:
                errs.append("%s 证据行列数 %d ≠ 9：%s" % (ku, n, ln[:60]))
        card = by_slug.get(ku.split("/")[-1])
        docs = set(s.get("doc_id") for s in ((card or {}).get("fm", {}).get("sources") or []))
        for r in tab["rows"]:
            if r["ku_id"] != ku:
                errs.append("%s 证据行 ku_id 不符：%s" % (ku, r["ku_id"]))
            if r["source_id"] not in reg:
                errs.append("%s 证据引用未登记来源 %s" % (ku, r["source_id"]))
                continue
            if r["source_id"] not in docs:
                errs.append("%s 证据来源 %s 不在卡 sources 中" % (ku, r["source_id"]))
            if r["claim_scope"] not in {"entity_identity_only", "basic_fact", "bibliographic_fact",
                                        "source_claim", "interpretive_claim"}:
                errs.append("%s claim_scope 非法：%s" % (ku, r["claim_scope"]))
            if r["independence_group"] != reg[r["source_id"]]["independence_group"]:
                errs.append("%s 独立性分组与登记表不一致：%s" % (ku, r["source_id"]))
            m = re.match(r"L(\d+)$", r["source_span"] or "")
            if not m:
                errs.append("%s source_span 格式错：%s" % (ku, r["source_span"]))
                continue
            ln = int(m.group(1))
            lines = sl[r["source_id"]]
            if not (1 <= ln <= len(lines)):
                errs.append("%s 行号越界 %s L%d" % (ku, r["source_id"], ln))
                continue
            if lines[ln - 1].strip() != r["original_quote"].replace("\\|", "|").strip():
                errs.append("%s 引文与 %s L%d 原文不符" % (ku, r["source_id"], ln))

    print("卡片 %d 张；证据表 %d 份；机械错误 %d 项。" % (len(cards), len(tabs), len(errs)))
    for e in errs:
        print("  [E]", e)
    for w in warns:
        print("  [W]", w)
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
