"""兼容：python -m agent.demo → app.cli.demo"""

from app.cli.demo import main

if __name__ == "__main__":
    main()
