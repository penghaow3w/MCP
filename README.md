<div align="center">

# MCP FileSystem Server

**让 AI 模型安全地访问和操作你的本地文件系统**  
**Let AI models securely access and operate your local file system**

[![Python](https://img.shields.io/badge/Python-3.12+-blue.svg)](https://python.org)
[![MCP](https://img.shields.io/badge/MCP-1.28.0-green.svg)](https://github.com/modelcontextprotocol/python-sdk)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

</div>

---

## 🇨🇳 中文说明

### 概述

MCP FileSystem Server 是一个基于 [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) 构建的文件系统服务器。它让 AI 模型（Claude、Cursor 等）能够以安全、标准化的方式读取和操作本地文件。

### 功能特性

| 工具 | 功能 |
|------|------|
| `read_file` | 读取文件内容 |
| `write_file` | 写入/创建文件 |
| `list_directory` | 列出目录内容（含文件大小） |
| `search_files` | 通配符搜索文件 |
| `get_file_info` | 获取文件元信息 |
| `create_directory` | 创建目录 |
| `delete_file` | 删除文件或空目录 |
| `move_file` | 移动/重命名文件或目录 |
| `copy_file` | 复制文件或目录 |

**资源协议:**
- `file://{path}` — 通过资源方式读取文件内容
- `dir://{path}` — 列出目录内容

### 快速开始

```bash
# 安装依赖
pip install "mcp[cli]"

# 启动服务器 (HTTP 模式，默认端口 8000)
python mcp_filesystem_server.py

# 启动服务器 (stdio 模式，用于 Claude Desktop / Cursor)
python mcp_filesystem_server.py stdio

# 启动服务器 (开发模式，配合 MCP Inspector)
python mcp_filesystem_server.py dev
```

### 安全机制

- **目录限制:** 默认只允许访问服务器所在目录，可在 `ALLOWED_DIRECTORIES` 中配置
- **路径验证:** 所有路径经过安全检查，防止目录穿越攻击
- **删除保护:** 非空目录禁止删除，防止误操作

### 配置 Claude Desktop / Cursor

在 MCP 客户端配置文件中添加:

```json
{
  "mcpServers": {
    "filesystem": {
      "command": "python",
      "args": ["path/to/mcp_filesystem_server.py", "stdio"]
    }
  }
}
```

### 项目结构

```
.
├── mcp_filesystem_server.py   # MCP 服务器主程序
├── test_client.py             # 客户端功能测试
└── README.md                  # 本文件
```

---

## 🇬🇧 English

### Overview

MCP FileSystem Server is a file system server built on the [Model Context Protocol (MCP)](https://modelcontextprotocol.io/). It allows AI models (Claude, Cursor, etc.) to securely read and operate local files in a standardized way.

### Features

| Tool | Description |
|------|-------------|
| `read_file` | Read file contents |
| `write_file` | Write / create files |
| `list_directory` | List directory contents (with file sizes) |
| `search_files` | Search files using wildcard patterns |
| `get_file_info` | Get file metadata |
| `create_directory` | Create directories |
| `delete_file` | Delete files or empty directories |
| `move_file` | Move / rename files or directories |
| `copy_file` | Copy files or directories |

**Resource URIs:**
- `file://{path}` — Read file content as a resource
- `dir://{path}` — List directory contents as a resource

### Quick Start

```bash
# Install dependencies
pip install "mcp[cli]"

# Start server (HTTP mode, default port 8000)
python mcp_filesystem_server.py

# Start server (stdio mode, for Claude Desktop / Cursor)
python mcp_filesystem_server.py stdio

# Start server (dev mode, with MCP Inspector)
python mcp_filesystem_server.py dev
```

### Security

- **Directory restriction:** By default, only the server directory is accessible. Configure via `ALLOWED_DIRECTORIES`.
- **Path validation:** All paths are checked against directory traversal attacks.
- **Delete protection:** Non-empty directories cannot be deleted to prevent accidental data loss.

### Configure Claude Desktop / Cursor

Add to your MCP client configuration file:

```json
{
  "mcpServers": {
    "filesystem": {
      "command": "python",
      "args": ["path/to/mcp_filesystem_server.py", "stdio"]
    }
  }
}
```

### Project Structure

```
.
├── mcp_filesystem_server.py   # Main MCP server
├── test_client.py             # Client test script
└── README.md                  # This file
```

---

## 📦 Requirements

- Python 3.12+
- MCP Python SDK (`pip install "mcp[cli]"`)