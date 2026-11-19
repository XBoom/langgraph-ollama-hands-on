"""兼容：python -m agent.rag_demo → app.cli.rag_demo"""

from app.cli.rag_demo import main

if __name__ == "__main__":
    main()
