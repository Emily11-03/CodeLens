#!/usr/bin/env python3
"""CodeLens 插件包校验（依据 openJiuwen Agentic Hub 官方插件包装规范）。

校验内容：
1. zip 外层结构：唯一顶层目录 = 插件名，内含 plugin.yaml、可选 icon.png、唯一内层目录 <name>/；
2. plugin.yaml：name/version/display_name/description/runtime.type/metadata.author/tags；
3. 内层 manifest.json：package_type=plugin、id=name、version 与外层一致、skills[] 路径安全；
4. skills[] 声明的目录在包内真实存在且含 SKILL.md（frontmatter name 与目录名一致）；
5. 图标为合法 PNG 且 ≤5MB；无 __pycache__/.pyc；无绝对路径或 `..` 路径段。

用法：python verify_plugins.py   （校验同目录下 codelens-*.zip）
"""
from __future__ import annotations

import io
import json
import re
import sys
import zipfile
from pathlib import Path

import yaml
from PIL import Image

HERE = Path(__file__).resolve().parent
NAME_RE = re.compile(r"^[a-z][a-z0-9-]*$")
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")
MAX_ICON_BYTES = 5 * 1024 * 1024


def fail(msg: str) -> None:
    raise SystemExit(f"[FAIL] {msg}")


def parse_frontmatter(text: str) -> dict:
    if not text.startswith("---"):
        fail("SKILL.md 缺少 YAML frontmatter")
    parts = text.split("---", 2)
    if len(parts) < 3:
        fail("SKILL.md frontmatter 未闭合")
    data = yaml.safe_load(parts[1])
    if not isinstance(data, dict):
        fail("SKILL.md frontmatter 不是映射")
    return data


def safe_rel(value: str, field: str) -> str:
    raw = value.replace("\\", "/").strip()
    if not raw or raw.startswith("/") or (len(raw) >= 2 and raw[1] == ":"):
        fail(f"{field} 必须是相对路径: {value!r}")
    if ".." in raw.split("/"):
        fail(f"{field} 不得包含 '..': {value!r}")
    return raw.rstrip("/")


def verify_zip(zpath: Path) -> None:
    if not zpath.exists():
        fail(f"找不到 {zpath}")
    with zipfile.ZipFile(zpath) as zf:
        names = [n.replace("\\", "/") for n in zf.namelist()]
        if len(names) != len(set(names)):
            fail(f"{zpath.name}: zip 含重复路径")
        files = [n for n in names if not n.endswith("/")]
        for n in files:
            if n.startswith("/") or ".." in n.split("/"):
                fail(f"{zpath.name}: 非法路径 {n}")
            if "__pycache__" in n.split("/") or n.endswith((".pyc", ".pyo")):
                fail(f"{zpath.name}: 含缓存文件 {n}")
            if n.split("/")[0] in {".DS_Store", "__MACOSX"} or n.endswith(".DS_Store"):
                fail(f"{zpath.name}: 含系统垃圾文件 {n}")

        top_dirs = {n.split("/")[0] for n in files}
        if len(top_dirs) != 1:
            fail(f"{zpath.name}: 必须只有一个顶层目录，实际 {sorted(top_dirs)}")
        pname = top_dirs.pop()
        if not NAME_RE.fullmatch(pname):
            fail(f"{zpath.name}: 顶层目录名不符合插件名规则 {pname!r}")

        allowed_top = {f"{pname}/plugin.yaml", f"{pname}/icon.png"}
        inner_prefix = f"{pname}/{pname}/"
        for n in files:
            if n in allowed_top:
                continue
            if not n.startswith(inner_prefix):
                fail(f"{zpath.name}: 顶层只允许 plugin.yaml / icon.png / {pname}/，发现 {n}")

        # 1) plugin.yaml
        py_text = zf.read(f"{pname}/plugin.yaml").decode("utf-8")
        cfg = yaml.safe_load(py_text)
        if not isinstance(cfg, dict):
            fail(f"{zpath.name}: plugin.yaml 不是映射")
        if cfg.get("name") != pname:
            fail(f"{zpath.name}: plugin.yaml name {cfg.get('name')!r} 与顶层目录 {pname!r} 不一致")
        if not NAME_RE.fullmatch(str(cfg.get("name", ""))):
            fail(f"{zpath.name}: name 不符合 ^[a-z][a-z0-9-]*$")
        if not VERSION_RE.fullmatch(str(cfg.get("version", ""))):
            fail(f"{zpath.name}: version 必须是 x.y.z：{cfg.get('version')!r}")
        for key in ("display_name", "description"):
            if not isinstance(cfg.get(key), str) or not cfg[key].strip():
                fail(f"{zpath.name}: {key} 必填且非空")
        runtime = cfg.get("runtime")
        if not isinstance(runtime, dict) or runtime.get("type") != "agent-plugin":
            fail(f"{zpath.name}: runtime.type 必须为 agent-plugin")
        meta = cfg.get("metadata")
        if not isinstance(meta, dict) or not str(meta.get("author", "")).strip():
            fail(f"{zpath.name}: metadata.author 必填")
        tags = meta.get("tags")
        if not isinstance(tags, list) or not tags:
            fail(f"{zpath.name}: metadata.tags 必须为非空字符串数组")
        for t in tags:
            if not isinstance(t, str) or not t.strip() or "," in t:
                fail(f"{zpath.name}: 非法 tag {t!r}")

        # 2) inner manifest.json
        man_path = f"{inner_prefix}manifest.json"
        if man_path not in files:
            fail(f"{zpath.name}: 缺少内层 manifest.json")
        manifest = json.loads(zf.read(man_path).decode("utf-8"))
        if manifest.get("package_type") != "plugin":
            fail(f"{zpath.name}: manifest.package_type 必须为 plugin")
        if manifest.get("id") != pname:
            fail(f"{zpath.name}: manifest.id {manifest.get('id')!r} 必须等于 {pname!r}")
        if manifest.get("version") != cfg["version"]:
            fail(f"{zpath.name}: manifest.version 与 plugin.yaml.version 不一致")
        forbidden = ("persona", "agent_card", "model", "subagents", "memories", "rubrics")
        for k in forbidden:
            if k in manifest:
                fail(f"{zpath.name}: 插件根 manifest 禁止字段 {k}")
        skills = manifest.get("skills")
        if not isinstance(skills, list) or not skills:
            fail(f"{zpath.name}: manifest.skills 必须为非空数组")
        declared = []
        for i, item in enumerate(skills):
            if not isinstance(item, dict) or not isinstance(item.get("dir"), str):
                fail(f"{zpath.name}: skills[{i}] 必须为含 dir 的对象")
            d = safe_rel(item["dir"], f"skills[{i}].dir")
            declared.append(d)
            skill_md = f"{inner_prefix}{d}/SKILL.md"
            if skill_md not in files:
                fail(f"{zpath.name}: skills[{i}].dir={d!r} 缺少 SKILL.md")
            fm = parse_frontmatter(zf.read(skill_md).decode("utf-8"))
            sname = d.split("/")[-1]
            if fm.get("name") != sname:
                fail(f"{zpath.name}: {d} 的 SKILL.md name={fm.get('name')!r} 与目录名不一致")
            if not fm.get("description"):
                fail(f"{zpath.name}: {d} 的 SKILL.md 缺少 description")
        if len(set(declared)) != len(declared):
            fail(f"{zpath.name}: skills[] 存在重复 dir")

        # 3) icon
        icon_path = f"{pname}/icon.png"
        if icon_path not in files:
            fail(f"{zpath.name}: 缺少外层 icon.png（市场图标）")
        raw = zf.read(icon_path)
        if len(raw) > MAX_ICON_BYTES:
            fail(f"{zpath.name}: 图标超过 5MB")
        with Image.open(io.BytesIO(raw)) as im:
            if im.format != "PNG":
                fail(f"{zpath.name}: 图标不是合法 PNG")
            icon_size = im.size
        if icon_size[0] != 512 or icon_size[1] != 512:
            fail(f"{zpath.name}: 图标建议为 512x512，实际 {icon_size}")

        print(
            f"[OK] {zpath.name}: plugin={pname} v{cfg['version']} | skills={len(skills)} | "
            f"files={len(files)} | size={zpath.stat().st_size} B | icon={icon_size[0]}x{icon_size[1]}"
        )
        print("     skills:", ", ".join(d.split("/")[-1] for d in declared))


def main() -> int:
    zips = sorted(HERE.glob("codelens-*.zip"))
    if not zips:
        fail("未找到 codelens-*.zip，请先打包")
    for z in zips:
        verify_zip(z)
    print(f"ALL PLUGIN CHECKS PASSED ({len(zips)} plugins)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
