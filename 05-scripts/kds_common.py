# -*- coding: utf-8 -*-
"""KDS 公共解析层：读卡、读证据表、读规则。只做解析，不做判断。"""
import io, os, re, json, glob
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UNITS = os.path.join(ROOT, "03-knowledge", "units")
EVID = os.path.join(ROOT, "03-knowledge", "evidence")
STRUCT = os.path.join(ROOT, "03-knowledge", "structure")

REL_RE = re.compile(
    r"^- .+?（(?P<pred>[a-z_]+)）：\[(?P<title>.+?)\]\(\.\./(?P<dir>[a-z-]+)/(?P<slug>[a-z0-9-]+)\.md\)。"
    r"(?P<note>.*?)(?P<mark>（待判读）)?\s*\[(?P<src>S\d+)，L(?P<line>\d+)(?:–L(?P<line2>\d+))?\]\s*$")

EV_COLS = ["evidence_id", "ku_id", "field", "source_id", "source_span",
           "original_quote", "claim_scope", "independence_group", "accessed_date"]


def load_yaml(path):
    with io.open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def registry():
    return load_yaml(os.path.join(ROOT, "02-sources", "registry.yml"))["sources"]


def predicates():
    return {p["id"]: p for p in load_yaml(os.path.join(ROOT, "01-rules", "predicates.yml"))["predicates"]}


def source_lines(reg=None):
    reg = reg or registry()
    out = {}
    for sid, m in reg.items():
        with io.open(os.path.join(ROOT, m["path"]), encoding="utf-8") as fh:
            out[sid] = [ln.rstrip("\n") for ln in fh]
    return out


def split_front(text):
    if not text.startswith("---"):
        return {}, text
    _, fm, body = text.split("---", 2)
    return yaml.safe_load(fm) or {}, body


def cards():
    out = []
    for path in sorted(glob.glob(os.path.join(UNITS, "*", "*.md"))):
        with io.open(path, encoding="utf-8") as fh:
            fm, body = split_front(fh.read())
        typedir = os.path.basename(os.path.dirname(path))
        slug = os.path.splitext(os.path.basename(path))[0]
        out.append(dict(path=path, typedir=typedir, slug=slug, fm=fm, body=body,
                        ku_id="units/%s/%s" % (typedir, slug)))
    return out


def relations_of(body):
    """解析卡末「## 关系」区，返回边列表。"""
    if "## 关系" not in body:
        return []
    seg = body.split("## 关系", 1)[1]
    out = []
    for ln in seg.splitlines():
        m = REL_RE.match(ln.strip())
        if m:
            out.append(dict(predicate=m.group("pred"), target=m.group("slug"),
                            target_dir=m.group("dir"), note=m.group("note").strip(),
                            pending=bool(m.group("mark")),
                            source=m.group("src"), line=int(m.group("line"))))
    return out


def evidence_tables():
    """返回 {ku_id: [row dict, ...]}，并附带原始行。"""
    out = {}
    for path in sorted(glob.glob(os.path.join(EVID, "*", "*.md"))):
        with io.open(path, encoding="utf-8") as fh:
            lines = [l.rstrip("\n") for l in fh]
        rows, header, bad = [], None, []
        for ln in lines:
            if ln.startswith("| evidence_id"):
                header = [c.strip() for c in ln.strip("|").split("|")]
                continue
            if header and ln.startswith("|") and not set(ln) <= set("|-: "):
                cells = [c.strip() for c in ln.strip().strip("|").split("|")]
                if len(cells) != len(EV_COLS):
                    bad.append((path, ln, len(cells)))
                    continue
                rows.append(dict(zip(EV_COLS, cells)))
        typedir = os.path.basename(os.path.dirname(path))
        slug = os.path.splitext(os.path.basename(path))[0]
        out["units/%s/%s" % (typedir, slug)] = dict(path=path, rows=rows, bad=bad)
    return out


def reviews():
    path = os.path.join(EVID, "_review.yml")
    if not os.path.exists(path):
        return {}
    return load_yaml(path) or {}


def claim_reviews():
    path = os.path.join(EVID, "_claim_reviews.jsonl")
    out = {}
    if not os.path.exists(path):
        return out
    with io.open(path, encoding="utf-8") as fh:
        for ln in fh:
            if ln.strip():
                rec = json.loads(ln)
                out[rec["claim_id"]] = rec
    return out


def relation_reviews():
    path = os.path.join(EVID, "_relation_reviews.jsonl")
    out = {}
    if not os.path.exists(path):
        return out
    with io.open(path, encoding="utf-8") as fh:
        for ln in fh:
            if ln.strip():
                rec = json.loads(ln)
                out[(rec["predicate"], rec["subject"], rec["object"])] = rec
    return out


def derive_status(ku_id, rows, cl_reviews, reg):
    """按 01-rules/05-status-derivation.md 计算。"""
    if not rows:
        return "unverified", "low"
    cids, groups, scopes = [], set(), set()
    for r in rows:
        scopes.add(r["claim_scope"])
        groups.add(reg[r["source_id"]]["independence_group"])
    rv = reviews()
    for r in rows:
        cids.extend((rv.get(r["evidence_id"]) or {}).get("claim_ids") or [])
    cids = sorted(set(cids))
    if not cids:
        return "unverified", "low"
    outcomes = [cl_reviews.get(c, {}).get("outcome") for c in cids]
    if any(o != "supported" for o in outcomes):
        return "unverified", "low"
    # 逐陈述判定：某条陈述有 ≥2 个独立分组支持才升级；整卡取最低
    rv = reviews()
    per_claim = {}
    for r in rows:
        for cid in (rv.get(r["evidence_id"]) or {}).get("claim_ids") or []:
            per_claim.setdefault(cid, set()).add(reg[r["source_id"]]["independence_group"])
    lv = [2 if len(g) >= 2 else 1 for g in per_claim.values()] or [1]
    thin = scopes <= {"entity_identity_only"} or len(cids) < 2
    card_lv = min(min(lv), 1 if thin else 2)
    if card_lv >= 2:
        return "partially_verified", "high"
    return "source_backed", ("low" if thin else "medium")
