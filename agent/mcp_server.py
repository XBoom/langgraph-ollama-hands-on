"""兼容：请改用 python -m app.mcp.server_docs"""

from app.mcp.server_docs import mcp

if __name__ == "__main__":
    mcp.run(transport="stdio")
