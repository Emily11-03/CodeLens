"""状态与枚举定义。

约束（硬性）：
- 任务状态枚举固定为六态，不得新增/删改，界面必须据此区分
  “未发现问题（succeeded 且 0 finding）”与“任务运行失败（failed）”。
- Finding 必须绑定 evidence_id；核验结果仅 PASSED 才允许进入正式报告。
"""
from enum import Enum


class TaskStatus(str, Enum):
    """任务状态六态枚举（固定，不可修改）。"""

    QUEUED = "queued"                  # 已入队，等待下发 WorkSwarm
    RUNNING = "running"                # 运行中
    PARTIAL_SUCCESS = "partial_success"  # 部分成功：存在核验失败项，已降级为假设
    SUCCEEDED = "succeeded"            # 全部成功
    FAILED = "failed"                  # 运行失败（异常/超时/平台错误）
    CANCELLED = "cancelled"            # 已取消


class FindingSeverity(str, Enum):
    """问题严重级别。"""

    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class EvidenceCheckResult(str, Enum):
    """证据核验脚本返回结果。"""

    PASSED = "PASSED"
    FAILED = "FAILED"

class TaskType(str, Enum):
    """任务类型（区分普通代码审查与 P1 四类专项任务）。

    约束：TaskStatus 六态固定不变；本枚举仅新增任务"类型"维度，
    不改变既有状态定义，复用同一 Task/Subtask/SSE 流水线。
    """

    CODE_REVIEW = "code_review"        # 普通代码审查任务（默认）
    CODE_MIND_NOTE = "code_mind_note"  # 代码思维流程笔记生成
    EXP_OUTLINE = "exp_outline"        # 实验文档知识提纲生成
    MEETING_PARSE = "meeting_parse"    # 会议纪要解析
    RISK_PREDICT = "risk_predict"      # 项目风险预测