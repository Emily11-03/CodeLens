# CodeLens 多智能体代码审查工作台（决赛提交包）

> 团队：meme ｜ 作品：CodeLens ｜ 赛道：openJiuwen 智能体创新大赛 · 决赛 · Coding 主赛道
> 核心创新：**证据绑定 + 独立脚本程序化核验**

## 一、项目简介

CodeLens 是一个面向计算机学生、个人开发者的**项目级、只读**代码审查 Agent 工作台。用户上传完整项目源码并输入自然语言分析目标，系统以多智能体流程完成感知、规划、执行、汇总、核验、交付。

关键点：**每一条审查结论都必须绑定证据对象**（文件路径 + 行号区间 + 片段 sha256 指纹）；由**纯标准库的独立核验器**程序化校验，核验失败的结论不会进入正式报告，而是降级为“假设”。

> 本项目只读，不会修改用户任何源码文件。

## 二、仓库与在线体验

- 代码仓库：https://github.com/Emily11-03/CodeLens
- 在线体验地址：暂未提供在线实例（请本地部署，见 `docs/deployment.md`）。

## 三、快速开始（本地部署）

```bash
# 后端
cd backend && pip install -r requirements.txt
python -m uvicorn codelens.api.main:app --port 8000 --host 127.0.0.1

# 前端（另开终端）
cd frontend && npm ci && npm run dev -- --host localhost
# 访问 http://localhost:5173
```

容器方式：仓库根 `docker compose up --build -d`（前端 `http://localhost:5173`）。

## 四、示例数据

- `examples/sample-project/`：含硬编码密钥、SQL 注入拼接、异常处理过宽/缺失的脱敏小型 Python 示例项目（仓库地址：https://github.com/Emily11-03/CodeLens/tree/main/examples/sample-project ，可直接上传演示）。
- `examples/tampered-evidence/`：篡改证据独立演示（`sample.py` + `evidence.json` + `expected_output.json`），演示“证据被篡改 → 核验器 FAILED → 降级为假设”（仓库地址：https://github.com/Emily11-03/CodeLens/tree/main/examples/tampered-evidence ）。

## 五、材料目录索引

| 材料 | 路径 |
|---|---|
| 系统架构 | `docs/architecture.md` |
| 核心技术方案 | `docs/technical_solution.md` |
| 部署文档 | `docs/deployment.md` |
| 生态使用与贡献报告 | `ecosystem/ecosystem_report.md` |
| 证据核验 Skill 资产包 | `ecosystem/evidence-verifier-skill/` |
| 业务模块 Skill 包（11 个模块 + 核验器副本） | `ecosystem/codelens-skills/` |
| 身份能力插件包（学生 / 在职 2 个插件，已上架） | `ecosystem/codelens-plugins/` |
| 答辩 PPT | `presentation/defense.pptx` |
| 演示视频 | `demo/demo_video.mp4`（1920×1080、30fps、时长 4:56、约 30MB、H.264+AAC、已烧录中文字幕） |
| 演示脚本 | `demo/demo_script.md` |
| 提交包 README | 本文件 |

## 六、开源协议

Apache-2.0，详见仓库根 `LICENSE`。第三方依赖许可见仓库根 `THIRD-PARTY-NOTICES.md`。

## 七、团队信息

- 团队名称：meme
- 作品名称：CodeLens
- 成员：1 人（独立参赛）
- 分工：独立承担全部工作（产品设计与需求分析、后端与前端开发、测试与并发稳定性加固、文档与提交材料、答辩演示）
- 联系方式：456123789aq@gmail.com
- 在线体验地址：暂无（本地部署）