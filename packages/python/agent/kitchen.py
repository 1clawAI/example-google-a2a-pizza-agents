"""Kitchen Agent — A2A server that receives and fulfills pizza orders."""

import json
import uuid
from datetime import datetime

from python_a2a import A2AServer, AgentCard, AgentSkill, TaskStatus, TaskState
from python_a2a.models.message import Message, MessageRole
from python_a2a.models.content import TextContent


MENU = {
    "margherita": {"base_time": 12, "toppings": ["mozzarella", "tomato sauce", "basil"]},
    "pepperoni": {"base_time": 14, "toppings": ["mozzarella", "tomato sauce", "pepperoni"]},
    "hawaiian": {"base_time": 14, "toppings": ["mozzarella", "tomato sauce", "ham", "pineapple"]},
    "veggie": {"base_time": 15, "toppings": ["mozzarella", "tomato sauce", "peppers", "mushrooms", "onions", "olives"]},
    "meat_lovers": {"base_time": 16, "toppings": ["mozzarella", "tomato sauce", "pepperoni", "sausage", "bacon", "ham"]},
}


class KitchenAgent(A2AServer):
    """Handles pizza preparation tasks received via A2A protocol."""

    def __init__(self):
        agent_card = AgentCard(
            name="Pizza Kitchen Agent",
            description="Receives pizza orders and simulates preparation. Supports standard pizza types and custom orders.",
            url="http://localhost:10002",
            version="1.0.0",
            skills=[
                AgentSkill(
                    id="prepare_pizza",
                    name="Prepare Pizza",
                    description="Accepts a pizza order and prepares it (returns preparation steps and completion status)",
                    tags=["pizza", "cooking", "kitchen"],
                    examples=["Prepare a large pepperoni pizza", "Make two margherita pizzas"],
                ),
                AgentSkill(
                    id="check_menu",
                    name="Check Menu",
                    description="Returns available pizza types and toppings",
                    tags=["menu", "info"],
                    examples=["What pizzas are available?", "Show me the menu"],
                ),
            ],
        )
        super().__init__(agent_card=agent_card)
        self.orders: dict = {}

    def handle_task(self, task):
        """Process incoming pizza order tasks."""
        message_data = task.message or {}

        order_text = self._extract_text(message_data)

        if not order_text:
            task.artifacts = [{"parts": [{"type": "text", "text": "Error: No order text received."}]}]
            task.status = TaskStatus(state=TaskState.FAILED)
            return task

        order_lower = order_text.lower()

        if any(kw in order_lower for kw in ["menu", "available", "what do you have", "options"]):
            response = self._handle_menu_request()
        else:
            response = self._handle_order(order_text)

        task.artifacts = [{"parts": [{"type": "text", "text": response}]}]
        task.status = TaskStatus(state=TaskState.COMPLETED)
        return task

    def handle_message(self, message):
        """Handle direct messages (non-task)."""
        text = ""
        if hasattr(message, "content") and hasattr(message.content, "text"):
            text = message.content.text or ""

        text_lower = text.lower()
        if any(kw in text_lower for kw in ["menu", "available", "what do you have", "options"]):
            response_text = self._handle_menu_request()
        elif text.strip():
            response_text = self._handle_order(text)
        else:
            response_text = "Send me a pizza order or ask for the menu!"

        return Message(
            content=TextContent(text=response_text),
            role=MessageRole.AGENT,
            parent_message_id=getattr(message, "message_id", None),
            conversation_id=getattr(message, "conversation_id", None),
        )

    def _extract_text(self, message_data) -> str:
        """Pull plain text out of various A2A message formats."""
        if isinstance(message_data, dict):
            if "parts" in message_data:
                for part in message_data.get("parts", []):
                    if isinstance(part, dict) and part.get("type") == "text":
                        return part.get("text", "")
            content = message_data.get("content", {})
            if isinstance(content, dict):
                return content.get("text", "")
            if isinstance(content, str):
                return content
        if isinstance(message_data, str):
            return message_data
        return ""

    def _handle_menu_request(self) -> str:
        lines = ["🍕 Pizza Kitchen Menu:", ""]
        for name, info in MENU.items():
            display_name = name.replace("_", " ").title()
            toppings = ", ".join(info["toppings"])
            lines.append(f"  • {display_name} ({info['base_time']} min) — {toppings}")
        lines.append("")
        lines.append("Sizes: Small, Medium, Large")
        lines.append("Custom toppings available on request!")
        return "\n".join(lines)

    def _handle_order(self, order_text: str) -> str:
        """Parse and 'prepare' a pizza order."""
        order_id = str(uuid.uuid4())[:8]
        order_lower = order_text.lower()

        pizza_type = "custom"
        for name in MENU:
            if name.replace("_", " ") in order_lower or name in order_lower:
                pizza_type = name
                break

        size = "medium"
        for s in ["small", "large"]:
            if s in order_lower:
                size = s
                break

        if pizza_type in MENU:
            prep_time = MENU[pizza_type]["base_time"]
            toppings = MENU[pizza_type]["toppings"]
        else:
            prep_time = 18
            toppings = ["custom toppings as requested"]

        self.orders[order_id] = {
            "id": order_id,
            "type": pizza_type,
            "size": size,
            "status": "completed",
            "ordered_at": datetime.now().isoformat(),
        }

        display_type = pizza_type.replace("_", " ").title()
        steps = [
            f"📋 Order #{order_id} received: {size.title()} {display_type} Pizza",
            f"👨‍🍳 Preparation steps:",
            f"  1. Stretching {size} dough...",
            f"  2. Adding sauce and toppings: {', '.join(toppings)}",
            f"  3. Into the oven at 450°F...",
            f"  4. Baking for ~{prep_time} minutes...",
            f"  5. Quality check — looks perfect!",
            f"✅ Order #{order_id} COMPLETE — {size.title()} {display_type} pizza ready for pickup!",
        ]
        return "\n".join(steps)
