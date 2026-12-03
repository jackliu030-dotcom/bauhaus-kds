# 工作流

## 五个语义任务

| 任务 | 做什么 | 触发 |
|---|---|---|
| 阅读提炼 | 切分 → 逐段读 → 消歧 → 判角色/类型/准入 → 建卡或补卡 | 新来源 |
| 补足 | 从来源外补缺口，逐行阅读后写入，标 `origin: external` | 有缺口 |
| 验证 | 核对事实、裁决冲突 | 要核对/有冲突 |
| 发现 | KU → Topic → Theme → Dimension → Domain | 攒够 20 个新 KU |
| 呈现 | 查询、图谱、报告 | 按需 |

## 一次完整流程

```
1. 登记来源        02-sources/registry.yml
2. 转写检查        行号可定位、一句一行
3. 阅读提炼        建卡 / 补卡 / 分类账
4. 登记证据        证据表 9 列
5. 语义判读        _review.yml / _claim_reviews.jsonl
6. 状态派生        status.py（先报告，授权后 --fix）
7. 重建派生        index.py → graph.py → structure_build.py
8. 检查            check_pipeline.py
9. 知识发现        攒够 20 KU 后，Agent 触发
```

## 修改后必做

```bash
python 05-scripts/status.py
python 05-scripts/index.py
python 05-scripts/graph.py
python 05-scripts/structure_build.py
python 05-scripts/check_pipeline.py
```
