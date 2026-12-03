# 证据模型

## 9 列证据表

```
| evidence_id | ku_id | field | source_id | source_span | original_quote | claim_scope | independence_group | accessed_date |
```

| 字段 | 要求 |
|---|---|
| `evidence_id` | 全局唯一，`evd-<slug>-<NNN>` |
| `source_id` | 精确等于卡 `sources[].doc_id` |
| `source_span` | 可回访粒度：本库为 `L<行号>`（一行一句） |
| `original_quote` | 外部网页按需摘引，逐字，不反译 |
| `claim_scope` | 五级之一 |
| `independence_group` | 独立性分组 |
| `accessed_date` | 外部来源必填 |

## claim_scope 五级

| 级别 | 能证明什么 |
|---|---|
| `entity_identity_only` | 只证明对象存在/身份 |
| `basic_fact` | 一个基本事实（生卒、地点、时间） |
| `bibliographic_fact` | 书目信息 |
| `source_claim` | 来源里这样说了 |
| `interpretive_claim` | 解释性主张 |

单源一律封顶 `source_backed`，不能越级。

## 独立性分组

| 分组 | 成员 |
|---|---|
| `wikimedia` | Wikipedia、Wikidata（互相派生，不算独立） |
| `book_<doc_id>` | 某本原书（同书不同章节同组） |
| `authority_record` | 权威规范档（GND、DBI、BnF） |
| `scholarly_independent` | 独立学术著作 |
| `archive_original` | 档案原件 |
| `independent_web` | 独立非学术网页 |

**同组不算独立第二来源**。本库 8 个来源全部属 `wikimedia`，因此任何陈述的独立分组数恒为 1。
