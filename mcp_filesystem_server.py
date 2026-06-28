"""
MCP 文件系统服务器
===================
基于 Model Context Protocol (MCP) 构建，让 AI 模型可以安全地访问和操作本地文件系统。

功能:
  - 读取文件内容
  - 写入/创建文件
  - 列出目录内容
  - 搜索文件 (支持通配符)
  - 获取文件元信息
  - 创建/删除目录
  - 移动/复制文件

使用方式:
  1. 开发模式 (MCP Inspector):  python mcp_filesystem_server.py dev
  2. HTTP 模式 (生产):          python mcp_filesystem_server.py
  3. stdio 模式 (Claude/Cursor): python mcp_filesystem_server.py stdio

安全机制:
  - 通过 allowed_directories 限制可访问的目录范围
  - 所有路径操作都经过安全检查，防止目录穿越攻击
"""

import os
import shutil
import fnmatch
from pathlib import Path
from datetime import datetime
from typing import Optional

from mcp.server.fastmcp import FastMCP

# ============================================================
# 配置
# ============================================================

# 允许 MCP 服务器访问的目录列表 (默认只允许当前工作目录)
# 可以添加多个目录，例如: ["f:/ml/new", "f:/data", "c:/users/public"]
ALLOWED_DIRECTORIES = [os.path.abspath(".")]

# 服务器名称
SERVER_NAME = "FileSystem Server"


# ============================================================
# 安全工具函数
# ============================================================

def resolve_path(user_path: str) -> Path:
    """
    解析并验证用户请求的路径是否在允许的目录范围内。
    防止目录穿越攻击 (path traversal)。
    """
    # 将用户路径转换为绝对路径
    path = Path(user_path).resolve()

    # 检查路径是否在允许的目录范围内
    allowed = False
    for allowed_dir in ALLOWED_DIRECTORIES:
        allowed_path = Path(allowed_dir).resolve()
        try:
            path.relative_to(allowed_path)
            allowed = True
            break
        except ValueError:
            continue

    if not allowed:
        allowed_str = ", ".join(ALLOWED_DIRECTORIES)
        raise PermissionError(
            f"访问被拒绝: '{path}' 不在允许的目录范围内。\n"
            f"允许的目录: {allowed_str}"
        )

    return path


def format_file_info(path: Path) -> dict:
    """获取文件的元信息并格式化为字典。"""
    stat = path.stat()
    return {
        "path": str(path),
        "name": path.name,
        "size": stat.st_size,
        "created": datetime.fromtimestamp(stat.st_ctime).isoformat(),
        "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
        "is_dir": path.is_dir(),
        "is_file": path.is_file(),
        "extension": path.suffix if path.is_file() else "",
    }


# ============================================================
# 创建 MCP 服务器
# ============================================================

mcp = FastMCP(SERVER_NAME, json_response=True)


# ============================================================
# 工具 (Tools) - AI 模型可以调用的函数
# ============================================================

@mcp.tool()
def read_file(path: str) -> str:
    """
    读取指定文件的内容。
    支持文本文件和常见的代码文件。
    """
    resolved = resolve_path(path)
    if not resolved.is_file():
        return f"错误: 文件不存在 - {resolved}"
    try:
        content = resolved.read_text(encoding="utf-8")
        return content
    except UnicodeDecodeError:
        return f"错误: 无法以 UTF-8 编码读取文件 '{resolved}'，文件可能是二进制格式。"
    except Exception as e:
        return f"读取文件时出错: {e}"


@mcp.tool()
def write_file(path: str, content: str) -> str:
    """
    写入内容到指定文件。如果文件不存在则创建新文件。
    注意: 这会覆盖已有文件的内容。
    """
    resolved = resolve_path(path)
    try:
        resolved.parent.mkdir(parents=True, exist_ok=True)
        resolved.write_text(content, encoding="utf-8")
        return f"成功写入文件: {resolved} (共 {len(content)} 字符)"
    except Exception as e:
        return f"写入文件时出错: {e}"


@mcp.tool()
def list_directory(path: str) -> str:
    """
    列出指定目录的内容（文件和子目录）。
    返回格式化的文件和目录列表。
    """
    resolved = resolve_path(path)
    if not resolved.is_dir():
        return f"错误: 目录不存在 - {resolved}"
    try:
        items = []
        for item in sorted(resolved.iterdir()):
            suffix = "/" if item.is_dir() else ""
            size_info = ""
            if item.is_file():
                size = item.stat().st_size
                if size < 1024:
                    size_info = f" ({size} B)"
                elif size < 1024 * 1024:
                    size_info = f" ({size / 1024:.1f} KB)"
                else:
                    size_info = f" ({size / 1024 / 1024:.1f} MB)"
            items.append(f"  {item.name}{suffix}{size_info}")

        result = f"目录: {resolved}\n" + "\n".join(items) if items else f"目录: {resolved}\n(空目录)"
        return result
    except Exception as e:
        return f"列出目录时出错: {e}"


@mcp.tool()
def search_files(pattern: str, path: str = ".") -> str:
    """
    在指定目录中搜索匹配模式的文件。
    支持通配符模式，例如: *.py, *.txt, data_*。

    参数:
      pattern: 搜索模式，支持通配符 (如 *.py, **/*.md)
      path:    搜索的起始目录 (默认为当前目录)
    """
    resolved = resolve_path(path)
    if not resolved.is_dir():
        return f"错误: 目录不存在 - {resolved}"
    try:
        matches = []
        for root, dirs, files in os.walk(resolved):
            for f in files:
                if fnmatch.fnmatch(f, pattern):
                    full_path = os.path.join(root, f)
                    matches.append(full_path)
            # 也匹配目录名
            for d in dirs:
                if fnmatch.fnmatch(d, pattern):
                    full_path = os.path.join(root, d)
                    matches.append(full_path + "/")

        if not matches:
            return f"在 '{resolved}' 中没有找到匹配 '{pattern}' 的文件。"
        
        # 限制结果数量，避免返回过多
        if len(matches) > 100:
            result = f"找到 {len(matches)} 个匹配 '{pattern}' 的文件/目录 (显示前100个):\n"
            matches = matches[:100]
        else:
            result = f"找到 {len(matches)} 个匹配 '{pattern}' 的文件/目录:\n"
        
        result += "\n".join(f"  {m}" for m in matches)
        return result
    except Exception as e:
        return f"搜索文件时出错: {e}"


@mcp.tool()
def get_file_info(path: str) -> str:
    """
    获取文件或目录的详细信息。
    包括大小、创建时间、修改时间、类型等。
    """
    resolved = resolve_path(path)
    if not resolved.exists():
        return f"错误: 路径不存在 - {resolved}"
    try:
        info = format_file_info(resolved)
        lines = [
            f"路径:     {info['path']}",
            f"名称:     {info['name']}",
            f"类型:     {'目录' if info['is_dir'] else '文件'}",
        ]
        if info['is_file']:
            size = info['size']
            if size < 1024:
                size_str = f"{size} B"
            elif size < 1024 * 1024:
                size_str = f"{size / 1024:.1f} KB"
            else:
                size_str = f"{size / 1024 / 1024:.1f} MB"
            lines.append(f"大小:     {size_str}")
            lines.append(f"扩展名:   {info['extension'] or '(无)'}")
        lines.append(f"创建时间: {info['created']}")
        lines.append(f"修改时间: {info['modified']}")
        return "\n".join(lines)
    except Exception as e:
        return f"获取文件信息时出错: {e}"


@mcp.tool()
def create_directory(path: str) -> str:
    """
    创建新目录。支持递归创建多级目录。
    """
    resolved = resolve_path(path)
    try:
        resolved.mkdir(parents=True, exist_ok=True)
        return f"成功创建目录: {resolved}"
    except Exception as e:
        return f"创建目录时出错: {e}"


@mcp.tool()
def delete_file(path: str) -> str:
    """
    删除指定文件或空目录。
    注意: 此操作不可恢复！只能删除文件或空目录。
    """
    resolved = resolve_path(path)
    if not resolved.exists():
        return f"错误: 路径不存在 - {resolved}"
    try:
        if resolved.is_dir():
            # 只允许删除空目录，防止误删大量文件
            if any(resolved.iterdir()):
                return f"错误: 目录非空，无法删除: {resolved}\n请先手动清空目录内容。"
            resolved.rmdir()
            return f"成功删除目录: {resolved}"
        else:
            resolved.unlink()
            return f"成功删除文件: {resolved}"
    except Exception as e:
        return f"删除时出错: {e}"


@mcp.tool()
def move_file(source: str, destination: str) -> str:
    """
    移动或重命名文件/目录。
    """
    src_resolved = resolve_path(source)
    dst_resolved = resolve_path(destination)
    if not src_resolved.exists():
        return f"错误: 源路径不存在 - {src_resolved}"
    try:
        dst_resolved.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src_resolved), str(dst_resolved))
        return f"成功移动: {src_resolved} -> {dst_resolved}"
    except Exception as e:
        return f"移动文件时出错: {e}"


@mcp.tool()
def copy_file(source: str, destination: str) -> str:
    """
    复制文件或目录到目标位置。
    """
    src_resolved = resolve_path(source)
    dst_resolved = resolve_path(destination)
    if not src_resolved.exists():
        return f"错误: 源路径不存在 - {src_resolved}"
    try:
        dst_resolved.parent.mkdir(parents=True, exist_ok=True)
        if src_resolved.is_dir():
            shutil.copytree(str(src_resolved), str(dst_resolved))
            return f"成功复制目录: {src_resolved} -> {dst_resolved}"
        else:
            shutil.copy2(str(src_resolved), str(dst_resolved))
            return f"成功复制文件: {src_resolved} -> {dst_resolved}"
    except Exception as e:
        return f"复制文件时出错: {e}"


# ============================================================
# 资源 (Resources) - AI 可以直接读取的数据
# ============================================================

@mcp.resource("file://{path}")
def file_resource(path: str) -> str:
    """
    通过 file:// 协议暴露文件内容。
    AI 模型可以直接读取文件内容作为上下文。
    """
    resolved = resolve_path(path)
    if not resolved.is_file():
        return f"文件不存在: {path}"
    try:
        return resolved.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return f"[无法读取二进制文件: {path}]"


@mcp.resource("dir://{path}")
def directory_resource(path: str) -> str:
    """
    通过 dir:// 协议暴露目录列表。
    """
    resolved = resolve_path(path)
    if not resolved.is_dir():
        return f"目录不存在: {path}"
    items = []
    for item in sorted(resolved.iterdir()):
        suffix = "/" if item.is_dir() else ""
        items.append(f"{item.name}{suffix}")
    return "\n".join(items)


# ============================================================
# 运行入口
# ============================================================

def main():
    import sys

    banner = (
        f"=" * 60 + "\n"
        f"  MCP 文件系统服务器\n"
        f"=" * 60 + "\n"
        f"  允许的目录: {', '.join(ALLOWED_DIRECTORIES)}\n"
        f"=" * 60
    )

    # 根据命令行参数选择传输模式
    if len(sys.argv) > 1:
        mode = sys.argv[1].lower()
        if mode == "dev":
            print(banner, file=sys.stderr)
            print("\n启动开发模式...", file=sys.stderr)
            print("运行: npx -y @modelcontextprotocol/inspector", file=sys.stderr)
            mcp.run(transport="sse")
        elif mode == "stdio":
            # stdio 模式 - 所有信息输出到 stderr，stdout 只传 MCP 协议
            print(banner, file=sys.stderr)
            print("\n启动 stdio 模式...", file=sys.stderr)
            mcp.run(transport="stdio")
        else:
            print(f"未知模式: {mode}", file=sys.stderr)
            print("可用模式: dev, stdio (默认: streamable-http)", file=sys.stderr)
            sys.exit(1)
    else:
        # 默认: Streamable HTTP 模式
        print(banner, file=sys.stderr)
        print("\n启动 HTTP 模式...", file=sys.stderr)
        print(f"服务器地址: http://0.0.0.0:8000/mcp", file=sys.stderr)
        mcp.run(transport="streamable-http")


if __name__ == "__main__":
    main()