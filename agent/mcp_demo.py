"""兼容：python -m agent.mcp_demo → app.cli.mcp_demo"""

import asyncio

from app.cli.mcp_demo import main

if __name__ == "__main__":
    asyncio.run(main())
