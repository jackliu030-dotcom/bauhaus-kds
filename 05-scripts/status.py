# -*- coding: utf-8 -*-
"""状态派生：逐陈述 → 字段 → 整卡取最低。默认只报告，--fix 回写。"""
import sys, io, os, re
import kds_common as K

FIX = "--fix" in sys.argv
CHECK = "--check" in sys.argv


def main():
    reg = K.registry()
    tabs = K.evidence_tables()
    cl = K.claim_reviews()
    diffs = []
    tally = {}
    for c in K.cards():
        tab = tabs.get(c["ku_id"])
        rows = tab["rows"] if tab else []
        st, conf = K.derive_status(c["ku_id"], rows, cl, reg)
        tally[st] = tally.get(st, 0) + 1
        cur_st = c["fm"].get("evidence_status")
        cur_cf = c["fm"].get("confidence")
        if cur_st != st or cur_cf != conf:
            diffs.append((c, st, conf, cur_st, cur_cf))
    print("卡片 %d 张；状态分布：%s" % (len(K.cards()), ", ".join("%s=%d" % kv for kv in sorted(tally.items()))))
    print("派生差异 %d 项。" % len(diffs))
    for c, st, conf, a, b in diffs:
        print("  [D] %s：%s/%s → %s/%s" % (c["ku_id"], a, b, st, conf))
        if FIX:
            with io.open(c["path"], encoding="utf-8") as fh:
                txt = fh.read()
            txt = re.sub(r"^evidence_status: .*$", "evidence_status: %s" % st, txt, count=1, flags=re.M)
            txt = re.sub(r"^confidence: .*$", "confidence: %s" % conf, txt, count=1, flags=re.M)
            with io.open(c["path"], "w", encoding="utf-8", newline="\n") as fh:
                fh.write(txt)
    if FIX:
        print("已回写。")
    if CHECK and diffs:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
