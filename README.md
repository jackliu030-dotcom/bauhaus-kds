# KDS · 包豪斯与德国现代设计教育专题知识库

人文社科知识蒸馏系统（Knowledge Distillation System）在「包豪斯与德国现代设计教育」专题上的一次完整落地。
本仓库是《设计史论知识库建设报告》（任务一）的可复核底层：报告中的每一个数字都可以在本仓库里数出来。

## 一句话

把 8 个来源读成 83 张可追溯的知识卡，卡与卡之间连 125 条关系，关系再聚成 6 个 Topic、3 个 Theme、2 个 Dimension、1 个 Domain。

## 规模

| 项 | 数量 |
|---|---:|
| 来源 | 8 |
| 知识元（KU） | 83 |
| 陈述 | 226 |
| 证据行 | 291 |
| 关系边（去重后） | 125 |
| 其中已放行 / 待判读 | 117 / 8 |
| Topic / Theme / Dimension / Domain | 6 / 3 / 2 / 1 |

类型分布：人物 32、机构 8、地点 8、事件 7、出版物 6、观念 5、术语 4、建筑 4、作品 3、工序 3、文化 3。

## 一条铁律

**Agent 做语义，脚本做机械。** 脚本不判类型、不判关系方向、不判知识结构。
所有语义判断写在 `04-processing/authoring/*.yml`（Agent 逐行读来源后作出），`05-scripts/build_cards.py` 只负责渲染、编号、去重与反向补写。

## 目录

```
KDS/
├── 01-rules/          规则契约：15 类、子类、角色、准入四问、14 项元数据、证据模型、谓词表
├── 02-sources/        来源原文（逐句一行）+ registry.yml 登记表
├── 03-knowledge/
│   ├── units/         83 张知识卡，按类型分目录；_index.json 为派生索引
│   ├── evidence/      83 份证据表（9 列）+ 三套判读台账
│   ├── structure/     6 Topic / 3 Theme / 2 Dimension / 1 Domain
│   ├── relations.json 关系导出（派生）
│   ├── graph.json     图谱数据（派生）
│   └── graph.html     交互式图谱（派生）
├── 04-processing/     分类账、mention 表、候选关系池、批次报告、语义著录源文件
├── 05-scripts/        校验、派生、渲染脚本
└── 06-ui-preview/     子图 PNG（报告插图源）
```

## 复现

```bash
pip install pyyaml networkx matplotlib

python 05-scripts/build_cards.py        # 语义著录 → 卡片 + 证据表 + 判读台账
python 05-scripts/validate.py           # 格式、谓词 domain/range、引文逐字核对
python 05-scripts/status.py             # 状态派生（先报告）
python 05-scripts/status.py --fix       # 授权后回写
python 05-scripts/index.py              # 知识元索引
python 05-scripts/graph.py              # 关系规范化 + 图谱
python 05-scripts/structure_build.py    # 结构索引
python 05-scripts/check_pipeline.py     # 统一只读检查
python 05-scripts/render_subgraphs.py   # 报告插图
```

预期输出：`机械错误 0 项`、`派生差异 0 项`、`机械检查通过（不含语义正确性）`。

## 状态为什么全是 source_backed

8 个来源全部属 `wikimedia` 一个独立性分组（Wikipedia 各条目互相派生，不算独立第二来源）。
按 `01-rules/05-status-derivation.md`，任何陈述的独立支持数恒为 1，因此：

- `partially_verified` 在结构上不可达；
- 全库状态上限为 `source_backed`；
- `externally_verified` 保持 0——没做外部核实，就不赋值。

这不是没做到，是**诚实降级**。要突破这一层，必须引入 `scholarly_independent` 或 `archive_original` 分组的来源。

## 已知缺口

- 8 条关系保持 `pending`，未计入图谱正式边（见 `03-knowledge/evidence/_relation_reviews.jsonl`）。
- 1 个知识元（特拉维夫）零关系边，记入 `04-processing/pools/relation-candidates.yml`。
- 1 个对象 `pending`（露西娅·莫霍利）、2 个 `reject`（奥托·巴特宁、赫伯特·里德），见 `04-processing/catalog/admission-log.yml`。
- 来源为**按需摘引**而非全文转写，故未做全文覆盖检查。

## 许可与来源

来源为 English Wikipedia 对应条目，2026-12-03 访问，按 CC BY-SA 使用；引文逐字保存在 `02-sources/`。
