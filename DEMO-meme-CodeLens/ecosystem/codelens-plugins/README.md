# CodeLens 插件包（Agentic Hub 插件升级包）

> 团队：meme ｜ 作品：CodeLens ｜ 仓库：https://github.com/Emily11-03/CodeLens
> 说明：把已发布的 12 个 Skill 按身份归类为 **2 个 `agent-plugin` 插件**，每个插件自包含 8 个 Skill（证据核验 + 通用 3 + 身份专属 4），挂载后即可使用完整能力。

## 一、归类方案

| 插件名（zip） | 显示名 | 适用身份 | 内置 Skill（8 个） |
|---|---|---|---|
| `codelens-student`（`codelens-student.zip`） | CodeLens 学生能力插件 | 计算机专业学生 | `evidence-verifier` + `codelens-code-review` + `codelens-prompt-optimize` + `codelens-knowledge-base` + `codelens-mind-note` + `codelens-exp-outline` + `codelens-courseware-assist` + `codelens-report-review` |
| `codelens-engineer`（`codelens-engineer.zip`） | CodeLens 在职能力插件 | 在职程序员 | `evidence-verifier` + `codelens-code-review` + `codelens-prompt-optimize` + `codelens-knowledge-base` + `codelens-meeting-parse` + `codelens-risk-predict` + `codelens-srs-generate` + `codelens-design-generate` |

**为什么这样分**
- 与 CodeLens 工作台侧栏的身份划分一致（学生 / 在职），一个身份装一个插件即可获得完整功能；
- 通用 3 个模块与 `evidence-verifier` 同时打进两个插件，保证任一插件都能独立工作（不依赖再装其它插件）；
- 已发布的 12 个单 Skill 保持不动，仍可按需单独调用；插件是它们的组合形态，不是替代。

**未选方案**：不再另做“全量 12 个 Skill 单插件”，避免与两个身份插件的定位重叠；如需要一键全量包，可按同样结构快速生成。

### 发布状态（已上架）

| 插件 | 版本 | 适用身份 | Agentic Hub 详情页 |
|---|---|---|---|
| `codelens-engineer`（CodeLens 在职能力插件） | 1.0.0 | 在职程序员 | https://agentichub.openjiuwen.com/assets/ad4325d6e18c4f298940799101fb6195?version=1.0.0 |
| `codelens-student`（CodeLens 学生能力插件） | 1.0.0 | 计算机专业学生 | https://agentichub.openjiuwen.com/assets/1bdcad5fe7a84ce29c98890dc2c9931a?version=1.0.0 |

两个插件均已审核通过并公开上架；插件详情页地址为 `/assets/<id>?version=1.0.0`（与单 Skill 的 `/skills/<id>` 路径不同）。

## 二、包结构与官方规范对照

```
codelens-student/                # zip 顶层目录 = 插件名
├── plugin.yaml                  # 市场外层：name/version/display_name/description/runtime.type/metadata
├── icon.png                     # 市场图标 512x512 PNG（≤5MB）
└── codelens-student/            # 内层目录名 = 插件名
    ├── manifest.json            # package_type=plugin, id=插件名, version 与外层一致, skills[]
    ├── README.md                # 详情页说明
    └── skills/<skill-name>/     # 8 个 Skill 目录（含 SKILL.md / scripts / schema / examples / README / LICENSE）
```

- `plugin.yaml`：`runtime.type: agent-plugin`，`metadata.author: meme`，`metadata.tags` 5 个；版本 `1.0.0`（三段数字）。
- `manifest.json`：`package_type: "plugin"`、`id` 等于插件名、`version` 与 `plugin.yaml` 一致；`skills[]` 每项 `{"dir": "skills/<name>", "mode": "all"}`；无 `persona/model/agent_card/...` 等禁用字段。
- 内层 `README.md` 会被平台作为详情说明；外层 `icon.png` 直接作为市场图标，**上传时无需再单独选图标**。

### 打包文件

| 文件 | 文件数 | 大小 | SHA-256 |
|---|---|---|---|
| `codelens-student.zip` | 81 | 145,668 B | `c8df2ccffde55f273069b879f131bf31bf76a2672939b1242ae9b8f3dadb3620` |
| `codelens-engineer.zip` | 81 | 126,565 B | `d1d521d6a220ae901bad2f5b2f47322e861d4126f0257c34c14e08c27ab1b826` |

### 本地校验

```bash
cd codelens-plugins
python verify_plugins.py
```

`verify_plugins.py` 按官方包装规范校验：zip 顶层唯一目录与命名、`plugin.yaml` 字段、`manifest.json` 的 `package_type/id/version`、`skills[].dir` 路径安全与真实存在、SKILL.md frontmatter 与目录名一致、图标 PNG、无缓存文件与越界路径。当前结果：

```
ALL PLUGIN CHECKS PASSED (2 plugins)
```

另已逐文件比对：两个插件内置的 8 个 Skill 与 `../codelens-skills/` 规范副本完全一致（SHA-256 全等）。

## 三、网页上传步骤（已完成流程记录）

1. 打开 `https://agentichub.openjiuwen.com/`，用 GitHub（`Emily11-03`）或 GitCode 登录。
2. 点击右上角 **「+ 发布」** → 类型选择 **插件** → 第一次发布选 **「新插件」**。
   - 注意：类型必须选「插件」，不要选「Skill」；页面会识别包内类型，类型不符不能提交。
3. 上传 zip：选择 `codelens-student.zip`（或 `codelens-engineer.zip`）。
   - 包名与显示名由包内 `plugin.yaml` 识别并锁定，无需手填；图标已内置，无需单独上传。
4. 版本填 `1.0.0`（三段数字，不加 `v` 前缀）；可见性选择 **公开**。
5. 点击 **「上传发布」**，在个人中心 → 我的插件 / 审核记录 查看状态（待审核 → 通过后公开上架）。
6. 对另一个 zip 重复 2–5 步，共提交 2 个插件。
7. 两个插件审核通过后，记录详情页地址（插件为 `https://agentichub.openjiuwen.com/assets/<id>?version=1.0.0`，单 Skill 为 `/skills/<id>`），已回填到生态报告与答辩 PPT。

### 后续发新版本

- 在关联下拉里选中已有插件（不要选「新插件」），平台保留 `plugin_id`，版本号递增（如 `1.0.1`），上传新 zip 即可；同版本已存在需勾选「强制覆盖」。
- 修改包内任意脚本/文档后需重新打包，平台以上传的 zip 为准。

## 四、命令行方式（可选）

仓库 `openJiuwen-ai/skillhub` 提供 `agentichub` CLI（安装与参数以官方 README 为准）：

```bash
agentichub validate codelens-student
agentichub pack codelens-student --output out
agentichub publish codelens-student --plugin-version 1.0.0 \
  --market-url https://agentichub.openjiuwen.com --token <你的登录 Token>
```

本目录中的 zip 已按同一结构打包，可直接从网页或 `agentichub publish --file codelens-student.zip` 上传。
