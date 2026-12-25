"""天气 MCP Server（数据层 app.data.weather）。"""

from mcp.server.fastmcp import FastMCP

from app.data.weather import lookup_weather

mcp = FastMCP("hands-on-weather")


@mcp.tool()
def get_weather(city: str) -> str:
    """查询某城市今日天气。离线演示数据：北京 / 上海。

    Args:
        city: 中文城市名，例如 "北京"。
    """
    return lookup_weather(city)


if __name__ == "__main__":
    mcp.run(transport="stdio")
