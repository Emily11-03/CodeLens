"""openJiuwen WorkSwarm 适配层（任务C + P1 专项任务扩展）。

设计原则（硬性约束）：
- 所有对 openJiuwen WorkSwarm 平台的调用全部收归本模块，业务层不直接写平台 API。
- 封装：WorkflowAgent 调用、自定义工具注册、任务下发、状态回调接收、工具调用结果接收。
- 配置化平台地址、token；预留降级开关 WORKSWARM_DEGRADE。
- 运行时绝不调用 CodeArts Agent 接口。

降级模式（WORKSWARM_DEGRADE=true）：
  不真正请求平台，返回结构合法的模拟结果，便于无平台环境跑通 Demo 闭环。
  代码审查任务构造指向真实文件的模拟结论，便于演示证据核验脚本拦截效果；
  P1 四类专项任务（笔记/提纲/纪要/风险）构造完整样例结果（含证据引用），
  由业务层落库并核验，前端可完整渲染。
"""
from __future__ import annotations

import json
import logging
import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

import httpx

from codelens.config import settings
from codelens.db.clock import utcnow
from codelens.models.enums import TaskType

logger = logging.getLogger(__name__)


# ===================== T2：真实本地分析规则与 goal 相关性 =====================
# goal 关键词 → 问题类别映射（用于对候选 Finding 计算相关性、排序与过滤）
_GOAL_CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "硬编码": ["硬编码", "密钥", "secret", "password", "passwd", "凭证", "credential",
              "token", "api key", "apikey", "access key", "敏感信息", "加密"],
    "SQL注入": ["sql", "注入", "injection", "查询拼接", "execute", "拼接查询", "参数化"],
    "异常处理": ["异常", "exception", "except", "try", "错误处理", "报错", "吞没"],
    "导入": ["导入", "import", "依赖", "imports", "模块引用"],
    "安全": ["安全", "security", "漏洞", "vulnerability", "风险", "隐患"],
}

# 硬编码敏感信息检测（变量名含敏感词 + 直接赋值字符串常量）
_HARDCODE_RE = re.compile(
    r"(?i)\b(password|passwd|pwd|secret|token|api[_-]?key|apikey|access[_-]?key|"
    r"secret[_-]?key|access[_-]?token)\b\s*[:=]\s*['\"][^'\"]{3,}['\"]"
)
# 导入语句
_IMPORT_RE = re.compile(r"^\s*(import\s+[\w.]|from\s+[\w.]+\s+import\s)")
# 过宽异常捕获
_BROAD_EXCEPT_RE = re.compile(r"^\s*except\s*(:\s*$|Exception\s*:\s*$)")

# severity 排序权重
_SEVERITY_WEIGHT = {"critical": 5, "high": 4, "medium": 3, "low": 2, "info": 1}


# ---------------- 适配层数据结构（与平台解耦的 DTO） ----------------
@dataclass
class SubtaskDTO:
    """子任务 DTO。"""
    id: str
    title: str
    description: str = ""
    status: str = "queued"
    order_index: int = 0


@dataclass
class ToolCallDTO:
    """工具调用结果 DTO。"""
    id: str
    subtask_id: str
    tool_name: str
    input_args: dict
    output_result: dict
    success: bool = True
    error_message: Optional[str] = None
    started_at: Optional[str] = None
    finished_at: Optional[str] = None


@dataclass
class FindingDTO:
    """Agent 返回的原始结论 DTO（尚未核验）。"""
    title: str
    description: str
    severity: str = "medium"
    category: str = ""           # 问题类别
    impact: str = ""             # 影响描述
    suggestion: str = ""         # 建议方向
    confidence: str = "medium"   # high/medium/low
    file_path: str = ""
    line_start: int = 1
    line_end: int = 1
    snippet_text: str = ""
    snippet_hash: str = ""  # 由采集端计算；空则后端补算
    # T2：goal 相关性（可选字段，便于排序与前端标注）
    goal_relevant: bool = False
    matched_terms: list[str] = field(default_factory=list)


@dataclass
class RequirementMappingDTO:
    """需求一致性四态条目（PPT第9页）。"""
    requirement: str       # 需求条目
    status: str            # found / conflict / not_found / unknown
    evidence_file: str = ""
    evidence_line: str = ""
    note: str = ""


@dataclass
class WorkSwarmResult:
    """一次任务下发后平台返回的聚合结果。

    special: P1 专项任务业务载荷（note/outline/meeting/risk + evidence_refs + knowledge_doc_refs）。
             代码审查任务为空 dict。
    """
    subtasks: list[SubtaskDTO] = field(default_factory=list)
    tool_calls: list[ToolCallDTO] = field(default_factory=list)
    findings: list[FindingDTO] = field(default_factory=list)
    requirement_mappings: list[RequirementMappingDTO] = field(default_factory=list)
    special: dict = field(default_factory=dict)
    raw: dict = field(default_factory=dict)


class WorkSwarmAdapter:
    """WorkSwarm 平台适配器。

    业务层只调用本类方法，不接触 httpx/平台 URL/token。
    """

    # P1 专项任务子任务工作流定义（4 类各一套）
    SPECIAL_WORKFLOWS: dict[str, list[tuple[str, str]]] = {
        TaskType.CODE_MIND_NOTE.value: [
            ("解析项目文件", "扫描项目源码结构与关键依赖"),
            ("检索私有知识库", "召回相关知识文档作为参考上下文"),
            ("生成代码流程笔记", "梳理代码执行流程与关键知识点"),
            ("证据核验", "校验引用代码位置与片段真实性"),
        ],
        TaskType.EXP_OUTLINE.value: [
            ("解析实验文档", "抽取课程实验/指导文档正文"),
            ("检索私有知识库", "召回相关规范文档补充上下文"),
            ("抽取知识点提纲", "生成结构化知识提纲与知识点清单"),
            ("证据核验", "校验提纲引用的代码位置真实性"),
        ],
        TaskType.MEETING_PARSE.value: [
            ("读取会议纪要", "解析会议纪要文本内容"),
            ("拆解业务需求", "把纪要拆解为可执行需求条目"),
            ("识别风险与待办", "识别潜在风险并生成 todo 清单"),
            ("证据核验", "校验引用代码位置真实性"),
        ],
        TaskType.RISK_PREDICT.value: [
            ("扫描项目代码", "静态扫描项目代码与依赖"),
            ("结合知识库评估", "结合私有知识库规范做风险评估"),
            ("输出风险条目", "按等级输出项目风险清单"),
            ("证据核验", "校验风险引用代码位置真实性"),
        ],
    }

    def __init__(
        self,
        base_url: str = settings.WORKSWARM_BASE_URL,
        token: str = settings.WORKSWARM_TOKEN,
        timeout: int = settings.WORKSWARM_TIMEOUT,
        degrade: bool = settings.WORKSWARM_DEGRADE,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.timeout = timeout
        self.degrade = degrade

    # ---------------- 自定义工具注册 ----------------
    def register_tools(self, tools: list[dict]) -> dict:
        """向 WorkSwarm 注册自定义工具（工具元信息列表）。

        tools: [{"name": "file_parser", "entry": "...", "schema": {...}}, ...]
        降级模式下返回模拟成功。
        """
        if self.degrade:
            logger.warning("[WorkSwarmAdapter] 降级模式：register_tools 返回模拟结果")
            return {"registered": [t["name"] for t in tools], "mode": "degrade"}
        return self._post("/tools/register", {"tools": tools})

    # ---------------- 任务下发（代码审查） ----------------
    def dispatch_task(self, task_id: str, project_root: str, goal: str) -> str:
        """下发代码审查任务给 WorkSwarm（WorkflowAgent 编排起点）。

        返回平台侧的 workflow_run_id。
        """
        payload = {"task_id": task_id, "project_root": project_root, "goal": goal}
        if self.degrade:
            logger.warning("[WorkSwarmAdapter] 降级模式：dispatch_task 返回模拟 run_id")
            return f"degrade-run-{task_id}"
        resp = self._post("/workflows/run", payload)
        return resp.get("run_id", "")

    # ---------------- 结果收集（代码审查） ----------------
    def collect_result(self, run_id: str, project_root: str, goal: str = "", demo_tamper: bool = False) -> WorkSwarmResult:
        """收集平台返回的子任务、工具调用、原始结论。

        降级模式下用真实本地工具（文件解析 / bandit 扫描）+ 文件内容规则生成结论，
        并依据 goal 做相关性排序/过滤；demo_tamper=True 时额外注入一条篡改证据用于演示。
        """
        if self.degrade:
            return self._degrade_result(run_id, project_root, goal=goal, demo_tamper=demo_tamper)
        resp = self._get(f"/workflows/runs/{run_id}/result")
        return self._parse_platform_result(resp, run_id)

    # ---------------- 任务下发（P1 专项任务） ----------------
    def dispatch_special_task(
        self,
        task_id: str,
        task_type: str,
        project_root: str,
        goal: str,
        docs_context: Optional[list[dict]] = None,
    ) -> str:
        """下发 P1 专项任务（笔记/提纲/纪要/风险）给 WorkSwarm。

        docs_context: 私有知识库召回的相关文档（作为 Agent 辅助上下文）。
        """
        payload = {
            "task_id": task_id,
            "task_type": str(task_type),
            "project_root": project_root,
            "goal": goal,
            "knowledge_context": docs_context or [],
        }
        if self.degrade:
            logger.warning("[WorkSwarmAdapter] 降级模式：dispatch_special_task(%s)", task_type)
            return f"degrade-{task_type}-{task_id}"
        resp = self._post("/workflows/run", payload)
        return resp.get("run_id", "")

    # ---------------- 结果收集（P1 专项任务） ----------------
    def collect_special_result(
        self,
        run_id: str,
        task_type: str,
        project_root: str,
        docs_context: Optional[list[dict]] = None,
    ) -> WorkSwarmResult:
        """收集 P1 专项任务结果。

        降级模式构造完整样例（含证据引用）；真实模式解析平台返回。
        """
        tt_key = str(task_type)
        if self.degrade:
            return self._degrade_special_result(run_id, tt_key, project_root, docs_context)
        resp = self._get(f"/workflows/runs/{run_id}/result")
        result = self._parse_platform_result(resp, run_id)
        result.special = resp.get("special", {}) or {}
        return result

    # ---------------- 状态回调接收 ----------------
    def receive_callback(self, payload: dict) -> dict:
        """接收 WorkSwarm 状态回调（HTTP webhook 由路由层转入）。

        本方法仅做格式校验与日志，实际落库由业务层处理。
        """
        logger.info("[WorkSwarmAdapter] 收到回调: %s", json.dumps(payload, ensure_ascii=False)[:500])
        return {"ack": "ok", "run_id": payload.get("run_id")}

    # ---------------- 内部 HTTP ----------------
    def _post(self, path: str, body: dict) -> dict:
        url = self.base_url + path
        headers = {"Authorization": f"Bearer {self.token}"} if self.token else {}
        with httpx.Client(timeout=self.timeout) as c:
            r = c.post(url, json=body, headers=headers)
            r.raise_for_status()
            return r.json()

    def _get(self, path: str) -> dict:
        url = self.base_url + path
        headers = {"Authorization": f"Bearer {self.token}"} if self.token else {}
        with httpx.Client(timeout=self.timeout) as c:
            r = c.get(url, headers=headers)
            r.raise_for_status()
            return r.json()

    # ---------------- 结果构造：代码审查（真实本地分析，T2） ----------------
    def _degrade_result(
        self, run_id: str, project_root: str, goal: str = "", demo_tamper: bool = False
    ) -> WorkSwarmResult:
        """降级模式（未接 openJiuwen 平台）下的真实本地分析。

        与旧实现的关键区别（T2）：
        - 真正调用 FileParserTool 解析上传项目、BanditScanTool 执行真实静态扫描；
          bandit 不可用时 tool_call 显式携带 tool_unavailable=True，绝不伪造告警。
        - 普通任务 Finding 全部来自文件内容规则 + 真实工具告警 + 文件解析，
          不再注入固定模板 Finding，也不再无条件写入 line=9999。
        - goal 参与相关性计算与排序/过滤：不同 goal 对同一份文件给出不同结果。
        - 篡改证据演示仅在 demo_tamper=True 时注入，且真实经 evidence_verifier 复核降级。
        """
        import hashlib
        from pathlib import Path

        from codelens.tools import BanditScanTool, FileParserTool

        # ---- 六角色子任务（流程编排结构，非审查结论） ----
        role_names = ["感知", "规划", "执行", "汇总", "核验", "交付"]
        subtasks = [
            SubtaskDTO(
                id=str(uuid.uuid4()), title=f"{name}阶段",
                description=f"主流程第{i + 1}步：{name}",
                status="succeeded", order_index=i,
            )
            for i, name in enumerate(role_names)
        ]

        # ---- 真实工具调用 1：文件解析 ----
        parser = FileParserTool()
        parse_result = parser.run(root=project_root, max_snippet_lines=5) if project_root else None
        tool_calls = [
            ToolCallDTO(
                id=str(uuid.uuid4()), subtask_id=subtasks[0].id,
                tool_name="file_parser",
                input_args={"root": project_root},
                output_result={
                    "mode": "local",
                    "total_files": parse_result.total_files if parse_result else 0,
                    "skipped": parse_result.skipped if parse_result else 0,
                    "files": (parse_result.files if parse_result else []),
                },
                success=True,
                started_at=utcnow().isoformat(), finished_at=utcnow().isoformat(),
            )
        ]

        # ---- 真实工具调用 2：bandit 静态扫描（不可用则显式 tool_unavailable） ----
        bandit_res = None
        if project_root:
            bandit_res = BanditScanTool().run(target=project_root)
        bandit_available = bool(bandit_res and bandit_res.available)
        if bandit_available:
            bandit_out = {
                "mode": "local",
                "tool_unavailable": False,
                "issues_count": bandit_res.issues_count,
                "parsed": bandit_res.parsed,
            }
        else:
            bandit_out = {
                "mode": "local",
                "tool_unavailable": True,
                "issues_count": 0,
                "parsed": {"results": []},
                "error": (bandit_res.error if bandit_res else "未提供项目目录，跳过静态扫描"),
            }
        tool_calls.append(ToolCallDTO(
            id=str(uuid.uuid4()), subtask_id=subtasks[2].id,
            tool_name="bandit_scan",
            input_args={"target": project_root},
            output_result=bandit_out,
            success=True,
            error_message=(None if bandit_available else bandit_out.get("error")),
            started_at=utcnow().isoformat(), finished_at=utcnow().isoformat(),
        ))

        # ---- 收集 Python 文件（供规则检测，真实读取全文） ----
        root = Path(project_root) if project_root else None
        py_files: list[str] = []
        if parse_result:
            py_files = [f["path"] for f in parse_result.files if f.get("ext") == ".py"]
        file_lines: dict[str, list[str]] = {}
        for rel in py_files:
            try:
                file_lines[rel] = (root / rel).read_text(
                    encoding="utf-8", errors="replace"
                ).splitlines(keepends=True)
            except OSError:
                continue

        # ---- 候选 Finding：文件内容规则检测 ----
        candidates: list[FindingDTO] = []
        for rel, lines in file_lines.items():
            candidates.extend(self._rule_findings(rel, lines))

        # ---- 候选 Finding：真实 bandit 告警 ----
        if bandit_available:
            candidates.extend(self._bandit_findings(bandit_res.parsed, root))

        # ---- goal 相关性打分 ----
        matched_cats, matched_terms = self._match_goal(goal)
        for f in candidates:
            terms: set[str] = set()
            if f.category in matched_cats:
                terms.add(f.category)
            text = f"{f.title} {f.description} {f.category}".lower()
            for kw in matched_terms:
                if kw.lower() in text:
                    terms.add(kw)
            f.matched_terms = sorted(terms)
            f.goal_relevant = bool(terms)

        # ---- goal 明确“只审查 X” → 过滤无关项 ----
        only_scope = any(k in (goal or "") for k in ("只审查", "仅审查", "只看", "只需要", "仅需"))
        if only_scope and matched_cats:
            candidates = [f for f in candidates if f.goal_relevant]

        # ---- 篡改证据演示（仅显式 demo_tamper 时注入，真实经核验降级） ----
        if demo_tamper and py_files:
            candidates.append(FindingDTO(
                title="异常处理缺失（证据篡改演示）",
                description="该结论的行号被故意篡改为越界值，核验脚本应驳回并降级为假设。",
                severity="medium", category="异常处理", impact="演示用：验证证据核验拦截能力",
                suggestion="补充 try/except 并记录日志。", confidence="low",
                file_path=py_files[0], line_start=9999, line_end=9999,
                snippet_text="", snippet_hash="tampered_for_demo",
            ))

        # ---- 排序：goal 相关优先 → severity 高优先 → 文件/行号稳定 ----
        candidates.sort(key=lambda f: (
            not f.goal_relevant,
            -_SEVERITY_WEIGHT.get(f.severity, 0),
            f.file_path, f.line_start,
        ))

        # ---- 需求映射四态（由 goal 审查点 + 命中结果推导） ----
        req_mappings = self._build_requirement_mappings(goal, candidates)

        return WorkSwarmResult(
            subtasks=subtasks, tool_calls=tool_calls, findings=candidates,
            requirement_mappings=req_mappings,
            raw={
                "mode": "local-analysis",
                "run_id": run_id,
                "goal": goal,
                "applied_categories": sorted(matched_cats),
                "bandit_available": bandit_available,
            },
        )

    # ---------------- T2 辅助：规则检测 / bandit 解析 / goal 匹配 / 需求映射 ----------------
    def _mk_finding(
        self, rel: str, line_no: int, line: str, title: str, category: str,
        description: str, severity: str, suggestion: str,
    ) -> FindingDTO:
        """基于真实文件行构造一条 Finding（snippet 与指纹均取自真实内容）。"""
        import hashlib

        return FindingDTO(
            title=title, description=description, severity=severity, category=category,
            impact="", suggestion=suggestion, confidence="medium",
            file_path=rel, line_start=line_no, line_end=line_no,
            snippet_text=line,
            snippet_hash=hashlib.sha256(line.encode("utf-8")).hexdigest(),
        )

    def _rule_findings(self, rel: str, lines: list[str]) -> list[FindingDTO]:
        """基于文件行内容做规则检测（硬编码密钥 / SQL 注入 / 异常过宽 / 导入）。"""
        out: list[FindingDTO] = []
        for idx, line in enumerate(lines, start=1):
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            low = line.lower()
            # 1) 硬编码敏感信息
            if _HARDCODE_RE.search(line):
                out.append(self._mk_finding(
                    rel, idx, line, "疑似硬编码敏感信息", "硬编码",
                    f"文件 {rel} 第 {idx} 行疑似硬编码密钥/口令常量，存在凭据泄露风险。",
                    "high", "将敏感值移至环境变量或密钥管理服务，避免硬编码入库。",
                ))
                continue
            # 2) SQL 注入（字符串拼接/格式化构造查询）
            sql_kw = any(k in low for k in ("select ", "insert ", "update ", "delete ", " where "))
            build_by_concat = (
                "+" in line or "%" in line or ".format(" in low
                or (("f\"" in line or "f'" in line) and "{" in line)
            )
            if (sql_kw and build_by_concat) or (
                ("execute(" in low or "executemany(" in low) and build_by_concat
            ):
                out.append(self._mk_finding(
                    rel, idx, line, "疑似 SQL 注入风险", "SQL注入",
                    f"文件 {rel} 第 {idx} 行疑似通过字符串拼接/格式化构造 SQL，存在注入风险。",
                    "high", "改用参数化查询（占位符 + 参数绑定），禁止拼接用户输入。",
                ))
                continue
            # 3) 过宽异常捕获且静默吞没
            if _BROAD_EXCEPT_RE.match(line):
                nxt = lines[idx].strip() if idx < len(lines) else ""
                if nxt == "pass" or stripped.endswith("pass"):
                    out.append(self._mk_finding(
                        rel, idx, line, "异常处理过宽且静默吞没", "异常处理",
                        f"文件 {rel} 第 {idx} 行捕获过宽异常并直接 pass，问题难以定位。",
                        "medium", "捕获具体异常类型并记录日志或向上抛出。",
                    ))
                continue
            # 4) 导入语句（info，便于依赖核对）
            if _IMPORT_RE.match(line):
                out.append(self._mk_finding(
                    rel, idx, line, "导入语句记录", "导入",
                    f"文件 {rel} 第 {idx} 行存在导入语句，可用于核对依赖与可见性。",
                    "info", "确认导入是否必要、是否引入未使用依赖。",
                ))
        return out

    def _bandit_findings(self, parsed: dict, root) -> list[FindingDTO]:
        """把 bandit 真实告警解析为 Finding；无对应真实片段则跳过（不伪造）。"""
        from pathlib import Path

        out: list[FindingDTO] = []
        sev_map = {"HIGH": "high", "MEDIUM": "medium", "LOW": "low"}
        for r in (parsed or {}).get("results", []):
            fn = r.get("filename") or ""
            rel = fn
            try:
                rel = str(Path(fn).resolve().relative_to(Path(root).resolve())).replace("\\", "/")
            except (ValueError, OSError):
                rel = fn.replace("\\", "/")
            line_no = int(r.get("line_number", 0) or 0)
            snippet = ""
            try:
                full = Path(root) / rel
                all_lines = full.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True)
                if 1 <= line_no <= len(all_lines):
                    snippet = all_lines[line_no - 1]
            except OSError:
                snippet = ""
            if not snippet:
                continue
            out.append(self._mk_finding(
                rel, line_no, snippet,
                f"静态扫描告警 {r.get('test_id', '')}".strip(),
                "安全",
                str(r.get("issue_text", "bandit 静态扫描命中的风险")),
                sev_map.get(str(r.get("issue_severity", "")).upper(), "medium"),
                "根据 bandit 告警类型修复对应问题。",
            ))
        return out

    def _match_goal(self, goal: str) -> tuple[set[str], set[str]]:
        """从 goal 文本匹配问题类别与关键词。"""
        goal_l = (goal or "").lower()
        cats: set[str] = set()
        terms: set[str] = set()
        for cat, kws in _GOAL_CATEGORY_KEYWORDS.items():
            for kw in kws:
                if kw.lower() in goal_l:
                    cats.add(cat)
                    terms.add(kw)
        return cats, terms

    def _build_requirement_mappings(
        self, goal: str, findings: list[FindingDTO]
    ) -> list[RequirementMappingDTO]:
        """由 goal 中的审查点推导需求映射四态（found/not_found/unknown）。"""
        maps: list[RequirementMappingDTO] = []
        raw_items = re.split(r"[、,，;；]|以及|和|及", goal or "")
        points: list[str] = []
        for it in raw_items:
            p = re.sub(
                r"^(只审查|仅审查|只看|审查|检查|查看|看看|帮我|请|看一下)+", "", it.strip()
            ).strip()
            if p:
                points.append(p)
        for p in points[:5]:
            hit = next(
                (f for f in findings if p.lower() in f"{f.title}{f.description}{f.category}".lower()),
                None,
            )
            if hit:
                maps.append(RequirementMappingDTO(
                    requirement=p, status="found",
                    evidence_file=hit.file_path, evidence_line=str(hit.line_start),
                    note="本次分析命中相关结论",
                ))
            else:
                maps.append(RequirementMappingDTO(
                    requirement=p, status="not_found",
                    note="本次分析范围内未命中对应实现",
                ))
        maps.append(RequirementMappingDTO(
            requirement="（审查目标未明确的需求项）", status="unknown",
            note="材料不足，无法判断",
        ))
        return maps

    # ---------------- 降级结果构造：P1 专项任务 ----------------
    def _degrade_special_result(
        self,
        run_id: str,
        task_type: str,
        project_root: str,
        docs_context: Optional[list[dict]],
    ) -> WorkSwarmResult:
        """降级模式：为 4 类专项任务构造完整样例结果（含证据引用）。

        证据引用指向真实上传文件，构造 1 条合法 + 1 条越界篡改，供业务层核验演示。
        """
        import hashlib
        from pathlib import Path

        docs_context = docs_context or []

        # ---- 子任务工作流 ----
        steps = self.SPECIAL_WORKFLOWS.get(task_type, self.SPECIAL_WORKFLOWS[TaskType.CODE_MIND_NOTE.value])
        subtasks = [
            SubtaskDTO(id=str(uuid.uuid4()), title=title, description=desc,
                       status="succeeded", order_index=i)
            for i, (title, desc) in enumerate(steps)
        ]

        now = utcnow().isoformat()
        tool_calls = [
            ToolCallDTO(
                id=str(uuid.uuid4()), subtask_id=subtasks[0].id,
                tool_name="file_parser",
                input_args={"root": project_root},
                output_result={"mode": "degrade", "parsed": True},
                success=True, started_at=now, finished_at=now,
            ),
            ToolCallDTO(
                id=str(uuid.uuid4()), subtask_id=subtasks[1].id,
                tool_name="knowledge_retriever",
                input_args={"docs": len(docs_context)},
                output_result={"mode": "degrade", "recalled": len(docs_context)},
                success=True, started_at=now, finished_at=now,
            ),
        ]

        # ---- 证据引用：真实文件合法行 + 越界演示 ----
        evidence_refs: list[dict] = []
        sample_files = []
        if project_root:
            for p in Path(project_root).rglob("*"):
                if p.suffix.lower() in (".py", ".js", ".ts", ".java", ".go", ".md", ".txt"):
                    try:
                        lines = p.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True)
                        if lines:
                            rel = str(p.relative_to(project_root)).replace("\\", "/")
                            sample_files.append((rel, lines))
                            if len(sample_files) >= 2:
                                break
                    except OSError:
                        continue

        if sample_files:
            rel, lines = sample_files[0]
            snippet = lines[0]
            h = hashlib.sha256(snippet.encode("utf-8")).hexdigest()
            evidence_refs.append({
                "file_path": rel, "line_start": 1, "line_end": 1,
                "snippet_text": snippet, "snippet_hash": h,
                "purpose": "合法引用（核验应通过）", "ref_index": 0,
            })
            evidence_refs.append({
                "file_path": rel, "line_start": 9999, "line_end": 9999,
                "snippet_text": "", "snippet_hash": "tampered_for_demo",
                "purpose": "演示越界引用（核验应驳回→待确认）", "ref_index": 1,
            })

        doc_refs = [d.get("doc_id") for d in docs_context if d.get("doc_id")]
        special: dict = {
            "task_type": task_type,
            "evidence_refs": evidence_refs,
            "knowledge_doc_refs": doc_refs,
            "knowledge_context": docs_context,
        }

        main_file = sample_files[0][0] if sample_files else "（未检测到源码文件）"

        # ---- 按任务类型填充业务载荷 ----
        if task_type == TaskType.CODE_MIND_NOTE.value:
            special["note"] = {
                "content": (
                    f"# 代码思维流程笔记\n\n"
                    f"本笔记基于项目文件 `{main_file}` 的静态解析生成，梳理代码执行流程与关键知识点：\n\n"
                    f"1. 项目以 `{main_file}` 为入口之一，首先完成依赖导入与环境初始化。\n"
                    f"2. 主流程按“输入解析 → 业务处理 → 结果输出”组织，核心逻辑集中在主模块。\n"
                    f"3. 建议重点关注异常处理与敏感配置管理（详见下方证据引用）。\n"
                ),
                "outline": [
                    "1. 项目结构概览",
                    "2. 关键文件与入口",
                    "3. 执行流程梳理",
                    "4. 知识点小结与学习建议",
                ],
            }
        elif task_type == TaskType.EXP_OUTLINE.value:
            special["outline"] = {
                "outline_content": (
                    f"# 实验知识提纲\n\n依据实验文档与项目文件 `{main_file}` 生成：\n\n"
                    f"一、实验目标与背景\n二、环境与依赖准备\n三、核心实验步骤\n四、结果验证与证据核验\n五、思考题与拓展"
                ),
                "knowledge_points": [
                    {"point": "文件解析与文本片段指纹计算", "ref_index": 0},
                    {"point": "证据核验脚本拦截越界行号（演示）", "ref_index": 1},
                    {"point": "知识提纲生成流程", "ref_index": None},
                ],
            }
        elif task_type == TaskType.MEETING_PARSE.value:
            special["meeting"] = {
                "requirements": [
                    {"item": "实现用户鉴权与权限校验", "status": "已明确", "ref_index": 0},
                    {"item": "补充接口输入参数校验", "status": "待细化", "ref_index": None},
                ],
                "todos": [
                    {"item": "梳理鉴权模块接口清单", "owner": "后端"},
                    {"item": "补充单元测试与联调", "owner": "测试"},
                ],
                "risks": [
                    {"item": "疑似硬编码敏感信息", "level": "high", "ref_index": 0},
                    {"item": "异常处理缺失（引用越界演示待确认）", "level": "medium", "ref_index": 1},
                ],
            }
        elif task_type == TaskType.RISK_PREDICT.value:
            special["risk"] = {
                "risk_level": "high",
                "risks": [
                    {"title": "硬编码敏感信息风险", "level": "high",
                     "description": f"文件 `{main_file}` 疑似包含硬编码常量，存在密钥泄露风险",
                     "ref_index": 0},
                    {"title": "异常处理缺失（示例引用越界）", "level": "medium",
                     "description": "关键路径缺少异常处理，异常可能被吞没；该条引用被篡改，需人工确认",
                     "ref_index": 1},
                ],
            }

        return WorkSwarmResult(
            subtasks=subtasks, tool_calls=tool_calls,
            special=special, raw={"mode": "degrade", "run_id": run_id, "task_type": task_type},
        )

    @staticmethod
    def _parse_platform_result(resp: dict, run_id: str) -> WorkSwarmResult:
        """把平台返回解析为 DTO（结构以平台实际为准，此处做容错映射）。"""
        subtasks = [
            SubtaskDTO(
                id=s.get("id", str(uuid.uuid4())),
                title=s.get("title", ""),
                description=s.get("description", ""),
                status=s.get("status", "queued"),
                order_index=i,
            )
            for i, s in enumerate(resp.get("subtasks", []))
        ]
        tool_calls = [
            ToolCallDTO(
                id=t.get("id", str(uuid.uuid4())),
                subtask_id=t.get("subtask_id", ""),
                tool_name=t.get("tool_name", ""),
                input_args=t.get("input_args", {}),
                output_result=t.get("output_result", {}),
                success=t.get("success", True),
                error_message=t.get("error_message"),
            )
            for t in resp.get("tool_calls", [])
        ]
        findings = [
            FindingDTO(
                title=f.get("title", ""),
                description=f.get("description", ""),
                severity=f.get("severity", "medium"),
                file_path=f.get("file_path", ""),
                line_start=int(f.get("line_start", 1)),
                line_end=int(f.get("line_end", 1)),
                snippet_text=f.get("snippet_text", ""),
                snippet_hash=f.get("snippet_hash", ""),
            )
            for f in resp.get("findings", [])
        ]
        return WorkSwarmResult(subtasks=subtasks, tool_calls=tool_calls,
                               findings=findings, raw=resp)


# 默认单例（业务层使用）
workswarm_adapter = WorkSwarmAdapter()