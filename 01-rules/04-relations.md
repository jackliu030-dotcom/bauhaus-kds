# 关系与谓词

44 个正向谓词见 `predicates.yml`。**未列入的谓词不得使用**。

## 强制 domain/range

`member_of` 只允许 person → institution；`taught_at` 只允许 person → institution；`created` 只允许 person → work。
不符的关系不建，进候选关系池。

## 禁止泛关联

`related_to`、`associated_with` 一律禁止。

## 关系区写法

```markdown
## 关系

**与人物**
- 师承：[约翰内斯·伊顿](../persons/johannes-itten.md)。1919–1922 年受其预备课程训练。[S5，L12]

**与机构**
- 任教于：[包豪斯](../institutions/bauhaus.md)。1922 年起为教员。[S5，L5]
```

规则：每条一行、谓词受控、链接指向对方卡、双向都写、机器去重存一条边。

## 关系门禁

正式边必须经 `03-knowledge/evidence/_relation_reviews.jsonl` 显式判读放行：
`verdict: supported` + `reviewed: true` + 方法/依据/理由；证据不足保持 `pending`。
