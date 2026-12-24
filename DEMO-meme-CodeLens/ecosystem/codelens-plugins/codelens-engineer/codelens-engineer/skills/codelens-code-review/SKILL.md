---
name: codelens-code-review
description: 对本地项目源码做只读审查：规则检测硬编码敏感信息、SQL 注入、异常过宽与导入，按 goal 做相关性排序/过滤，并为每条结论绑定文件/行号/片段 sha256 证据并核验，输出 PASSED/FAILED 与是否降级为假设。
version: 1.0.0
tags:
  - code-review
  - evidence
  - security
  - static-analysis
  - stdlib-only
---

# SKILL：codelens-code-review（代码审查（证据绑定 + 独立核验））

## 用途
对本地项目源码执行**只读**代码审查，产出可核验的审查结论：每条 Finding 绑定证据对象（文件路径 + 行号区间 + 片段 sha256），由内置核验逻辑判定 `PASSED / FAILED`；核验失败自动降级为假设（`is_assumption=true`）。支持按 `goal` 计算相关性、排序，并在 goal 明确「只审查 X」时过滤无关项。

## 何时使用
- 审查本地 Python 项目或单个源码目录，快速定位硬编码敏感信息、SQL 注入、异常处理过宽、导入依赖；
- 需要用自然语言目标（goal）聚焦某一类问题，并对比同一份代码在不同 goal 下的结果差异；
- 需要每条结论可审计（带真实行号与片段指纹），而非只给一段总结；
- 演示证据核验拦截篡改：加 `--demo-tamper` 注入一条 `line=9999` 的结论，观察其被判 `FAILED / 行号越界` 并降级为假设。

不适用于：需要语义理解的重构、自动修复代码、修改任何文件。

## 输入
- `--root`（必填）：待审查项目目录；
- `--goal`：自然语言审查目标，如 `审查硬编码`、`只审查 SQL 注入`、`检查异常处理缺失`；
- `--no-bandit`：不调用 bandit（结果确定性更强，示例默认使用）；
- `--demo-tamper`：追加一条越界证据结论用于演示核验降级。

## 输出
标准输出为 JSON：

- `summary`：`goal`、`files_scanned`、`python_files_analyzed`、`total_findings`、`passed`、`assumptions`、`goal_relevant`、`applied_categories`、`only_scope_filter`、`bandit{available,status}`、`demo_tamper`、`data_source`；
- `findings[]`：`finding_id`、`title`、`description`、`severity`、`category`、`suggestion`、`file_path`、`line_start`、`line_end`、`snippet_text`、`snippet_hash`、`goal_relevant`、`matched_terms`、`evidence_status`、`evidence_reason`、`is_assumption`；
- `requirement_mappings[]`：`requirement`、`status`（`found / not_found / unknown`）、`evidence_file`、`evidence_line`、`note`。

## 用法

```bash
# 1) 按目标审查（硬编码结论置顶）
python scripts/code_review.py --root examples/sample-project --goal "审查硬编码" --no-bandit

# 2) 只审查 SQL 注入（过滤无关结论）
python scripts/code_review.py --root examples/sample-project --goal "只审查 SQL 注入" --no-bandit

# 3) 篡改证据拦截演示（新增一条 line=9999 结论，应判 FAILED / 行号越界）
python scripts/code_review.py --root examples/sample-project --goal "审查硬编码" --no-bandit --demo-tamper
```

预期：示例项目在 `--no-bandit` 下检出 5 条结论（均核验通过）；`只审查 SQL 注入` 仅保留 1 条；`--demo-tamper` 下新增结论 `evidence_status=FAILED`、`evidence_reason=行号越界`、`is_assumption=true`。对应期望输出见 `examples/expected_goal_hardcode.json`、`examples/expected_goal_sql_only.json`。

## 工作流程
1. 遍历项目文本文件（跳过 `.git`、`node_modules`、`__pycache__`、构建产物等目录，只读）；
2. 对 `.py` 文件按行执行规则检测：硬编码密钥/口令、SQL 字符串拼接或格式化、过宽异常捕获后 `pass`、导入语句记录；
3. 若未禁用且环境已安装 bandit，则执行真实静态扫描并合并告警；**未安装时输出 `bandit.status=tool_unavailable`，不伪造告警**；
4. 依据 goal 关键词匹配问题类别，计算每条结论的 `goal_relevant` / `matched_terms`；goal 含「只审查 / 仅审查 / 只看」且命中类别时过滤无关项；
5. 按「goal 相关优先 → severity 高优先 → 文件/行号稳定」排序；
6. 逐条核验证据：路径须在根目录内（拒绝越界与符号链接逃逸）、行号在有效范围、片段 sha256 与 `snippet_hash` 一致；
7. 输出 JSON；核验失败项置 `is_assumption=true`，不伪装为已验证结论。

## 限制与边界
- 规则分析仅覆盖 Python 文件；其他语言文件只参与文件计数（bandit 可覆盖更多语言）；
- 静态规则不理解语义，可能存在误报；结论需人工复核；
- 只读取文件，不修改任何源码，不联网、不调用外部模型；
- 证据核验只校验「路径 / 行号 / 指纹」三件事，不判断结论是否合理；
- bandit 未安装时不会伪造任何告警；`--no-bandit` 会明确标记 `bandit.status=disabled`。

## 来源说明
规则检测、goal 相关性、需求四态映射与证据核验逻辑移植自 CodeLens 后端 `adapters/workswarm_adapter.py` 的降级本地分析与 `verifier/evidence_verifier.py`，均为纯标准库实现；输出口径与 CodeLens 产品一致。
