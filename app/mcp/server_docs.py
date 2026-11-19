"""政策 MCP Server（数据层 app.data.policy）。"""

from mcp.server.fastmcp import FastMCP

from app.data.policy import lookup_policy

mcp = FastMCP("hands-on-docs")


@mcp.tool()
def lookup_docs(topic: str) -> str:
    """按主题查询内部政策知识库（键值查找，非向量检索）。

    Args:
        topic: 'refund' / 'shipping' / 'warranty' 之一。
    """
    return lookup_policy(topic)


if __name__ == "__main__":
    mcp.run(transport="stdio")
