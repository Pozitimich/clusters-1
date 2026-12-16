# api/login_page.py
from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

router = APIRouter(tags=["login-page"])

_LOGIN_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>Cosmic Clusters — login</title>
<style>
body { font-family: sans-serif; display: flex; justify-content: center; padding-top: 80px; }
form { display: flex; flex-direction: column; gap: 8px; width: 280px; }
label { display: flex; flex-direction: column; }
button { margin-top: 12px; }
.error { color: red; }
</style>
</head>
<body>
<form id="login-form">
  <h2>Cosmic Clusters — login</h2>
  <label>Session ID
    <input name="session_id" value="__SESSION_ID__" required/>
  </label>
  <label>Login
    <input name="login" required/>
  </label>
  <label>Password
    <input name="password" type="password" required/>
  </label>
  <button type="submit">Log in</button>
  <div class="error" id="error"></div>
</form>
<script>
document.getElementById("login-form").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const fd = new FormData(ev.target);
  const body = {
    session_id: fd.get("session_id"),
    login: fd.get("login"),
    password: fd.get("password"),
  };
  const r = await fetch("/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok) {
    document.getElementById("error").textContent = "Login failed";
    return;
  }
  await r.json();
  window.location.href = `/game/${encodeURIComponent(body.session_id)}`;
});
</script>
</body>
</html>
"""


def _detect_session_id(request: Request) -> str:
    config = getattr(request.app.state, "config", None)
    if config is None:
        return ""
    root = config.sessions_root
    try:
        candidates = [
            p.name for p in root.iterdir()
            if p.is_dir() and not p.name.startswith("_")
        ]
    except FileNotFoundError:
        return ""
    if len(candidates) == 1:
        return candidates[0]
    return ""


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request) -> HTMLResponse:
    session_id = _detect_session_id(request)
    html = _LOGIN_TEMPLATE.replace("__SESSION_ID__", session_id)
    return HTMLResponse(html)