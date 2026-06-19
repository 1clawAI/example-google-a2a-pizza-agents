set dotenv-load

# List available commands
default:
    @just --list

# Start both agents (kitchen + order) with secrets
start:
    node scripts/with-secrets.mjs -- sh -c '\
      (cd packages/python && .venv/bin/python -m agent) &\
      KITCHEN_PID=$!;\
      sleep 1;\
      (cd packages && order_agent/.venv/bin/adk web --port 10001 --a2a order_agent) &\
      ORDER_PID=$!;\
      echo "Both agents running (Kitchen PID=$KITCHEN_PID, Order PID=$ORDER_PID)";\
      echo "Kitchen: http://localhost:10002";\
      echo "Order:   http://localhost:10001";\
      trap "kill $KITCHEN_PID $ORDER_PID 2>/dev/null" EXIT INT TERM;\
      wait'

# Start Kitchen Agent only (python-a2a, port 10002)
start-kitchen:
    node scripts/with-secrets.mjs -- sh -c 'cd packages/python && .venv/bin/python -m agent'

# Start Order Agent only (Google ADK with Web UI, port 10001)
start-order:
    node scripts/with-secrets.mjs -- sh -c 'cd packages && order_agent/.venv/bin/adk web --port 10001 --a2a order_agent'

# Open browser to Order Agent chat UI
chat:
    @echo "Order Agent chat UI: http://localhost:10001"
    @open http://localhost:10001 2>/dev/null || xdg-open http://localhost:10001 2>/dev/null || echo "Visit http://localhost:10001"

# List 1Claw vault + agent UUIDs (needs ONECLAW_API_KEY; use with encrypted secrets)
list-1claw:
    node scripts/with-secrets.mjs -- node scripts/list-1claw-ids.mjs

# List + write first vault + first agent UUID into repo-root .env (ONECLAW_VAULT_ID / ONECLAW_AGENT_ID)
sync-1claw-env:
    node scripts/with-secrets.mjs -- node scripts/list-1claw-ids.mjs --write-env

# Re-bootstrap 1Claw (new vault + agent) — WARNING: backup secrets; see script banner
reset *ARGS:
    node scripts/with-secrets.mjs -- node scripts/reset-1claw-setup.mjs {{ARGS}}

# Plain repo-root .env (NEXT_PUBLIC_* for WalletConnect / Reown client bundle)
#   just env MY_KEY my_value   — or: SECRET_VALUE=x just env MY_KEY
env key value:
    node scripts/secret-add.mjs env {{key}} {{value}}

# Encrypted .env.secrets.encrypted (password prompt; creates file if missing)
enc key value:
    node scripts/secret-add.mjs encrypted {{key}} {{value}}

# 1Claw vault secret (ONECLAW_VAULT_ID + ONECLAW_API_KEY; recipe runs with-secrets)
vault path value:
    node scripts/with-secrets.mjs -- node scripts/secret-add.mjs vault {{path}} {{value}}

# Show deployer + agent address QR codes (reads repo-root .env)
accounts:
    node scripts/show-accounts.mjs

# Generate a deployer wallet (if not already set)
generate:
    node scripts/generate-deployer.mjs
