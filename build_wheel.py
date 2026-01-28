#!/usr/bin/env python3
"""创建wheel包的简化版本"""
import os
import sys
import shutil
import tempfile
import zipfile
from pathlib import Path
import json

def create_wheel():
    """创建wheel包"""
    # 读取pyproject.toml获取信息
    try:
        import tomli
    except ImportError:
        print("📦 安装tomli...")
        os.system(f"{sys.executable} -m pip install --user tomli --quiet")
        import tomli

    with open("pyproject.toml", "rb") as f:
        config = tomli.load(f)

    project = config.get("project", {})
    name = project.get("name", "mail-mcp-bridge")
    version = project.get("version", "1.1.0")

    # 标准化包名
    normalized_name = name.lower().replace("_", "-")

    # 创建临时目录
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)

        # 创建wheel目录结构
        wheel_dir = tmpdir / f"{normalized_name}-{version}.data" / "purelib"
        wheel_dir.mkdir(parents=True)

        # 复制源代码
        src_dir = Path("src")
        for item in src_dir.iterdir():
            if item.is_file() and not item.name.startswith('.'):
                shutil.copy2(item, wheel_dir / item.name)
            elif item.is_dir() and not item.name.startswith('.'):
                shutil.copytree(item, wheel_dir / item.name, dirs_exist_ok=True)

        # 创建scripts目录和入口点
        scripts_dir = tmpdir / f"{normalized_name}-{version}.data" / "scripts"
        scripts_dir.mkdir(parents=True)

        scripts = project.get("project", {}).get("scripts", {})
        if scripts:
            for script_name, entry_point in scripts.items():
                module, func = entry_point.split(":")
                script_content = f"""#!/usr/bin/env python3
from {module} import {func}
{func}()
"""
                script_path = scripts_dir / script_name
                with open(script_path, "w") as f:
                    f.write(script_content)
                os.chmod(script_path, 0o755)

        # 创建dist-info目录
        dist_info = tmpdir / f"{normalized_name}-{version}.dist-info"
        dist_info.mkdir()

        # 写入METADATA
        authors = project.get('authors', [{}])[0].get('name', '')
        metadata = f"""Metadata-Version: 2.1
Name: {name}
Version: {version}
Summary: {project.get('description', '')}
Author: {authors}
"""
        with open(dist_info / "METADATA", "w") as f:
            f.write(metadata)

        # 写入WHEEL
        wheel_info = """Wheel-Version: 1.0
Generator: custom
Root-Is-Purelib: true
Tag: py3-none-any
"""
        with open(dist_info / "WHEEL", "w") as f:
            f.write(wheel_info)

        # 写入entry_points.txt
        if scripts:
            entry_points = "[console_scripts]\n"
            for script_name, entry_point in scripts.items():
                entry_points += f"{script_name} = {entry_point}\n"
            with open(dist_info / "entry_points.txt", "w") as f:
                f.write(entry_points)

        # 写入RECORD
        record = []
        for root, dirs, files in os.walk(tmpdir):
            for file in files:
                file_path = Path(root) / file
                rel_path = file_path.relative_to(tmpdir)
                record.append(f"{rel_path},,")

        with open(dist_info / "RECORD", "w") as f:
            f.write("\n".join(record))
            f.write(f"\n{normalized_name}-{version}.dist-info/RECORD,,\n")

        # 创建wheel文件
        dist_dir = Path("dist")
        dist_dir.mkdir(exist_ok=True)

        wheel_name = f"{normalized_name}-{version}-py3-none-any.whl"
        wheel_path = dist_dir / wheel_name

        with zipfile.ZipFile(wheel_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for root, dirs, files in os.walk(tmpdir):
                for file in files:
                    file_path = Path(root) / file
                    rel_path = file_path.relative_to(tmpdir)
                    zf.write(file_path, rel_path)

        print(f"✅ Wheel包已创建: {wheel_path}")
        return wheel_path

if __name__ == "__main__":
    try:
        wheel_path = create_wheel()
        print(f"\n📦 包路径: {wheel_path}")
        sys.exit(0)
    except Exception as e:
        print(f"❌ 构建失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)