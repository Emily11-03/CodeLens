"""自定义工具包（任务D）。

供 WorkSwarm 平台注册调用。工具只输出原始数据，业务解析逻辑放在后端，
不在工具内部做大模型总结。
"""
from .file_parser_tool import FileParserTool
from .bandit_scan_tool import BanditScanTool

__all__ = ["FileParserTool", "BanditScanTool"]