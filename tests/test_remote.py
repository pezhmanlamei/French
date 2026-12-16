"""The online connector: OAuth sign-in with the learner's password, then MCP over HTTP."""

import base64
import hashlib
import re
import secrets
import sqlite3
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import anyio
import httpx2 as httpx

from french_teacher_fa.remote import HubBackup, build_app, redirect_allowed

PUBLIC = "https://teacher.example.org"
CALLBACK = "https://claude.ai/api/mcp/auth_callback"
INIT = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}},
}
HDRS = {"accept": "application/json, text/event-stream", "content-type": "application/json"}


def test_redirect_allowlist():
    assert redirect_allowed(CALLBACK)
    assert redirect_allowed("http://localhost:3118/callback")
    assert redirect_allowed("http://127.0.0.1:9/callback")
    assert not redirect_allowed("https://evil.example.com/cb")
    assert not redirect_allowed("http://claude.ai/api/mcp/auth_callback")
    assert redirect_allowed("https://my.example.net/cb", {"my.example.net"})


async def _flow(tmp_path: Path):
    app = build_app(password="correct horse", public_url=PUBLIC, data_dir=tmp_path)
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url=PUBLIC) as c:
            # No token: 401 pointing at the protected-resource metadata.
            r = await c.post("/mcp", json=INIT, headers=HDRS)
            assert r.status_code == 401
            assert "resource_metadata=" in r.headers["www-authenticate"]

            r = await c.get("/.well-known/oauth-protected-resource/mcp")
            assert r.json()["resource"] == f"{PUBLIC}/mcp"
            r = await c.get("/.well-known/oauth-authorization-server")
            meta = r.json()
            assert meta["registration_endpoint"] == f"{PUBLIC}/register"

            # A redirect outside Claude is refused at registration.
            r = await c.post("/register", json={"redirect_uris": ["https://evil.example.com/cb"], "token_endpoint_auth_method": "none"})
            assert r.status_code == 400

            r = await c.post(
                "/register",
                json={"redirect_uris": [CALLBACK], "token_endpoint_auth_method": "none", "client_name": "Claude",
                      "grant_types": ["authorization_code", "refresh_token"], "response_types": ["code"]},
            )
            assert r.status_code == 201, r.text
            client_id = r.json()["client_id"]

            verifier = secrets.token_urlsafe(48)
            challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
            r = await c.get(
                "/authorize",
                params={"response_type": "code", "client_id": client_id, "redirect_uri": CALLBACK, "state": "xyz",
                        "code_challenge": challenge, "code_challenge_method": "S256", "resource": f"{PUBLIC}/mcp"},
            )
            assert r.status_code == 302
            login = r.headers["location"]
            assert login.startswith(f"{PUBLIC}/login?req=")
            r = await c.get(login)
            assert r.status_code == 200 and "claude.ai" in r.text
            req = re.search(r'name="req" value="([^"]+)"', r.text).group(1)

            r = await c.post("/login", data={"req": req, "password": "wrong password"})
            assert r.status_code == 401
            r = await c.post("/login", data={"req": req, "password": "correct horse"})
            assert r.status_code == 302
            back = urlparse(r.headers["location"])
            assert f"{back.scheme}://{back.netloc}{back.path}" == CALLBACK
            q = parse_qs(back.query)
            assert q["state"] == ["xyz"]
            # The sign-in link works once.
            r = await c.post("/login", data={"req": req, "password": "correct horse"})
            assert r.status_code == 400

            r = await c.post(
                "/token",
                data={"grant_type": "authorization_code", "code": q["code"][0], "redirect_uri": CALLBACK,
                      "client_id": client_id, "code_verifier": verifier},
            )
            assert r.status_code == 200, r.text
            tok = r.json()
            auth = {**HDRS, "authorization": f"Bearer {tok['access_token']}"}

            r = await c.post("/mcp", json=INIT, headers=auth)
            assert r.status_code == 200, r.text
            assert r.json()["result"]["serverInfo"]["name"] == "french-teacher-fa"
            r = await c.post("/mcp", json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, headers=auth)
            names = {t["name"] for t in r.json()["result"]["tools"]}
            assert {"start_session", "begin_lesson_plan", "check_answers"} <= names
            assert not names & {"speak", "listen", "import_class_export", "get_class_material"}
            r = await c.post(
                "/mcp", json={"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "update_profile", "arguments": {"name": "P"}}},
                headers=auth,
            )
            assert r.status_code == 200 and not r.json()["result"].get("isError"), r.text

            # Refresh rotates: the old refresh token stops working.
            r = await c.post("/token", data={"grant_type": "refresh_token", "refresh_token": tok["refresh_token"], "client_id": client_id})
            assert r.status_code == 200, r.text
            r2 = await c.post("/token", data={"grant_type": "refresh_token", "refresh_token": tok["refresh_token"], "client_id": client_id})
            assert r2.status_code == 400

            r = await c.get("/health")
            assert r.json()["ok"] is True

    # Progress and sign-in records are on disk, tokens only as hashes.
    assert (tmp_path / "teacher.db").exists()
    raw = (tmp_path / "auth.db").read_bytes()
    assert tok["access_token"].encode() not in raw


def test_remote_oauth_and_mcp(tmp_path):
    anyio.run(_flow, tmp_path)


def test_short_password_refused(tmp_path):
    import pytest

    with pytest.raises(ValueError):
        build_app(password="short", public_url=PUBLIC, data_dir=tmp_path)


class FakeApi:
    def __init__(self, store: Path):
        self.store = store
        self.commits = 0

    def create_repo(self, *a, **k):
        self.store.mkdir(exist_ok=True)

    def list_repo_files(self, *a, **k):
        return [p.name for p in self.store.iterdir()]

    def hf_hub_download(self, repo_id, filename, **k):
        return str(self.store / filename)

    def upload_folder(self, *, folder_path, **k):
        self.commits += 1
        for p in Path(folder_path).glob("*.db"):
            (self.store / p.name).write_bytes(p.read_bytes())


def test_backup_and_restore(tmp_path):
    db = tmp_path / "a" / "teacher.db"
    db.parent.mkdir()
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE t(x)")
    conn.execute("INSERT INTO t VALUES (42)")
    conn.commit()

    b = HubBackup.__new__(HubBackup)
    HubBackup.__init__(b, "me/data", "tok", [db])
    b.api = FakeApi(tmp_path / "remote")
    b.api.create_repo()
    assert b.backup_now() is True
    assert b.backup_now() is False  # unchanged: no new commit
    assert b.api.commits == 1

    # A fresh, empty disk gets the data back.
    fresh = tmp_path / "b" / "teacher.db"
    b2 = HubBackup.__new__(HubBackup)
    HubBackup.__init__(b2, "me/data", "tok", [fresh])
    b2.api = b.api
    assert b2.restore() == ["teacher.db"]
    assert sqlite3.connect(fresh).execute("SELECT x FROM t").fetchone()[0] == 42
