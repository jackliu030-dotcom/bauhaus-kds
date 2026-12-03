# 状态派生

```
逐陈述 claim → 证据 → 字段状态 → 整卡取最低
```

| 条件 | evidence_status |
|---|---|
| 缺证据／支持待核／仅模型推断 | `unverified` |
| 有可回访来源，支持关系已显式核准，无独立印证 | `source_backed` |
| 同一陈述有 ≥2 个独立分组支持，无未决冲突 | `partially_verified` |
| 完整独立核实 | `externally_verified`（仅人工，脚本不自动赋值） |

**confidence**：有缺口 → `low`；全有支持但仍有单源 → `medium`；全部独立印证且无冲突 → `high`。

**书目型字段**（研究文献、评价）整体不参与核验与状态派生。

## 本库的现实约束

8 个来源同属 `wikimedia` 一个独立性分组，故：
- 任何陈述的独立支持数 ≤ 1 → 不可能出现 `partially_verified`；
- 全库状态上限为 `source_backed`；
- `externally_verified` 保持 0，未做外部核实即不赋值。

这不是缺陷，是诚实降级。脚本 `status.py` 按上表计算，不因来源数量机械推导。
