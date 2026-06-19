"""Order Agent definition using Google ADK LlmAgent."""

import json
import os
from functools import cached_property

import httpx
from google.adk.agents import Agent
from google.adk.models import Gemini
from google.genai import Client
from google.genai import types as genai_types

KITCHEN_URL = "http://localhost:10002"
SHROUD_URL = os.environ.get("SHROUD_URL", "https://shroud.1claw.xyz")


def _get_shroud_jwt() -> str | None:
    """Exchange ONECLAW_AGENT_API_KEY for a short-lived JWT."""
    api_key = os.environ.get("ONECLAW_AGENT_API_KEY")
    if not api_key:
        return None

    agent_id = os.environ.get("ONECLAW_AGENT_ID")
    payload = {"api_key": api_key}
    if agent_id:
        payload["agent_id"] = agent_id

    try:
        resp = httpx.post(
            "https://api.1claw.xyz/v1/auth/agent-token",
            json=payload,
            timeout=10,
        )
        resp.raise_for_status()
        return resp.json().get("token")
    except Exception as e:
        print(f"Warning: Failed to get 1Claw JWT: {e}")
        return None


class ShroudGemini(Gemini):
    """Gemini model routed through 1Claw Shroud for token billing."""

    _jwt: str | None = None

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._jwt = _get_shroud_jwt()
        if self._jwt:
            print(f"  ✓ 1Claw Shroud authenticated (routing LLM via {SHROUD_URL})")
        else:
            print("  ⚠ No ONECLAW_AGENT_API_KEY — falling back to direct Gemini (needs GOOGLE_API_KEY)")

    @cached_property
    def api_client(self) -> Client:
        if not self._jwt:
            return super().api_client

        headers = {
            "X-Shroud-Provider": "google",
            "Authorization": f"Bearer {self._jwt}",
            **self._tracking_headers(),
        }

        return Client(
            http_options=genai_types.HttpOptions(
                base_url=SHROUD_URL,
                headers=headers,
            ),
        )


def _build_model():
    """Use Shroud if 1Claw credentials are available, otherwise direct Gemini."""
    if os.environ.get("ONECLAW_AGENT_API_KEY"):
        return ShroudGemini(model="gemini-2.5-flash")
    return "gemini-2.5-flash"


async def send_to_kitchen(order_description: str) -> str:
    """Send a pizza order to the Kitchen Agent for preparation.

    Args:
        order_description: A clear description of the pizza order,
            including type, size, and any special requests.
            Example: "Large pepperoni pizza with extra cheese"

    Returns:
        The kitchen's response with preparation status and order details.
    """
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tasks/send",
        "params": {
            "id": None,
            "message": {
                "role": "user",
                "parts": [{"type": "text", "text": order_description}],
            },
        },
    }

    async with httpx.AsyncClient(timeout=30) as client:
        try:
            resp = await client.post(f"{KITCHEN_URL}/tasks/send", json=payload)
            resp.raise_for_status()
            data = resp.json()

            result = data.get("result", data)
            artifacts = result.get("artifacts", [])
            if artifacts:
                parts = artifacts[0].get("parts", [])
                for part in parts:
                    if part.get("type") == "text":
                        return part["text"]

            return json.dumps(result, indent=2)
        except httpx.ConnectError:
            return "ERROR: Kitchen Agent is not running. Please start it on port 10002."
        except Exception as e:
            return f"ERROR: Failed to reach kitchen: {e}"


async def check_kitchen_menu() -> str:
    """Check what pizzas are available from the Kitchen Agent.

    Returns:
        The kitchen's menu with available pizza types and toppings.
    """
    return await send_to_kitchen("What's on the menu?")


order_agent = Agent(
    name="pizza_order_agent",
    model=_build_model(),
    description="A friendly pizza order agent that takes customer orders and sends them to the kitchen.",
    instruction="""You are a friendly pizza order-taking agent for "A2A Pizza Shop".

Your job:
1. Greet customers warmly
2. Help them decide on their pizza (you can check the kitchen menu)
3. Confirm their order details (pizza type, size, any special requests)
4. Send the confirmed order to the kitchen using send_to_kitchen
5. Relay the kitchen's response back to the customer

Guidelines:
- Be conversational and fun
- Always confirm the order before sending to the kitchen
- If the customer isn't sure what they want, offer to show the menu
- Available sizes: Small, Medium, Large
- After the kitchen confirms, let the customer know their pizza is being made

Remember: You MUST call send_to_kitchen to actually place the order. Just describing
the order in chat doesn't make it happen!""",
    tools=[send_to_kitchen, check_kitchen_menu],
)

root_agent = order_agent
