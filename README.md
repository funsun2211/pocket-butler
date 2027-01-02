# Pocket Butler 🎄

**Live mirror demo:** https://pocket-butler-mirror.pages.dev/
(The original Sprite's $1 free trial has ended, so this mirror runs the same
commands locally in your browser.)

My personal agent for Fly.io Hack-mas. It lives on a Sprite and keeps my notes
and todos in its own little SQLite database. Ask it to remember something, add
a task, or give the morning brief — the brief pulls my GitHub identity through
a Sprites connector, so the token never sits on the Sprite itself.

Built 2026-12-26 (in-window) with AI coding tools (allowed — every Sprite ships
with them) and plain Python stdlib. No keys on the box.

## Run
- CLI demo: `python3 agent.py demo`
- Web UI: `python3 agent.py serve` (PORT env, default 8080)
- Connector: set `SPRITES_GATEWAY_BASE=http://sprite.internal/v1/gateway/github/<connection_id>`
  and the brief shows the real GitHub login; unset = local mock, labelled as demo data.

## Commands
记住 <事> · 待办 <事> · 完成 <编号> · 搜索 <词> · 简报
