# 质量门禁

| 命令 | 检查什么 |
|---|---|
| `check_pipeline.py` | 卡片元数据、证据 9 列、KU 对应、来源定位、状态、图谱与结构导出一致 |
| `check_pipeline.py --semantic` | 还要求每条陈述有核准的完整来源支持 |

**放行顺序**：来源 → 准入与建卡 → 证据 → 状态 → 关系与结构 → 回归。

## 机械检查项

1. 每张卡 `title/name_en/type/sources/created/updated` 齐全；
2. `type` ∈ 15 类，`sub_type` ∈ 受控表；
3. `sources[].doc_id` 存在于 `registry.yml`；
4. 证据表 9 列齐全，`source_id` 与卡一致，`source_span` 指向的行号在来源文件范围内；
5. 引文与该行原文逐字一致（去空白后比对）；
6. 关系谓词在 `predicates.yml` 内，domain/range 匹配，目标卡存在；
7. `evidence_status` 与 `status.py` 计算结果一致；
8. `_index.json`、`relations.json`、`graph.json`、`structure/_index.json` 与数据一致。

## 未完成时

格式错误修正后重跑；语义待核保留证据与异文，状态诚实降级；机械通过只报「机械通过」。
