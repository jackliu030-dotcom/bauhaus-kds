# 元数据 14 项（全局统一）

| # | 字段 | 必填 | 说明 |
|---|---|---|---|
| 1 | 标题 `title` | 是 | `中文名（English name）` |
| 2 | 英文名 `name_en` | 是 | |
| 3 | 类型 `type` | 是 | 15 类之一 |
| 4 | 来源 `sources` | 是 | 每条含 `citation`、`location`、`doc_id` |
| 5 | 创建 `created` | 是 | |
| 6 | 更新 `updated` | 是 | 每次实质更新一行：日期 + 摘要 |
| 7 | 别名 `aliases` | 否 | 显示名之外的一切名称形式 |
| 8 | 子类 `sub_type` | 否 | 受控子类 |
| 9 | 状态 `status` | 否 | `active / superseded` |
| 10 | 争议 `conflicts` | 否 | 异文与各自依据 |
| 11 | 证据状态 `evidence_status` | **派生** | 不手填 |
| 12 | 置信度 `confidence` | **派生** | 不手填 |
| 13 | 外部链接 `links` | 否 | Wikidata／Wikipedia／权威库 |
| 14 | 所在地 `location` | 否 | 粗粒度所在地 |

**硬规则**：任何类型不得新增元数据字段；类型专有信息写内容。
