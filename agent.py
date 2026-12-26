#!/usr/bin/env python3
"""Pocket Butler — personal agent for Fly.io Hack-mas (built 2026-12-26, in-window).

Lives on a Fly Sprite. Remembers notes, tracks todos, gives a morning brief.
The brief pulls GitHub identity through a Sprites connector gateway, so the
GitHub token never sits on the Sprite. Stdlib only, SQLite persistence.

Commands (CLI or POST /chat {"message": "..."}):
  记住 <text>   remember a note
  待办 <text>   add a todo
  完成 <id>     mark todo done
  简报 / brief  morning brief (notes + todos + GitHub identity via connector)
  搜索 <word>   search notes
"""
import json, os, sqlite3, sys, urllib.request
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer

DB = os.environ.get("AGENT_DB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "agent.db"))

def db():
    c = sqlite3.connect(DB)
    c.execute("CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY, text TEXT, day TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY, text TEXT, done INTEGER DEFAULT 0)")
    return c

def remember(text):
    c = db(); c.execute("INSERT INTO notes(text,day) VALUES(?,?)", (text, str(date.today()))); c.commit()
    return f"记下了：{text}"

def add_task(text):
    c = db(); cur = c.execute("INSERT INTO tasks(text) VALUES(?)", (text,)); c.commit()
    return f"待办已加 #{cur.lastrowid}：{text}"

def done_task(tid):
    c = db(); cur = c.execute("UPDATE tasks SET done=1 WHERE id=?", (tid,)); c.commit()
    return f"已完成 #{tid}" if cur.rowcount else f"没找到待办 #{tid}"

def search_notes(word):
    c = db()
    rows = [r[0] for r in c.execute("SELECT text FROM notes WHERE text LIKE ? ORDER BY id DESC", (f"%{word}%",))]
    return "找到：" + ("；".join(rows) if rows else "无")

def connector_github_user():
    """GitHub via Sprites connector gateway. Env SPRITES_GATEWAY_BASE =
    http://sprite.internal/v1/gateway/github/<connection_id>
    No Authorization header: gateway injects the credential, token stays off-box."""
    base = os.environ.get("SPRITES_GATEWAY_BASE")
    if not base:
        return {"mode": "local-mock", "login": "demo-user", "note": "本地演示数据，非真实 GitHub"}
    try:
        req = urllib.request.Request(base.rstrip("/") + "/user", headers={"Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.load(r)
        return {"mode": "sprites-connector", "login": data.get("login")}
    except Exception as e:
        return {"mode": "sprites-connector-error", "login": f"connector 调用失败: {e}"}

def brief():
    c = db()
    notes = [r[0] for r in c.execute("SELECT text FROM notes ORDER BY id DESC LIMIT 5")]
    tasks = [f"#{r[0]} {r[1]}" for r in c.execute("SELECT id,text FROM tasks WHERE done=0 ORDER BY id")]
    gh = connector_github_user()
    lines = [f"今日简报 {date.today()}", f"GitHub 身份（{gh['mode']}）：{gh['login']}"]
    lines.append("待办：" + ("；".join(tasks) if tasks else "无"))
    lines.append("最近记忆：" + ("；".join(notes) if notes else "无"))
    return "\n".join(lines)

def handle(msg):
    msg = msg.strip()
    if msg.startswith("记住 "): return remember(msg[3:])
    if msg.startswith("待办 "): return add_task(msg[3:])
    if msg.startswith("完成 "):
        try: return done_task(int(msg[3:].strip().lstrip("#")))
        except ValueError: return "用法：完成 <待办编号>"
    if msg.startswith("搜索 "): return search_notes(msg[3:])
    if msg in ("简报", "brief"): return brief()
    return "我能做：记住 <事> / 待办 <事> / 完成 <编号> / 搜索 <词> / 简报"

PAGE = """<!doctype html><meta charset=utf-8><title>Pocket Butler</title>
<body style="font-family:system-ui;max-width:640px;margin:40px auto;padding:0 16px">
<h1>🎄 Pocket Butler</h1><p>Fly.io Hack-mas · lives on a Sprite · GitHub via connector, no token on the box</p>
<div id=log style="white-space:pre-wrap;background:#f6f6f6;padding:12px;border-radius:8px;min-height:160px"></div>
<p><input id=m size=48 placeholder="记住 … / 待办 … / 简报"> <button onclick=send()>发送</button></p>
<script>
async function send(){let m=document.getElementById('m');let r=await fetch('/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:m.value})});let d=await r.json();document.getElementById('log').textContent+='你: '+m.value+'\\nButler: '+d.reply+'\\n\\n';m.value='';}
</script></body>"""

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = PAGE.encode()
        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        try: msg = json.loads(self.rfile.read(n) or b"{}").get("message", "")
        except Exception: msg = ""
        body = json.dumps({"reply": handle(msg)}, ensure_ascii=False).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "demo":
        for m in ["记住 喜欢简约高级的设计", "待办 把 Pocket Butler 部署到 Sprite", "简报", "搜索 简约"]:
            print("你:", m); print("Butler:", handle(m)); print("---")
    elif len(sys.argv) > 1 and sys.argv[1] == "serve":
        port = int(os.environ.get("PORT", "8080"))
        print(f"Pocket Butler serving on :{port}")
        HTTPServer(("0.0.0.0", port), Handler).serve_forever()
    else:
        print(handle(" ".join(sys.argv[1:]) or "简报"))
