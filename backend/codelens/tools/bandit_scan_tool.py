"""静态扫描调用工具（任务D-2）。

封装调用 bandit 静态扫描，返回原始告警输出，不做结果改写。
若环境未安装 bandit，返回结构化降级提示（不伪造告警）。

设计原则：工具只输出原始数据，业务解析逻辑放在后端。
"""
from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class BanditScanResult:
    """bandit 扫描原始结果。"""
    target: str
    available: bool          # bandit 是否可用
    raw_output: str = ""     # 原始 JSON 输出
    issues_count: int = 0
    error: Optional[str] = None
    parsed: dict = field(default_factory=dict)  # 解析后的原始 JSON（若可用）


class BanditScanTool:
    """bandit 静态扫描工具封装。

    用法：
        tool = BanditScanTool()
        result = tool.run(target="/path/to/project")
    """

    name = "bandit_scan"

    def __init__(self, bandit_bin: str = "bandit") -> None:
        self.bandit_bin = bandit_bin

    def run(self, target: str) -> BanditScanResult:
        """对目标目录运行 bandit，返回原始结果。

        不改写告警内容，仅透传 bandit 的 JSON 输出。
        """
        available = shutil.which(self.bandit_bin) is not None
        if not available:
            # 降级：不伪造告警，明确提示未安装
            return BanditScanResult(
                target=target, available=False,
                error="bandit 未安装，静态扫描工具降级（未伪造告警）",
            )

        try:
            # -f json 输出 JSON；-q 安静模式；-r 递归
            proc = subprocess.run(
                [self.bandit_bin, "-f", "json", "-q", "-r", target],
                capture_output=True, text=True, timeout=120,
            )
        except subprocess.TimeoutExpired:
            return BanditScanResult(target=target, available=True,
                                    error="bandit 执行超时")
        except OSError as e:
            return BanditScanResult(target=target, available=True,
                                    error=f"bandit 调用失败: {e}")

        raw = proc.stdout.strip()
        result = BanditScanResult(target=target, available=True, raw_output=raw)
        if not raw:
            result.error = "bandit 无输出"
            return result
        try:
            parsed = json.loads(raw)
            result.parsed = parsed
            result.issues_count = len(parsed.get("results", []))
        except json.JSONDecodeError as e:
            result.error = f"bandit 输出非合法 JSON: {e}"
        return result

    # 供 WorkSwarm 注册的调用入口
    def call(self, args: dict) -> dict:
        """工具调用入口（JSON in / JSON out）。"""
        target = args.get("target", "")
        r = self.run(target=target)
        return {
            "target": r.target,
            "available": r.available,
            "issues_count": r.issues_count,
            "error": r.error,
            "raw_output": r.raw_output,
            "parsed": r.parsed,
        }