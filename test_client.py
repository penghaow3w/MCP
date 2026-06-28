"""
MCP 文件系统服务器 - 快速测试脚本
====================================
通过 MCP Client 连接服务器，测试各个工具和资源是否正常工作。

用法:
  1. 先启动服务器:           python mcp_filesystem_server.py stdio
  2. 另开终端，运行此测试:   python test_client.py
"""

import asyncio
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def test_all():
    # 连接到本地的 stdio MCP 服务器
    server_params = StdioServerParameters(
        command="python",
        args=["mcp_filesystem_server.py", "stdio"],
    )

    print("=" * 60)
    print("  MCP 文件系统服务器 - 功能测试")
    print("=" * 60)

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            # 1. 初始化连接
            print("\n[1/8] 初始化 MCP 连接...")
            await session.initialize()
            print("  ✓ 连接成功")

            # 2. 列出可用工具
            print("\n[2/8] 获取可用工具列表...")
            tools = await session.list_tools()
            print(f"  发现 {len(tools.tools)} 个工具:")
            for tool in tools.tools:
                print(f"    - {tool.name}: {tool.description.split(chr(10))[0]}")

            # 3. 读取当前目录
            print("\n[3/8] 测试 list_directory (读取当前目录)...")
            result = await session.call_tool("list_directory", {"path": "."})
            content = result.content[0].text if result.content else "(无输出)"
            print(f"  {content[:500]}")

            # 4. 获取文件信息
            print("\n[4/8] 测试 get_file_info (查看服务器自身信息)...")
            result = await session.call_tool(
                "get_file_info", {"path": "mcp_filesystem_server.py"}
            )
            content = result.content[0].text if result.content else "(无输出)"
            print(f"  {content}")

            # 5. 读取文件
            print("\n[5/8] 测试 read_file (读取服务器自身)...")
            result = await session.call_tool(
                "read_file", {"path": "mcp_filesystem_server.py"}
            )
            content = result.content[0].text if result.content else "(无输出)"
            print(f"  ✓ 成功读取，共 {len(content)} 字符")

            # 6. 搜索文件
            print("\n[6/8] 测试 search_files (搜索 *.py)...")
            result = await session.call_tool(
                "search_files", {"pattern": "*.py", "path": "."}
            )
            content = result.content[0].text if result.content else "(无输出)"
            print(f"  {content[:300]}")

            # 7. 创建目录并写入文件
            print("\n[7/8] 测试 create_directory + write_file...")
            result = await session.call_tool(
                "create_directory", {"path": "./_mcp_test_temp"}
            )
            print(f"  {result.content[0].text}")
            
            result = await session.call_tool(
                "write_file", {
                    "path": "./_mcp_test_temp/hello.txt",
                    "content": "Hello from MCP! 这是由 AI 创建的文件。\n"
                }
            )
            print(f"  {result.content[0].text}")

            # 验证写入
            result = await session.call_tool(
                "read_file", {"path": "./_mcp_test_temp/hello.txt"}
            )
            content = result.content[0].text if result.content else "(无输出)"
            print(f"  验证读取: {content.strip()}")

            # 8. 清理测试文件
            print("\n[8/8] 清理测试文件...")
            result = await session.call_tool(
                "delete_file", {"path": "./_mcp_test_temp/hello.txt"}
            )
            print(f"  {result.content[0].text}")
            result = await session.call_tool(
                "delete_file", {"path": "./_mcp_test_temp"}
            )
            print(f"  {result.content[0].text}")

            # 列出可用的资源
            print("\n" + "=" * 60)
            print("  资源列表:")
            resources = await session.list_resources()
            for resource in resources.resources:
                print(f"    - {resource.uri}")

            print("\n" + "=" * 60)
            print("  所有测试通过! ✓")
            print("=" * 60)


if __name__ == "__main__":
    try:
        asyncio.run(test_all())
    except KeyboardInterrupt:
        print("\n测试被用户中断")
        sys.exit(0)
    except Exception as e:
        print(f"\n测试失败: {e}")
        sys.exit(1)