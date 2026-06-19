"""Entry point: python -m order_agent — starts the Order Agent as an A2A server."""

import os
import warnings

from dotenv import load_dotenv

load_dotenv()

warnings.filterwarnings("ignore", message=".*EXPERIMENTAL.*")


def main():
    port = int(os.environ.get("ORDER_PORT", "10001"))

    from google.adk.a2a.utils.agent_to_a2a import to_a2a
    from .agent import order_agent

    app = to_a2a(order_agent, port=port)

    print(f"🍕 Order Agent (ADK) starting on http://localhost:{port}")
    print(f"   Agent card: http://localhost:{port}/.well-known/agent.json")

    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=port)


if __name__ == "__main__":
    main()
