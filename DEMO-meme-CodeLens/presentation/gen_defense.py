"""生成 CodeLens 决赛答辩 PPT（python-pptx，16:9）。

运行：python DEMO-meme-CodeLens/presentation/gen_defense.py
输出：DEMO-meme-CodeLens/presentation/defense.pptx

说明：本脚本为可复现生成器；“真实运行效果”页数字取自本次实测（pytest / build / openapi / 示例分析），
不写入任何伪造截图或假数据；如需插入真实截图，建议在生成后于对应页手动插入。
"""
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt


OUT = Path(__file__).resolve().parent / "defense.pptx"


def build() -> Presentation:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    def add(title: str, bullets: list[tuple[str, int]]):
        slide = prs.slides.add_slide(prs.slide_layouts[1])
        slide.shapes.title.text = title
        for shape in slide.shapes:
            if shape.has_text_frame and shape != slide.shapes.title:
                tf = shape.text_frame
                tf.clear()
                for i, (text, level) in enumerate(bullets):
                    p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                    p.text = text
                    p.level = level
                    for run in p.runs:
                        run.font.size = Pt(20 if level == 0 else 16)
                break

    # 1. 封面
    s = prs.slides.add_slide(prs.slide_layouts[0])
    s.shapes.title.text = "CodeLens 多智能体代码审查工作台"
    s.placeholders[1].text = (
        "证据绑定 + 独立脚本程序化核验\n"
        "openJiuwen 智能体创新大赛 · 决赛 · Coding 主赛道\n"
        "团队：meme　　作品：CodeLens"
    )

    add("一、项目背景与场景", [
        ("痛点：AI 代码审查“结论可编造、难以核验”", 0),
        ("· 大模型/Agent 常给出“某文件某行有问题”，但行号、片段可能被臆造", 1),
        ("· 评审/开发者无法快速判断结论是否可信，证据链缺失", 1),
        ("CodeLens 定位：项目级、只读的代码审查 Agent 工作台", 0),
        ("· 上传完整项目 → 自然语言分析目标 → 可核验的审查结论", 1),
        ("目标用户：计算机学生、个人开发者、需要审查留痕的团队", 0),
    ])

    add("二、创意与创新点（总览）", [
        ("① 证据绑定：每条结论必须绑定 evidence（文件/行号/片段 sha256）", 0),
        ("② 独立核验：纯标准库核验器程序化校验，失败即降级为“假设”", 0),
        ("③ goal 驱动的真实分析：同一文件、不同目标 → 不同排序/过滤", 0),
        ("④ 显式篡改演示：证据被篡改 → 100% 被拦截（可复现）", 0),
        ("原则：不造假——降级数据如实标注 data_source=degrade", 0),
    ])

    add("三、创新点 1：证据绑定", [
        ("Finding.evidence_id 必填且非空（crud 强校验，无证据不落库）", 0),
        ("Evidence = 文件路径 + 行号区间[1-based 闭区间] + 片段 sha256 + 原文", 0),
        ("指纹算法：sha256(片段文本 UTF-8、保留换行)，可跨版本稳定比对", 0),
        ("报告每条问题展示关联证据与核验状态（通过/待确认）", 0),
    ])

    add("四、创新点 2：独立核验 + 篡改拦截", [
        ("核验器 verifier/evidence_verifier.py：纯 Python 标准库、可独立 CLI", 0),
        ("三步校验：① 文件存在 ② 行号在范围内 ③ 片段 sha256 匹配", 0),
        ("核验失败 → 关联 Finding 置 is_assumption=true（降级为假设）", 0),
        ("篡改演示：line=9999 → FAILED / 行号越界（结果：partial_success）", 0),
        ("该逻辑不可绕过、不可弱化——保障结论可信、可审计", 0),
    ])

    add("五、创新点 3：goal 驱动真实分析", [
        ("普通任务结论来自真实分析：FileParser + BanditScan + 文件内容规则", 0),
        ("· 硬编码密钥 / SQL 注入拼接 / 异常过宽 / 导入，全部真实行号与指纹", 1),
        ("bandit 未安装时显式 tool_unavailable，绝不伪造告警", 0),
        ("goal 关键词 → 问题类别，计算 goal_relevant / matched_terms 并排序", 0),
        ("goal 明确“只审查 X” → 过滤无关项；不同 goal 输出不同", 0),
    ])

    add("六、Agent 架构", [
        ("六角色子任务：感知 → 规划 → 执行 → 汇总 → 核验 → 交付", 0),
        ("适配层 adapters/workswarm_adapter：平台调用统一收口（业务层不接触 URL/token）", 0),
        ("工具层 tools/：FileParserTool、BanditScanTool（只输出原始数据）", 0),
        ("核验层 verifier/：独立、纯标准库、可与大模型解耦", 0),
        ("分层：前端(Vue3) → 后端(FastAPI) → 服务层 → ORM/SQLite → 适配层 → 核验器", 0),
    ])

    add("七、技术方案（关键机制）", [
        ("任务状态机：六态 + 原子条件更新（抢占/终态/取消），杜绝取消后被覆盖", 0),
        ("SSE 事件流：task_events 按 seq 游标增量，终态 snapshot+done，断线续传", 0),
        ("超时兜底：超时未终态推 snapshot 不发 done，前端继续轮询直到终态", 0),
        ("并发稳定：连接池 20/40/15 + WAL + busy_timeout + 短会话，支撑 30 并发", 0),
        ("事件健壮：(task_id,seq) 唯一约束 + 插入冲突重试，幂等迁移", 0),
        ("知识库：docx/pdf 抽取 + 关键词召回，作为专项任务辅助上下文", 0),
    ])

    add("八、真实运行效果（本次实测）", [
        ("后端测试：pytest 全绿（本次实测 63 passed，含并发/SSE/核验回归）", 0),
        ("前端构建：npm run build 成功（Exit 0）", 0),
        ("接口规模：OpenAPI 实测 38 路径 / 48 方法（含 /health）", 0),
        ("示例分析（examples/sample-project）真实检出：", 0),
        ("· 硬编码密钥（goal=审查硬编码密钥时置顶）· SQL 注入 · 异常过宽 · 导入", 1),
        ("篡改演示：line=9999 → 核验 FAILED / 行号越界 → 降级为假设", 0),
        ("（建议：答辩时补充真实界面截图，本文不贴伪造截图）", 0),
    ])

    add("九、openJiuwen 生态使用实况（如实）", [
        ("当前：自建 WorkSwarm 适配层，默认降级（WORKSWARM_DEGRADE=true）", 0),
        ("· 未真正接入 agent-core / JiuwenSwarm 真实平台（本轮未验证）", 1),
        ("· 降级模式以真实本地工具 + 规则保证输出真实（非预设/Mock 结果）", 1),
        ("真实对接路径已预留：WORKSWARM_BASE_URL / TOKEN（待接入回归）", 0),
        ("参考仓（生态使用/贡献对象）：openJiuwen-ai/jiuwenswarm", 0),
        ("声明：不编造任何 issue/PR/Hub 链接，详见 ecosystem_report.md", 0),
    ])

    add("十、生态贡献", [
        ("资产：evidence-verifier Skill 包（纯标准库、可复用）", 0),
        ("· 路径：ecosystem/evidence-verifier-skill/", 1),
        ("· 含 SKILL.md / manifest.json / schema / examples / LICENSE / PUBLISHING.md", 1),
        ("发布状态：待发布到 Agentic Hub（链接字段为 TODO，不填不存在的链接）", 0),
        ("待办（issue/PR）：接入真实平台适配、Skill 正式发布（当前尚未提交）", 0),
    ])

    add("十一、DEMO 演示流程（≤5 分钟）", [
        ("1）启动后端 + 前端；打开首页新建项目", 0),
        ("2）上传 examples/sample-project（含硬编码/SQL/异常）", 0),
        ("3）任务 A：goal=审查硬编码密钥 → 硬编码结论置顶", 0),
        ("4）任务 B：goal=只审查 SQL 注入 → 仅保留 SQL 相关结论", 0),
        ("5）查看九段式报告：证据、核验状态、goal 相关性、data_source=degrade", 0),
        ("6）篡改演示：demo_tamper=true → line=9999 被拦截降级为假设", 0),
        ("7）分享只读报告 → 撤销后访问返回 410", 0),
    ])

    add("十二、当前范围与限制（如实）", [
        ("未接入真实 openJiuwen WorkSwarm 平台（默认降级，路径已预留）", 0),
        ("bandit 为可选依赖：缺失时 tool_unavailable，误报抑制率为 None", 0),
        ("多用户数据隔离 / 通知归属：未来规划，本 Demo 未实现", 0),
        ("时区统一 naive UTC；鸿蒙端只读、需 DevEco（API26）编译", 0),
        ("面向脱敏小型项目演示，不追求全语言/超大仓库", 0),
    ])

    add("十三、团队信息（占位）", [
        ("团队名称：meme", 0),
        ("作品名称：CodeLens", 0),
        ("仓库地址：https://github.com/Emily11-03/CodeLens", 0),
        ("在线体验：暂未提供（本地部署，见 docs/deployment.md）", 0),
        ("成员 / 分工 / 联系方式：TODO（人工补充）", 0),
        ("开源协议：Apache-2.0", 0),
    ])

    add("谢谢观看 · Q & A", [
        ("CodeLens —— 让每一条代码审查结论都可核验", 0),
        ("证据绑定 + 独立核验 + goal 驱动真实分析", 0),
    ])

    return prs


if __name__ == "__main__":
    prs = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT))
    print(f"saved: {OUT}  slides={len(prs.slides)}")