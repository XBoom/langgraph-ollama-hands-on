"""兼容：请改用 python -m app.mcp.server_weather"""

from app.mcp.server_weather import mcp

if __name__ == "__main__":
    mcp.run(transport="stdio")
