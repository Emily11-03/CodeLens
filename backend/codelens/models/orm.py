"""ORM 实体定义（SQLAlchemy 2.x 声明式）。

核心模型 + 知识文档模型 + P1 四类专项任务结果模型。
外键链：Project -> Task -> Subtask -> ToolCall
                       Task -> Finding -> Evidence
                       Task -> Report
                       Project -> KnowledgeDocument
                       Task -> CodeMindNote / ExperimentOutline / MeetingAnalyzeResult / RiskPredictResult

硬性约束：Finding.evidence_id 为必填且非空，缺失则不允许落库为正式结论。
P1 结果表以 task_id / project_id 逻辑关联，复用同一 Task/Subtask/SSE 流水线。
"""
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    String,
    Text,
    Integer,
    DateTime,
    ForeignKey,
    Boolean,
    Index,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from codelens.db.clock import utcnow

from .enums import TaskStatus, FindingSeverity, TaskType


class Base(DeclarativeBase):
    """所有 ORM 实体的基类。"""

    pass


class Project(Base):
    """项目实体：用户上传的被审查项目。"""

    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)  # UUID
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    root_path: Mapped[str] = mapped_column(Text, nullable=False)  # 解压后的项目根目录绝对路径
    language: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)  # 主语言，可选
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    tasks: Mapped[list["Task"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    knowledge_documents: Mapped[list["KnowledgeDocument"]] = relationship(
        back_populates="project", cascade="all, delete-orphan",
        foreign_keys="KnowledgeDocument.project_id",
    )


class Task(Base):
    """任务实体：代码审查 / P1 四类专项任务统一承载。

    task_type 区分任务类型；六态 status 保持不变。
    """

    __tablename__ = "tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    goal: Mapped[str] = mapped_column(Text, nullable=False)  # 用户的自然语言分析目标
    status: Mapped[TaskStatus] = mapped_column(String(32), default=TaskStatus.QUEUED, nullable=False)
    # 任务类型：默认普通代码审查；P1 专项任务取 TaskType 其余值
    task_type: Mapped[str] = mapped_column(
        String(32), default=TaskType.CODE_REVIEW, nullable=False, index=True
    )
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # failed 时记录原因
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    # 归档标记（UX 升级增量字段）：True 时默认不在任务列表主视图展示，可折叠查看
    archived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # 取消请求标记（P1-3）：运行中任务被请求取消时置 True，后台流水线在阶段间检查并中止
    cancel_requested: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    project: Mapped["Project"] = relationship(back_populates="tasks")
    subtasks: Mapped[list["Subtask"]] = relationship(back_populates="task", cascade="all, delete-orphan")
    findings: Mapped[list["Finding"]] = relationship(back_populates="task", cascade="all, delete-orphan")
    reports: Mapped[list["Report"]] = relationship(back_populates="task", cascade="all, delete-orphan")


class Subtask(Base):
    """子任务实体：由 WorkSwarm 规划拆分。"""

    __tablename__ = "subtasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    task_id: Mapped[str] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[TaskStatus] = mapped_column(String(32), default=TaskStatus.QUEUED, nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    task: Mapped["Task"] = relationship(back_populates="subtasks")
    tool_calls: Mapped[list["ToolCall"]] = relationship(
        back_populates="subtask", cascade="all, delete-orphan"
    )


class ToolCall(Base):
    """工具调用记录：WorkSwarm Agent 调用自定义工具的原始日志。"""

    __tablename__ = "tool_calls"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    subtask_id: Mapped[str] = mapped_column(ForeignKey("subtasks.id", ondelete="CASCADE"), nullable=False)
    tool_name: Mapped[str] = mapped_column(String(128), nullable=False)  # 如 file_parser / bandit_scan
    input_args: Mapped[Optional[str]] = mapped_column(Text, nullable=True)   # JSON 序列化的入参
    output_result: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON 序列化的原始输出
    success: Mapped[bool] = mapped_column(Boolean, default=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    subtask: Mapped["Subtask"] = relationship(back_populates="tool_calls")


class Evidence(Base):
    """证据实体：文件路径 + 行号 + 文本片段指纹。

    由独立核验脚本校验真实性，校验失败则关联的 Finding 降级为假设。
    """

    __tablename__ = "evidences"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)  # evidence_id
    task_id: Mapped[str] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)
    file_path: Mapped[str] = mapped_column(Text, nullable=False)  # 项目内相对路径
    line_start: Mapped[int] = mapped_column(Integer, nullable=False)
    line_end: Mapped[int] = mapped_column(Integer, nullable=False)
    snippet_hash: Mapped[str] = mapped_column(String(128), nullable=False)  # 文本片段指纹（sha256）
    snippet_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # 原文片段，便于展示
    checked: Mapped[bool] = mapped_column(Boolean, default=False)  # 是否已核验
    check_passed: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)  # 核验结果
    check_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # 失败原因
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    findings: Mapped[list["Finding"]] = relationship(back_populates="evidence")


class Finding(Base):
    """问题结论实体。

    硬性约束：evidence_id 必填且非空；未通过核验脚本的 Finding 不得标记为正式结论
    （通过 is_assumption=True 降级为假设）。
    """

    __tablename__ = "findings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    task_id: Mapped[str] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)
    evidence_id: Mapped[str] = mapped_column(
        ForeignKey("evidences.id", ondelete="RESTRICT"), nullable=False
    )  # 必填：无证据不得落库为正式结论
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[FindingSeverity] = mapped_column(String(32), default=FindingSeverity.MEDIUM, nullable=False)
    category: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)      # 问题类别（安全/规范/异常/权限...）
    impact: Mapped[Optional[str]] = mapped_column(Text, nullable=True)              # 影响描述
    suggestion: Mapped[Optional[str]] = mapped_column(Text, nullable=True)          # 建议方向
    confidence: Mapped[str] = mapped_column(String(16), default="medium", nullable=False)  # high/medium/low
    stable_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)   # 稳定指纹（跨版本diff用）
    is_assumption: Mapped[bool] = mapped_column(Boolean, default=False)  # True=假设（核验失败/未核验）
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    task: Mapped["Task"] = relationship(back_populates="findings")
    evidence: Mapped["Evidence"] = relationship(back_populates="findings")

    __table_args__ = (Index("ix_findings_task_evidence", "task_id", "evidence_id"),)


class Report(Base):
    """九段式结构化报告实体。

    九段：任务摘要 / 分析范围 / 总体结论 / 问题清单 / 证据详情 /
          需求映射 / 待确认事项 / 执行记录 / 免责声明。
    P1 专项任务同样生成精简报告，复用报告页与 SSE 展示。
    """

    __tablename__ = "reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    task_id: Mapped[str] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)            # 1. 任务摘要
    scope: Mapped[Optional[str]] = mapped_column(Text, nullable=True)              # 2. 分析范围
    overall_conclusion: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # 3. 总体结论
    findings_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)      # 4. 问题清单（JSON）
    evidences_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)     # 5. 证据详情（JSON）
    requirement_mapping_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # 6. 需求映射（JSON，四态）
    pending_items_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # 7. 待确认事项（JSON）
    execution_log: Mapped[Optional[str]] = mapped_column(Text, nullable=True)      # 8. 执行记录
    disclaimer: Mapped[Optional[str]] = mapped_column(Text, nullable=True)         # 9. 免责声明
    meta_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)          # 元信息（JSON，附属于报告）
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    task: Mapped["Task"] = relationship(back_populates="reports")


class KnowledgeDocument(Base):
    """知识文档实体（私有知识库底层支撑）。

    支持知识库管线：导入校验 → 文本抽取 → 切分 → 建立索引 → 召回排序 → 来源引用。
    检索结果作为辅助证据引用，与源码冲突时并列来源差异。

    P1 扩展字段：
      doc_type         文档类型（manual/requirement/spec/note/outline/meeting/risk）
      source_project_id 来源项目 ID（逻辑关联，避免与 project_id 外键歧义）
      status           处理状态（ready/processing/failed）
      generated_task_id 生成该文档的任务 ID（逻辑关联）
    """

    __tablename__ = "knowledge_documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    project_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    outline: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # 知识提纲
    source_type: Mapped[str] = mapped_column(String(32), default="manual", nullable=False)  # manual/requirement/spec
    doc_version: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)  # 版本
    # ---- P1 扩展字段 ----
    doc_type: Mapped[str] = mapped_column(String(32), default="manual", nullable=False, index=True)  # 笔记/提纲/meeting/risk/note
    source_project_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True, index=True)  # 逻辑关联项目
    status: Mapped[str] = mapped_column(String(32), default="ready", nullable=False)  # ready/processing/failed
    generated_task_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True, index=True)  # 生成该文档的任务
    # 标签（UX 升级增量字段）：JSON 数组字符串，用于知识库文档标签管理与检索
    tags: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # 标签颜色映射（UX 升级增量字段）：JSON 对象 {标签名: 颜色key}，用于列表彩色标签展示
    tag_colors: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    project: Mapped[Optional["Project"]] = relationship(
        back_populates="knowledge_documents", foreign_keys=[project_id]
    )


# ======================== P1 专项任务结果表 ========================
# 均以 task_id / project_id 逻辑关联，复用 Task/Subtask/SSE 流水线；
# 证据引用 evidence_refs 存 JSON（含 evidence_id / file_path / 行号 / check_passed / pending）。


class CodeMindNote(Base):
    """代码思维流程笔记（CODE_MIND_NOTE 任务结果）。"""

    __tablename__ = "code_mind_notes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    task_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    project_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)        # 笔记正文
    outline: Mapped[Optional[str]] = mapped_column(Text, nullable=True)        # 提纲（JSON 列表或文本）
    evidence_refs: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # 证据引用（JSON）
    knowledge_doc_refs: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # 引用知识库文档 ID（JSON）
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class ExperimentOutline(Base):
    """实验文档知识提纲（EXP_OUTLINE 任务结果）。"""

    __tablename__ = "experiment_outlines"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    task_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    project_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    source_file_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)  # 来源文件/文档 ID
    outline_content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)       # 提纲正文
    knowledge_points: Mapped[Optional[str]] = mapped_column(Text, nullable=True)      # 知识点清单（JSON）
    evidence_refs: Mapped[Optional[str]] = mapped_column(Text, nullable=True)         # 证据引用（JSON）
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class MeetingAnalyzeResult(Base):
    """会议纪要解析结果（MEETING_PARSE 任务结果）。"""

    __tablename__ = "meeting_analyze_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    task_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    project_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    source_file_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)  # 纪要文件/文档 ID
    requirements: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # 拆解需求条目（JSON）
    todos: Mapped[Optional[str]] = mapped_column(Text, nullable=True)         # 待办清单（JSON）
    risks: Mapped[Optional[str]] = mapped_column(Text, nullable=True)         # 风险提示（JSON）
    evidence_refs: Mapped[Optional[str]] = mapped_column(Text, nullable=True) # 证据引用（JSON）
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class RiskPredictResult(Base):
    """项目风险预测结果（RISK_PREDICT 任务结果）。"""

    __tablename__ = "risk_predict_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    task_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    project_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    risk_level: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)  # 综合风险等级 high/medium/low
    risks: Mapped[Optional[str]] = mapped_column(Text, nullable=True)             # 风险条目（JSON）
    evidence_refs: Mapped[Optional[str]] = mapped_column(Text, nullable=True)    # 关联代码证据（JSON）
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

class TaskEvent(Base):
    """任务事件流水（N-05 事件游标增量推送）。

    流水线各阶段（下发/收集/落库/核验/报告/终态）写入一条事件，
    SSE 以 seq 游标做增量推送，任务终态后可读取完整快照。
    payload 为 JSON 字符串，承载该事件的业务载荷（如 subtask/finding/stage 详情）。
    """

    __tablename__ = "task_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    task_id: Mapped[str] = mapped_column(
        ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    seq: Mapped[int] = mapped_column(Integer, nullable=False, default=0)  # 任务内事件序号（自 1 递增）
    type: Mapped[str] = mapped_column(String(32), nullable=False)  # stage/task_status/subtask/tool_call/finding
    payload: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON 载荷
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    __table_args__ = (Index("ix_task_events_task_seq", "task_id", "seq"),)

class ShareToken(Base):
    """报告分享令牌（P0-2：服务端签发 + 过期 / 撤销）。

    仅存储令牌哈希（sha256），明文令牌只返回给创建者一次；访问者凭明文 token 经服务端校验后只读查看报告。
    """

    __tablename__ = "share_tokens"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    task_id: Mapped[str] = mapped_column(
        ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # N-4：轻量访问统计（访问次数 / 最近访问时间），供报告页展示分享可控性
    access_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_accessed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

class Notification(Base):
    """通知中心（P1-6）：任务终态写入，服务端存储，跨会话未读/已读同步。"""

    __tablename__ = "notifications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    task_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True, index=True)
    level: Mapped[str] = mapped_column(String(16), default="info")  # success/warning/error/info
    title: Mapped[str] = mapped_column(String(200), default="")
    description: Mapped[Optional[str]] = mapped_column(String(400), nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)