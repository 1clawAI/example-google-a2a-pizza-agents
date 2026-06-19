"""Entry point: python -m agent — starts the Kitchen Agent A2A server."""

import os

from dotenv import load_dotenv

load_dotenv()

from python_a2a import run_server

from .kitchen import KitchenAgent


def main():
    port = int(os.environ.get("KITCHEN_PORT", "10002"))
    agent = KitchenAgent()
    print(f"🍕 Kitchen Agent running on http://localhost:{port}")
    print(f"   Agent card: http://localhost:{port}/.well-known/agent.json")
    run_server(agent, host="0.0.0.0", port=port)


if __name__ == "__main__":
    main()
