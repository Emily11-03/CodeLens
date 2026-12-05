# THIRD-PARTY-NOTICES

本文件列出 CodeLens 运行时直接依赖的第三方组件。版本以本地实际安装（`pip`/`npm` 元数据）为准，许可证以本地包元数据为准；元数据缺失或标注 UNKNOWN 者以 upstream LICENSE 为准。

## 一、后端（Python，见 backend/requirements.txt）

| 组件 | 版本（实测） | 许可证 | 来源 URL |
|---|---|---|---|
| fastapi | 0.156.4 | 以 upstream LICENSE 为准（MIT） | https://github.com/fastapi/fastapi |
| uvicorn | 0.54.0 | 以 upstream LICENSE 为准（BSD-3-Clause） | https://github.com/encode/uvicorn |
| sqlalchemy | 2.1.5 | 以 upstream LICENSE 为准（MIT） | https://github.com/sqlalchemy/sqlalchemy |
| pydantic | 2.13.4 | 以 upstream LICENSE 为准（MIT） | https://github.com/pydantic/pydantic |
| python-multipart | 0.0.34 | Apache Software License | https://github.com/Kludex/python-multipart |
| httpx | 0.28.1 | BSD-3-Clause | https://github.com/encode/httpx |
| pytest | 9.1.1 | 以 upstream LICENSE 为准（MIT） | https://github.com/pytest-dev/pytest |
| python-docx | 1.2.0 | MIT | https://github.com/python-openxml/python-docx |
| pypdf | ≥4.0（requirements 声明；本机未见安装元数据） | 以 upstream LICENSE 为准（BSD-3-Clause） | https://github.com/py-pdf/pypdf |
| bandit | ≥1.7（requirements 声明；本机未安装，缺失时工具显式 `tool_unavailable`） | 以 upstream LICENSE 为准（Apache-2.0） | https://github.com/PyCQA/bandit |

> 说明：证据核验器 `backend/codelens/verifier/evidence_verifier.py` **仅依赖 Python 标准库**，不在此表引入任何第三方依赖。

## 二、前端（Node，见 frontend/package.json）

| 组件 | 版本（实测） | 许可证 | 来源 URL |
|---|---|---|---|
| vue | 3.5.47 | MIT | https://github.com/vuejs/core |
| vue-router | 4.6.5 | MIT | https://github.com/vuejs/router |
| axios | 1.22.0 | MIT | https://github.com/axios/axios |
| html-to-image | 1.11.13 | MIT | https://github.com/bubkoo/html-to-image |
| jszip | 3.10.2 | (MIT OR GPL-3.0-or-later) | https://github.com/Stuk/jszip |
| lucide-vue-next | 0.577.0 | ISC | https://github.com/lucide-icons/lucide |
| mammoth | 1.13.1 | BSD-2-Clause | https://github.com/mwilliamson/mammoth.js |
| pdfjs-dist | 6.5.438 | Apache-2.0 | https://github.com/mozilla/pdf.js |
| vite（devDependency） | 5.4.21 | MIT | https://github.com/vitejs/vite |
| @vitejs/plugin-vue（devDependency） | 5.2.4 | MIT | https://github.com/vitejs/vite-plugin-vue |

> 说明：以上均为构建/运行期直接依赖；完整传递依赖树请以 `frontend/package-lock.json` 与各自 upstream LICENSE 为准。