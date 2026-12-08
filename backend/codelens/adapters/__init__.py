"""适配层包：隔离所有外部平台调用。"""
from .workswarm_adapter import (
    WorkSwarmAdapter,
    WorkSwarmResult,
    SubtaskDTO,
    ToolCallDTO,
    FindingDTO,
    RequirementMappingDTO,
    workswarm_adapter,
)

__all__ = [
    "WorkSwarmAdapter",
    "WorkSwarmResult",
    "SubtaskDTO",
    "ToolCallDTO",
    "FindingDTO",
    "RequirementMappingDTO",
    "workswarm_adapter",
]