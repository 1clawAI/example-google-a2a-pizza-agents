# Google A2A Pizza Agents

Two AI agents communicating via [Google's Agent-to-Agent (A2A) protocol](https://github.com/google/A2A) — a pizza ordering demo.

```
┌─────────────┐    A2A JSON-RPC    ┌─────────────────┐
│ Order Agent │ ──────────────────▶ │  Kitchen Agent  │
│  (ADK 2.x)  │ ◀────────────────── │  (python-a2a)   │
└─────────────┘   task completed    └─────────────────┘
     ▲
     │ chat
     ▼
   [User]
```

- **Order Agent** — Built with [Google ADK](https://github.com/google/adk-python). Takes pizza orders via natural language, confirms with the customer, then delegates to the Kitchen Agent via A2A.
- **Kitchen Agent** — Built with [python-a2a](https://pypi.org/project/python-a2a/). Receives preparation tasks, simulates cooking, and returns completion status.

Both agents expose standard A2A agent cards at `/.well-known/agent.json`.

## Prerequisites

- Python 3.11+
- Node.js >= 18
- [just](https://just.systems/man/en/) command runner
- A Gemini API key (`GOOGLE_API_KEY`) or [1Claw](https://1claw.xyz) account with LLM token billing (routes through Shroud)

## Quick Start

```bash
# Install dependencies
npm install
cd packages/python && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && cd ../..
cd packages/order_agent && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && cd ../..

# Configure (pick one)
cp .env.example .env
# Option A: Direct Gemini
echo 'GOOGLE_API_KEY=your-key' >> .env
# Option B: 1Claw Shroud (token billing)
echo 'ONECLAW_AGENT_API_KEY=ocv_...' >> .env

# Start both agents
just start
```

Then open **http://localhost:10001** to chat with the Order Agent.

## Commands

| Command | Description |
|---------|-------------|
| `just start` | Start both agents (Kitchen + Order with ADK web UI) |
| `just start-kitchen` | Kitchen Agent only (port 10002) |
| `just start-order` | Order Agent only (port 10001, with chat UI) |
| `just chat` | Open browser to the Order Agent chat UI |

## Architecture

### Order Agent (`packages/order_agent/`) — port 10001

- Google ADK `Agent` with two tools: `send_to_kitchen` and `check_kitchen_menu`
- Routes LLM calls through [1Claw Shroud](https://1claw.xyz) when `ONECLAW_AGENT_API_KEY` is set (TEE-protected proxy with token billing)
- Falls back to direct Gemini API if no 1Claw credentials
- Served via `adk web` with built-in chat UI + A2A endpoint

### Kitchen Agent (`packages/python/`) — port 10002

- Subclass of `python_a2a.A2AServer`
- Menu: Margherita, Pepperoni, Hawaiian, Veggie, Meat Lovers (Small/Medium/Large)
- Simulates preparation steps and returns order confirmation
- Runs on Flask via the python-a2a HTTP server

## Secrets Management

This project uses [1Claw](https://1claw.xyz) for secrets. Keys are stored in `.env.secrets.encrypted` (AES-256-GCM). The `just start` command decrypts them at runtime via `scripts/with-secrets.mjs`.

For local development without 1Claw, just put `GOOGLE_API_KEY` in your `.env` file.

## License

MIT
