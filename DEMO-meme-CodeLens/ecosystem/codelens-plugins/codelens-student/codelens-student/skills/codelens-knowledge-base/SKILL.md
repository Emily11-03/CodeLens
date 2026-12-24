---
name: codelens-knowledge-base
description: 在本地 JSON 文件中管理私有知识库文档（导入/检索/列表/删除），按关键词召回（标题命中 3 分、正文命中 2 分）并返回匹配片段，作为审查与专项任务的辅助证据来源。
version: 1.0.0
tags:
  - knowledge-base
  - retrieval
  - local
  - stdlib-only
---

# SKILL：codelens-knowledge-base（私有知识库管理）

## 用途
把团队规范、安全编码要求、审查清单等文档保存为本地私有知识库（JSON 文件），通过关键词召回相关文档与原文片段，作为代码审查、需求分析、风险预测等任务的**辅助上下文与证据来源**。

## 何时使用
- 需要把内部规范文档沉淀为可检索的本地知识；
- 在审查 / 设计 / 风险分析前，按关键词召回规范条目作为参考；
- 需要离线、零依赖的轻量知识库（无向量库、无网络）。

## 输入 / 命令
- `--store <path>`：知识库 JSON 文件路径（默认 `kb.json`）；
- `add --title ... (--content ... | --content-file ...) [--tags a,b]`：导入文档；
- `search --q <关键词>`：关键词检索；
- `list`：列出全部文档；
- `remove --doc-id <id>`：按编号删除。

## 输出（JSON）
- `add`：`ok`、`doc_id`、`title`、`tags`、`source_type`、`status`、`content_chars`；
- `search`：`q` 与 `results[]`（`doc_id`、`title`、`score`、`snippet`、`tags`、`source_type`）；
- `list`：`documents[]`、`total`；
- `remove`：`ok`、`removed`、`doc_id`。

## 用法

```bash
python scripts/kb_store.py --store kb.json add --title "安全编码规范" --content-file examples/docs/security-guide.md --tags "安全,规范"
python scripts/kb_store.py --store kb.json add --title "代码审查清单" --content-file examples/docs/review-checklist.md --tags "审查,证据"
python scripts/kb_store.py --store kb.json search --q "硬编码"
python scripts/kb_store.py --store kb.json list
```

`search --q "硬编码"` 期望输出见 `examples/expected_search.json`：命中「安全编码规范」，`score=2`（正文命中），并返回命中位置附近的片段。

## 检索口径
与 CodeLens `services/knowledge_service.py` 一致：标题包含关键词 +3 分，正文包含关键词 +2 分；片段取关键词前后各 30 字符上下文；按分数降序返回（同分保持导入顺序）；`status != ready` 的文档不参与检索。

## 限制与边界
- 本地明文 JSON 存储，不加密、不联网、不做多用户隔离；
- 字面关键词匹配，**无语义检索 / 向量召回**；同义词需自行在查询或文档中覆盖；
- 请勿导入真实密钥、口令、个人隐私或未脱敏客户数据；
- 为空内容或含二进制字节的内容将拒绝写入。

## 来源说明
检索评分与片段口径参考 CodeLens 后端 `services/knowledge_service.py`，本地 JSON 存储与命令行为为本 Skill 独立实现（纯标准库）。
