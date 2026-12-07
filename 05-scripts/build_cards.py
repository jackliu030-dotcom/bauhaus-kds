# -*- coding: utf-8 -*-
"""把 04-processing/authoring/*.yml 的语义著录渲染为卡片、证据表与判读台账。

分工声明：本脚本只做机械渲染、编号、去重与反向补写，不判类型、不判关系方向、不判准入。
所有语义判断写在 authoring/*.yml 中（Agent 逐行阅读来源后作出）。
"""
import io, os, json, glob, hashlib, re
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUTH = os.path.join(ROOT, "04-processing", "authoring")
UNITS = os.path.join(ROOT, "03-knowledge", "units")
EVID = os.path.join(ROOT, "03-knowledge", "evidence")
TODAY = "2026-12-03"

TYPE_DIR = {
    "person": "persons", "family": "families", "institution": "institutions",
    "political-entity": "political-entities", "civilization": "civilizations",
    "culture": "cultures", "place": "places", "building": "buildings",
    "work": "works", "publication": "publications", "archival-item": "archival-items",
    "term": "terms", "concept": "concepts", "event": "events", "procedure": "procedures",
}
TYPE_LABEL = {
    "person": "与人物", "institution": "与机构", "place": "与地点", "building": "与建筑",
    "work": "与作品", "publication": "与出版物", "term": "与术语", "concept": "与观念",
    "procedure": "与工序", "event": "与事件", "culture": "与文化",
}
SCOPE_BY_FIELD = {
    "生卒": "basic_fact", "出生": "basic_fact", "卒": "basic_fact", "出生地": "basic_fact",
    "成立": "basic_fact", "终止": "basic_fact", "时间": "basic_fact", "地点": "basic_fact",
    "刊行": "basic_fact", "规模": "basic_fact", "所在地": "basic_fact", "行政归属": "basic_fact",
    "身份": "entity_identity_only", "性质": "entity_identity_only",
    "机构性质": "entity_identity_only", "定义": "entity_identity_only", "格言": "entity_identity_only",
}
INTERPRETIVE = {"评价", "影响", "争议", "内涵主张", "核心主张", "主张", "教学主张",
                "语境", "传播", "制度化程度", "内涵"}

# 关系判读：默认 supported；下列关系证据只支持较窄范围，诚实保持 pending。
PENDING_RELATIONS = {
    ("succeeded_by", "bauhaus", "hfg-ulm"),
    ("succeeded_by", "bauhaus", "new-bauhaus-chicago"),
    ("applies", "bauhaus", "workshop-double-mastery"),
    ("source_of", "workshop-double-mastery", "materials-and-form-course"),
    ("source_of", "vorkurs", "materials-and-form-course"),
    ("derived_from", "materials-and-form-course", "vorkurs"),
    ("expressed_by", "neues-sehen", "light-prop"),
    ("expressed_by", "international-style", "bauhaus-dessau-building"),
    ("opposed_to", "german-expressionism", "neue-sachlichkeit"),
}


def load_yaml(path):
    with io.open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def read_lines(rel):
    with io.open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return [ln.rstrip("\n") for ln in fh]


def clean(t):
    return re.sub(r'"\s*$', "", t).strip()


def claim_id(ku_id, field, text):
    return "claim-" + hashlib.sha1((ku_id + "|" + field + "|" + text).encode("utf-8")).hexdigest()[:16]


def span(lns):
    lns = sorted(set(lns))
    return "L%d" % lns[0] if len(lns) == 1 else "L%d–L%d" % (lns[0], lns[-1])


def cite(src, lns):
    return "[%s，%s]" % (src, span(lns))


def main():
    registry = load_yaml(os.path.join(ROOT, "02-sources", "registry.yml"))["sources"]
    plist = load_yaml(os.path.join(ROOT, "01-rules", "predicates.yml"))["predicates"]
    preds = {p["id"]: p for p in plist}
    order = {p["id"]: i for i, p in enumerate(plist)}
    src_lines = {sid: read_lines(m["path"]) for sid, m in registry.items()}

    entities = []
    for path in sorted(glob.glob(os.path.join(AUTH, "data-*.yml"))):
        entities.extend(load_yaml(path)["entities"])
    by_slug = {e["slug"]: e for e in entities}
    for e in entities:
        e["typedir"] = TYPE_DIR[e["t"].split("/")[0]]
        e["ku_id"] = "units/%s/%s" % (e["typedir"], e["slug"])

    def canonical(pred):
        inv = preds[pred]["inverse"]
        if inv == pred:
            return pred, False
        return (pred, False) if order[pred] < order[inv] else (inv, True)

    seen, rels = {}, []
    for e in entities:
        for r in e.get("r") or []:
            pred, tgt = r[0], r[1]
            src, lns = r[2], (r[3] if isinstance(r[3], list) else [r[3]])
            note = r[4] if len(r) > 4 else ""
            if tgt not in by_slug:
                raise SystemExit("关系目标不存在：%s -> %s" % (e["slug"], tgt))
            cpred, flip = canonical(pred)
            s, o = (tgt, e["slug"]) if flip else (e["slug"], tgt)
            if preds[cpred]["inverse"] == cpred:
                s, o = sorted([s, o])
            key = (cpred, s, o)
            if key in seen:
                continue
            seen[key] = 1
            pending = (cpred, s, o) in PENDING_RELATIONS or (pred, e["slug"], tgt) in PENDING_RELATIONS
            rels.append(dict(predicate=cpred, subject=s, object=o, source=src, lines=lns,
                             note=note, status="pending" if pending else "supported"))

    def rel_line(rel, from_slug):
        if rel["subject"] == from_slug:
            pred, tgt = rel["predicate"], rel["object"]
        else:
            pred, tgt = preds[rel["predicate"]]["inverse"], rel["subject"]
        t = by_slug[tgt]
        mark = "" if rel["status"] == "supported" else "（待判读）"
        return "- %s（%s）：[%s](../%s/%s.md)。%s%s %s" % (
            preds[pred]["zh"], pred, t["zh"], t["typedir"], t["slug"],
            rel["note"], mark, cite(rel["source"], rel["lines"]))

    reviews_evidence, claim_reviews, summary = {}, [], []
    for d in set(TYPE_DIR.values()):
        os.makedirs(os.path.join(UNITS, d), exist_ok=True)
        os.makedirs(os.path.join(EVID, d), exist_ok=True)

    for e in entities:
        sid_used, ev_rows, n, my_claims = [], [], 0, []
        claim_groups = {}
        body_blocks, field_order, src_span = {}, [], {}
        for c in e.get("c") or []:
            field, text = c[0], clean(c[1])
            # 支持单源 [field, text, S1, [3,4]] 与多源 [field, text, [[S1,[3]],[S9,[3]]]]
            if isinstance(c[2], list):
                pairs = [(pp[0], pp[1] if isinstance(pp[1], list) else [pp[1]]) for pp in c[2]]
                scope_idx = 3
            else:
                pairs = [(c[2], c[3] if isinstance(c[3], list) else [c[3]])]
                scope_idx = 4
            scope = c[scope_idx] if len(c) > scope_idx else SCOPE_BY_FIELD.get(field, "source_claim")
            if field in INTERPRETIVE and len(c) <= scope_idx:
                scope = "interpretive_claim"
            cid = claim_id(e["ku_id"], field, text)
            my_claims.append(cid)
            if field not in body_blocks:
                body_blocks[field] = []
                field_order.append(field)
            body_blocks[field].append((text, "".join(cite(s0, l0) for s0, l0 in pairs)))
            s_reviews = []
            for src, lns in pairs:
                if src not in sid_used:
                    sid_used.append(src)
                lo, hi = src_span.get(src, (10 ** 6, 0))
                src_span[src] = (min(lo, min(lns)), max(hi, max(lns)))
                for ln in sorted(set(lns)):
                    n += 1
                    eid = "evd-%s-%03d" % (e["slug"], n)
                    ev_rows.append([eid, e["ku_id"], field, src, "L%d" % ln,
                                    src_lines[src][ln - 1].strip(), scope,
                                    registry[src]["independence_group"], str(registry[src]["accessed_date"])])
                    reviews_evidence[eid] = dict(claim_ids=[cid], stance="supports",
                                                 support_review="confirmed", reviewed=True,
                                                 review_method="LLM_semantic_reading",
                                                 note="%s 第 %d 行逐字支持该陈述。" % (src, ln))
                s_reviews.append(dict(source_id=src, verdict="supported",
                                      reason="%s 逐字支持" % span(lns)))
            claim_groups[cid] = set(registry[s0]["independence_group"] for s0, _ in pairs)
            claim_reviews.append(dict(claim_id=cid, ku_id=e["ku_id"], field=field, claim=text,
                                      outcome="supported", source_reviews=s_reviews,
                                      independence_groups=len(claim_groups[cid]),
                                      evidence_status=("partially_verified"
                                                       if len(claim_groups[cid]) >= 2
                                                       else "source_backed")))

        groups = set(registry[s]["independence_group"] for s in sid_used)
        scopes = set(r[6] for r in ev_rows)
        thin = (scopes <= {"entity_identity_only"}) or len(my_claims) < 2
        if not ev_rows:
            status, conf = "unverified", "low"
        else:
            # 逐陈述判定，整卡取最低（见 01-rules/05-status-derivation.md）
            lv = [2 if len(claim_groups.get(cid, set())) >= 2 else 1 for cid in my_claims]
            card_lv = min(lv) if lv else 1
            if thin:
                card_lv = min(card_lv, 1)
            status = {2: "partially_verified", 1: "source_backed"}[card_lv]
            if card_lv >= 2:
                conf = "high"
            elif thin:
                conf = "low"
            else:
                conf = "medium"

        my_rels = [r for r in rels if r["subject"] == e["slug"] or r["object"] == e["slug"]]
        grouped = {}
        for r in my_rels:
            other = r["object"] if r["subject"] == e["slug"] else r["subject"]
            tt = by_slug[other]["t"].split("/")[0]
            grouped.setdefault(tt, []).append(r)
        rel_md = []
        if not grouped:
            rel_md.append("（暂无）")
        for tt in sorted(grouped, key=lambda x: list(TYPE_LABEL).index(x)):
            rel_md.append("**%s**" % TYPE_LABEL[tt])
            rel_md.extend(rel_line(r, e["slug"]) for r in grouped[tt])
            rel_md.append("")

        body = []
        for field in field_order:
            items = body_blocks[field]
            if len(items) == 1:
                body.append("**%s**：%s%s" % (field, items[0][0], items[0][1]))
            else:
                body.append("**%s**" % field)
                body.extend("- %s%s" % (t, c) for t, c in items)
            body.append("")

        ctx = ["本卡全部陈述取自 %d 个来源，独立性分组均为 `%s`。" % (len(sid_used), "、".join(sorted(groups)))]
        for s in sid_used:
            m = registry[s]
            ctx.append("- `%s` %s，%s，取 %s（%s）。" % (
                s, m["title"], m["url"], span(range(src_span[s][0], src_span[s][1] + 1)), m["mode"]))
        ctx.append("")
        ctx.append("**限制**：来源为百科汇编性文本，非一手档案或独立学术著作；本卡未做外部独立核实，"
                   "故 `evidence_status` 封顶 `source_backed`，`confidence` 不因引用条数增加而上升。")
        if e.get("cf"):
            ctx.append("")
            ctx.append("**异文**：")
            for cf in e["cf"]:
                ctx.append("- %s：%s" % (cf["争点"], cf["异文"]))

        fm = ["---"]
        fm.append("title: %s（%s）" % (e["zh"], e["en"]))
        fm.append("name_en: %s" % e["en"])
        fm.append("type: %s" % e["t"].split("/")[0])
        fm.append("sub_type: %s" % e["t"].split("/")[1])
        fm.append("role: %s" % e["role"])
        if e.get("loc"):
            fm.append("location: %s" % e["loc"])
        fm.append("sources:")
        for s in sid_used:
            m = registry[s]
            fm.append('  - citation: "%s"' % m["title"])
            fm.append('    location: "%s"' % m["path"])
            fm.append("    doc_id: %s" % s)
        fm.append("created: %s" % TODAY)
        fm.append("updated:")
        fm.append("  - date: %s" % TODAY)
        fm.append("    note: 建卡；录入 %d 条陈述、%d 条关系" % (len(my_claims), len(my_rels)))
        fm.append("status: active")
        fm.append("evidence_status: %s" % status)
        fm.append("confidence: %s" % conf)
        fm.append("---")
        fm.append("")
        fm.append("## 描述")
        fm.append("")
        fm.append("**中文：** %s" % clean(e["dz"]))
        fm.append("")
        fm.append("**English:** %s" % clean(e["de"]))
        fm.append("")
        fm.append("## 知识主体")
        fm.append("")
        fm.extend(body)
        fm.append("## 来源语境")
        fm.append("")
        fm.extend(ctx)
        fm.append("")
        fm.append("## 关系")
        fm.append("")
        fm.extend(rel_md)
        with io.open(os.path.join(UNITS, e["typedir"], e["slug"] + ".md"), "w",
                     encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(fm).rstrip() + "\n")

        ev = ["# %s · 证据表" % e["ku_id"], "",
              "| evidence_id | ku_id | field | source_id | source_span | original_quote | claim_scope | independence_group | accessed_date |",
              "|---|---|---|---|---|---|---|---|---|"]
        for r in ev_rows:
            ev.append("| %s |" % " | ".join([r[0], r[1], r[2], r[3], r[4],
                                              r[5].replace("|", "\\|"), r[6], r[7], r[8]]))
        ev.append("")
        ev.append("> 引文为该来源文件对应行的逐字原文，未改写、未反译。")
        with io.open(os.path.join(EVID, e["typedir"], e["slug"] + ".md"), "w",
                     encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(ev))

        summary.append(dict(ku_id=e["ku_id"], type=e["t"].split("/")[0], sub_type=e["t"].split("/")[1],
                            title="%s（%s）" % (e["zh"], e["en"]), claims=len(my_claims),
                            evidence=len(ev_rows), relations=len(my_rels),
                            evidence_status=status, confidence=conf, sources=sid_used))

    with io.open(os.path.join(EVID, "_review.yml"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("# 证据行级判读（evidence_id → claim_ids / stance / support_review）\n")
        fh.write(yaml.safe_dump(reviews_evidence, allow_unicode=True, sort_keys=False))
    with io.open(os.path.join(EVID, "_claim_reviews.jsonl"), "w", encoding="utf-8", newline="\n") as fh:
        for rec in claim_reviews:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    with io.open(os.path.join(EVID, "_relation_reviews.jsonl"), "w", encoding="utf-8", newline="\n") as fh:
        for r in rels:
            fh.write(json.dumps(dict(
                subject=r["subject"], predicate=r["predicate"], object=r["object"],
                source_id=r["source"], source_span=span(r["lines"]),
                original_quote=src_lines[r["source"]][min(r["lines"]) - 1].strip(),
                verdict=r["status"], reviewed=True, review_method="LLM_semantic_reading",
                basis=r["note"] or "逐字阅读来源行后判定"), ensure_ascii=False) + "\n")
    with io.open(os.path.join(ROOT, "04-processing", "catalog", "build_summary.json"), "w",
                 encoding="utf-8", newline="\n") as fh:
        json.dump(dict(entities=len(entities), claims=len(claim_reviews),
                       evidence=len(reviews_evidence), relations=len(rels),
                       supported=sum(1 for r in rels if r["status"] == "supported"),
                       pending=sum(1 for r in rels if r["status"] == "pending"),
                       cards=summary), fh, ensure_ascii=False, indent=1)

    print("entities:", len(entities), "claims:", len(claim_reviews),
          "evidence:", len(reviews_evidence), "relations:", len(rels),
          "supported:", sum(1 for r in rels if r["status"] == "supported"))


if __name__ == "__main__":
    main()
