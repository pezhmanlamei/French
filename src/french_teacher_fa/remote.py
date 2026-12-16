"""Run the teacher online, as a custom connector for the Claude apps (phone included).

``french-teacher-fa --remote`` serves the MCP server over Streamable HTTP at ``<public url>/mcp``,
protected by OAuth: when the learner adds the connector in Claude, a small sign-in page asks for
the password they chose (``FRENCH_TEACHER_PASSWORD``). Nobody without it can read or change their
progress. One deployment = one learner; anyone else deploys their own copy.

Data (the learner's SQLite database and the sign-in records) live in ``FRENCH_TEACHER_DATA_DIR``.
Free hosts such as Hugging Face Spaces wipe their disk on every restart, so the data can also be
copied every minute to a private Hugging Face dataset (``FRENCH_TEACHER_BACKUP_REPO`` + ``HF_TOKEN``)
and brought back when the server starts.

Environment:
    FRENCH_TEACHER_PASSWORD     required; at least 8 characters
    FRENCH_TEACHER_PUBLIC_URL   e.g. https://me-french-teacher.hf.space (default on a Space: https://$SPACE_HOST)
    FRENCH_TEACHER_DATA_DIR     where the databases are kept (default ~/.french-teacher-fa)
    FRENCH_TEACHER_BACKUP_REPO  private HF dataset for backups (default on a Space: <owner>/french-teacher-data)
    HF_TOKEN                    a Hugging Face token with write access, needed for backups
    PORT                        default 7860
"""

from __future__ import annotations

import hashlib
import hmac
import html
import logging
import os
import secrets
import shutil
import sqlite3
import tempfile
import threading
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import anyio

from mcp.server.auth.provider import (
    AccessToken,
    AuthorizationCode,
    AuthorizationParams,
    RefreshToken,
    RegistrationError,
    TokenError,
    construct_redirect_uri,
)
from mcp.server.auth.settings import AuthSettings, ClientRegistrationOptions, RevocationOptions
from mcp.shared.auth import OAuthClientInformationFull, OAuthToken
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse, RedirectResponse, Response

log = logging.getLogger("french_teacher_fa.remote")

ACCESS_TTL = 24 * 3600
REFRESH_TTL = 180 * 24 * 3600
CODE_TTL = 300
LOGIN_TTL = 900
MAX_CLIENTS = 200

# Where Claude sends the learner back after sign-in: the hosted apps (web, desktop, phone) use
# claude.ai's callback; Claude Code uses a loopback address on a random port.
ALLOWED_REDIRECT_HOSTS = {"claude.ai", "claude.com"}
LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "[::1]", "::1"}


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def redirect_allowed(uri: str, extra_hosts: set[str] = frozenset()) -> bool:
    p = urlparse(uri)
    host = (p.hostname or "").lower()
    if p.scheme == "https" and (host in ALLOWED_REDIRECT_HOSTS or host in extra_hosts):
        return True
    return p.scheme == "http" and host in LOOPBACK_HOSTS


class PasswordOAuthProvider:
    """A one-learner OAuth authorization server: the 'account' is a password.

    Clients (Claude registers itself with Dynamic Client Registration) and tokens are kept in a
    small SQLite file; tokens are stored only as SHA-256 hashes, so a copied backup cannot be
    used to sign in. Pending sign-ins and authorization codes live in memory (minutes).
    """

    def __init__(self, db_path: str | Path, password: str, public_url: str, extra_redirect_hosts: set[str] = frozenset()):
        if len(password) < 8:
            raise ValueError("FRENCH_TEACHER_PASSWORD must be at least 8 characters.")
        self.public_url = public_url.rstrip("/")
        self._password = password.encode()
        self._extra_hosts = {h.lower() for h in extra_redirect_hosts}
        self.conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS clients (client_id TEXT PRIMARY KEY, info TEXT NOT NULL, created_at REAL);
            CREATE TABLE IF NOT EXISTS tokens (
                token_hash TEXT PRIMARY KEY, kind TEXT NOT NULL, client_id TEXT NOT NULL,
                scopes TEXT NOT NULL, expires_at INTEGER, resource TEXT);
            """
        )
        self.conn.commit()
        self._lock = threading.Lock()
        self._pending: dict[str, tuple[str, AuthorizationParams, float]] = {}
        self._codes: dict[str, AuthorizationCode] = {}
        self._failures: list[float] = []
        self.on_change: Any = None  # called after sign-in records change (to back them up soon)

    def _changed(self) -> None:
        self.conn.commit()
        if self.on_change:
            self.on_change()

    # ----------------------------------------------------------------- clients
    async def get_client(self, client_id: str) -> OAuthClientInformationFull | None:
        row = self.conn.execute("SELECT info FROM clients WHERE client_id = ?", (client_id,)).fetchone()
        return OAuthClientInformationFull.model_validate_json(row[0]) if row else None

    async def register_client(self, client_info: OAuthClientInformationFull) -> None:
        uris = [str(u) for u in client_info.redirect_uris or []]
        bad = [u for u in uris if not redirect_allowed(u, self._extra_hosts)]
        if bad:
            raise RegistrationError("invalid_redirect_uri", f"Redirect URI not allowed for this teacher: {', '.join(bad)}")
        with self._lock:
            n = self.conn.execute("SELECT COUNT(*) FROM clients").fetchone()[0]
            if n >= MAX_CLIENTS:  # keep the oldest half: Claude registers again on a fresh connection
                self.conn.execute(
                    "DELETE FROM clients WHERE client_id IN (SELECT client_id FROM clients ORDER BY created_at LIMIT ?)",
                    (MAX_CLIENTS // 2,),
                )
            self.conn.execute(
                "INSERT OR REPLACE INTO clients(client_id, info, created_at) VALUES (?,?,?)",
                (client_info.client_id, client_info.model_dump_json(), time.time()),
            )
            self._changed()

    # ------------------------------------------------------------------ sign-in
    async def authorize(self, client: OAuthClientInformationFull, params: AuthorizationParams) -> str:
        now = time.time()
        for k, (_, _, t) in list(self._pending.items()):
            if now - t > LOGIN_TTL:
                self._pending.pop(k, None)
        req = secrets.token_urlsafe(24)
        self._pending[req] = (client.client_id or "", params, now)
        return f"{self.public_url}/login?req={req}"

    def _locked_out(self) -> bool:
        now = time.time()
        self._failures = [t for t in self._failures if now - t < 900]
        return len(self._failures) >= 10

    def check_password(self, attempt: str) -> bool:
        ok = hmac.compare_digest(hashlib.sha256(attempt.encode()).digest(), hashlib.sha256(self._password).digest())
        if not ok:
            self._failures.append(time.time())
        return ok

    def pending(self, req: str) -> tuple[str, AuthorizationParams] | None:
        item = self._pending.get(req)
        if not item or time.time() - item[2] > LOGIN_TTL:
            return None
        return item[0], item[1]

    def complete_login(self, req: str) -> str:
        """The password was right: make an authorization code and return the redirect back to Claude."""
        client_id, params, _ = self._pending.pop(req)
        code = secrets.token_urlsafe(32)
        self._codes[code] = AuthorizationCode(
            code=code,
            scopes=params.scopes or [],
            expires_at=time.time() + CODE_TTL,
            client_id=client_id,
            code_challenge=params.code_challenge,
            redirect_uri=params.redirect_uri,
            redirect_uri_provided_explicitly=params.redirect_uri_provided_explicitly,
            resource=params.resource,
            subject="learner",
        )
        return construct_redirect_uri(str(params.redirect_uri), code=code, state=params.state)

    async def load_authorization_code(self, client: OAuthClientInformationFull, authorization_code: str) -> AuthorizationCode | None:
        code = self._codes.get(authorization_code)
        if not code or code.client_id != client.client_id or code.expires_at < time.time():
            return None
        return code

    # ------------------------------------------------------------------- tokens
    def _issue(self, client_id: str, scopes: list[str], resource: str | None) -> OAuthToken:
        access, refresh = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        now = int(time.time())
        with self._lock:
            self.conn.execute("DELETE FROM tokens WHERE expires_at < ?", (now,))
            self.conn.executemany(
                "INSERT INTO tokens(token_hash, kind, client_id, scopes, expires_at, resource) VALUES (?,?,?,?,?,?)",
                [
                    (_hash(access), "access", client_id, " ".join(scopes), now + ACCESS_TTL, resource),
                    (_hash(refresh), "refresh", client_id, " ".join(scopes), now + REFRESH_TTL, resource),
                ],
            )
            self._changed()
        return OAuthToken(
            access_token=access, expires_in=ACCESS_TTL, refresh_token=refresh, scope=" ".join(scopes) or None
        )

    async def exchange_authorization_code(self, client: OAuthClientInformationFull, authorization_code: AuthorizationCode) -> OAuthToken:
        if self._codes.pop(authorization_code.code, None) is None:
            raise TokenError("invalid_grant", "Authorization code already used.")
        return self._issue(client.client_id or "", authorization_code.scopes, authorization_code.resource)

    def _row(self, token: str, kind: str) -> tuple | None:
        row = self.conn.execute(
            "SELECT client_id, scopes, expires_at, resource FROM tokens WHERE token_hash = ? AND kind = ?", (_hash(token), kind)
        ).fetchone()
        if row and row[2] is not None and row[2] < time.time():
            return None
        return row

    async def load_refresh_token(self, client: OAuthClientInformationFull, refresh_token: str) -> RefreshToken | None:
        row = self._row(refresh_token, "refresh")
        if not row or row[0] != client.client_id:
            return None
        return RefreshToken(token=refresh_token, client_id=row[0], scopes=row[1].split(), expires_at=row[2], resource=row[3], subject="learner")

    async def exchange_refresh_token(self, client: OAuthClientInformationFull, refresh_token: RefreshToken, scopes: list[str]) -> OAuthToken:
        with self._lock:  # rotate: the old refresh token stops working
            cur = self.conn.execute("DELETE FROM tokens WHERE token_hash = ? AND kind = 'refresh'", (_hash(refresh_token.token),))
            if cur.rowcount == 0:
                raise TokenError("invalid_grant", "Refresh token already used.")
        return self._issue(client.client_id or "", scopes or refresh_token.scopes, refresh_token.resource)

    async def load_access_token(self, token: str) -> AccessToken | None:
        row = self._row(token, "access")
        if not row:
            return None
        return AccessToken(token=token, client_id=row[0], scopes=row[1].split(), expires_at=row[2], resource=row[3], subject="learner")

    async def revoke_token(self, token: AccessToken | RefreshToken) -> None:
        with self._lock:
            self.conn.execute("DELETE FROM tokens WHERE token_hash = ?", (_hash(token.token),))
            self._changed()

    # ------------------------------------------------------------------- pages
    async def login_page(self, request: Request) -> Response:
        req = request.query_params.get("req") or ""
        if request.method == "POST":
            form = await request.form()
            req = str(form.get("req") or "")
        item = self.pending(req)
        if not item:
            return HTMLResponse(_page("این لینک ورود منقضی شده است. در Claude دوباره روی «Connect» بزنید.", req=None), status_code=400)
        client = await self.get_client(item[0])
        app_name = (client.client_name if client else None) or "Claude"
        back_to = urlparse(str(item[1].redirect_uri)).hostname or ""
        if request.method == "GET":
            return HTMLResponse(_page("", req=req, app=app_name, back_to=back_to))
        if self._locked_out():
            return HTMLResponse(_page("تلاش‌های ناموفق زیاد بود. ۱۵ دقیقه بعد دوباره امتحان کنید.", req=req, app=app_name, back_to=back_to), status_code=429)
        if not self.check_password(str(form.get("password") or "")):
            await anyio.sleep(1)
            return HTMLResponse(_page("رمز درست نیست.", req=req, app=app_name, back_to=back_to), status_code=401)
        return RedirectResponse(self.complete_login(req), status_code=302)


def _page(message: str, req: str | None, app: str = "Claude", back_to: str = "") -> str:
    form = ""
    if req:
        form = f"""
<p>«{html.escape(app)}» می‌خواهد به معلم فرانسهٔ شما وصل شود (بازگشت به <b dir="ltr">{html.escape(back_to)}</b>).
رمزی را که هنگام راه‌اندازی گذاشتید وارد کنید.</p>
<form method="post" action="/login">
  <input type="hidden" name="req" value="{html.escape(req)}">
  <input type="password" name="password" autocomplete="current-password" placeholder="رمز" autofocus required>
  <button type="submit">ورود</button>
</form>"""
    msg = f'<p class="msg">{html.escape(message)}</p>' if message else ""
    return f"""<!DOCTYPE html>
<html lang="fa" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>معلم فرانسه — ورود</title>
<style>
body{{font-family:Vazirmatn,Tahoma,system-ui,sans-serif;max-width:28rem;margin:3rem auto;padding:0 1rem;line-height:1.8;color:#222}}
h1{{font-size:1.3rem}} input,button{{font:inherit;width:100%;padding:.7rem;margin:.4rem 0;box-sizing:border-box;border-radius:.5rem;border:1px solid #bbb}}
button{{background:#1f4e9c;color:#fff;border:0;cursor:pointer}} .msg{{color:#b00020}}
</style></head><body>
<h1>🇫🇷 معلم فرانسه</h1>{msg}{form}
</body></html>"""


# ------------------------------------------------------------------- backups
class HubBackup:
    """Copy the databases to a private Hugging Face dataset and bring them back on start."""

    def __init__(self, repo_id: str, token: str, files: list[Path], interval: float = 60):
        from huggingface_hub import HfApi

        self.repo_id = repo_id
        self.files = files
        self.interval = interval
        self.api = HfApi(token=token)
        self.last_upload: float | None = None
        self.last_error: str | None = None
        self._digest: str | None = None
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def restore(self) -> list[str]:
        """Create the private dataset if needed and download any database missing locally."""
        restored = []
        try:
            self.api.create_repo(self.repo_id, repo_type="dataset", private=True, exist_ok=True)
            remote = set(self.api.list_repo_files(self.repo_id, repo_type="dataset"))
        except Exception as exc:
            self.last_error = f"cannot reach backup dataset {self.repo_id}: {exc}"
            log.error(self.last_error)
            return restored
        for f in self.files:
            if f.exists() or f.name not in remote:
                continue
            try:
                got = self.api.hf_hub_download(self.repo_id, f.name, repo_type="dataset")
                f.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(got, f)
                restored.append(f.name)
            except Exception as exc:
                self.last_error = f"restore of {f.name} failed: {exc}"
                log.error(self.last_error)
        return restored

    def backup_now(self) -> bool:
        """Snapshot every database (consistently, with SQLite's backup API) and upload if anything changed."""
        with tempfile.TemporaryDirectory() as tmp:
            digest = hashlib.sha256()
            for f in self.files:
                if not f.exists():
                    continue
                dst = Path(tmp) / f.name
                src_conn, dst_conn = sqlite3.connect(str(f)), sqlite3.connect(str(dst))
                try:
                    src_conn.backup(dst_conn)
                finally:
                    dst_conn.close()
                    src_conn.close()
                digest.update(f.name.encode() + dst.read_bytes())
            if digest.hexdigest() == self._digest or not any(Path(tmp).iterdir()):
                return False
            try:
                self.api.upload_folder(
                    folder_path=tmp, repo_id=self.repo_id, repo_type="dataset", commit_message="backup", allow_patterns=["*.db"]
                )
            except Exception as exc:
                self.last_error = f"backup failed: {exc}"
                log.error(self.last_error)
                return False
        self._digest = digest.hexdigest()
        self.last_upload = time.time()
        self.last_error = None
        return True

    def soon(self) -> None:
        self._wake.set()

    def _loop(self) -> None:
        while not self._stop.is_set():
            self._wake.wait(self.interval)
            self._wake.clear()
            time.sleep(2)  # let a burst of writes finish
            try:
                self.backup_now()
            except Exception as exc:  # never let the thread die
                self.last_error = f"backup failed: {exc}"
                log.exception("backup failed")

    def start(self) -> None:
        self._thread = threading.Thread(target=self._loop, name="hub-backup", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._wake.set()
        try:
            self.backup_now()
        except Exception:
            log.exception("final backup failed")

    def status(self) -> dict[str, Any]:
        return {
            "repo": self.repo_id,
            "last_upload": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(self.last_upload)) if self.last_upload else None,
            "error": self.last_error,
        }


# ---------------------------------------------------------------------- app
def settings_from_env() -> dict[str, Any]:
    space_host = os.environ.get("SPACE_HOST")
    public = os.environ.get("FRENCH_TEACHER_PUBLIC_URL") or (f"https://{space_host}" if space_host else "")
    owner = os.environ.get("SPACE_AUTHOR_NAME")
    backup_repo = os.environ.get("FRENCH_TEACHER_BACKUP_REPO") or (f"{owner}/french-teacher-data" if owner else "")
    return {
        "password": os.environ.get("FRENCH_TEACHER_PASSWORD", ""),
        "public_url": public.rstrip("/"),
        "backup_repo": backup_repo,
        "hf_token": os.environ.get("HF_TOKEN", ""),
        "extra_redirect_hosts": {h.strip() for h in os.environ.get("FRENCH_TEACHER_REDIRECT_HOSTS", "").split(",") if h.strip()},
    }


def build_app(*, password: str, public_url: str, data_dir: Path, backup: HubBackup | None = None, extra_redirect_hosts: set[str] = frozenset()):
    """The Starlette app: MCP at /mcp behind OAuth, plus /login, /health and a small home page."""
    from .server import create_server
    from .store import Store

    if not public_url.startswith(("https://", "http://localhost", "http://127.0.0.1")):
        raise ValueError("Set FRENCH_TEACHER_PUBLIC_URL to the server's public https:// address.")
    data_dir.mkdir(parents=True, exist_ok=True)
    provider = PasswordOAuthProvider(data_dir / "auth.db", password, public_url, extra_redirect_hosts)
    if backup:
        provider.on_change = backup.soon
    auth = AuthSettings(
        issuer_url=public_url,
        resource_server_url=f"{public_url}/mcp",
        validate_token_resource=False,
        client_registration_options=ClientRegistrationOptions(enabled=True),
        revocation_options=RevocationOptions(enabled=True),
    )
    mcp = create_server(Store(data_dir / "teacher.db"), remote=True, auth_server_provider=provider, auth=auth)

    @mcp.custom_route("/login", methods=["GET", "POST"], include_in_schema=False)
    async def login(request: Request) -> Response:
        return await provider.login_page(request)

    @mcp.custom_route("/health", methods=["GET"], include_in_schema=False)
    async def health(request: Request) -> Response:
        from . import __version__

        return JSONResponse({"ok": True, "version": __version__, "backup": backup.status() if backup else None})

    @mcp.custom_route("/", methods=["GET"], include_in_schema=False)
    async def home(request: Request) -> Response:
        return HTMLResponse(
            _page("", req=None).replace(
                "</h1>",
                f"</h1><p>این سرورِ معلم فرانسه است. در Claude، کانکتور سفارشی با این آدرس اضافه کنید:</p>"
                f'<p dir="ltr"><code>{html.escape(public_url)}/mcp</code></p>',
                1,
            )
        )

    return mcp.streamable_http_app(stateless_http=True, json_response=True, host="0.0.0.0")


def run_remote(host: str = "0.0.0.0", port: int | None = None) -> None:
    import uvicorn

    from .store import default_data_dir

    logging.basicConfig(level=logging.INFO)
    cfg = settings_from_env()
    if not cfg["password"]:
        raise SystemExit("Set FRENCH_TEACHER_PASSWORD (a secret of at least 8 characters) before starting the online teacher.")
    if not cfg["public_url"]:
        raise SystemExit("Set FRENCH_TEACHER_PUBLIC_URL, e.g. https://you-french-teacher.hf.space")
    os.environ.setdefault("FRENCH_TEACHER_AUTOPLAY", "0")
    data_dir = default_data_dir()
    data_dir.mkdir(parents=True, exist_ok=True)
    backup = None
    if cfg["backup_repo"] and cfg["hf_token"]:
        backup = HubBackup(cfg["backup_repo"], cfg["hf_token"], [data_dir / "teacher.db", data_dir / "auth.db"])
        restored = backup.restore()
        log.info("backup dataset %s; restored: %s", cfg["backup_repo"], restored or "nothing")
    else:
        log.warning("No HF_TOKEN / FRENCH_TEACHER_BACKUP_REPO: progress is lost whenever the host wipes its disk.")
    app = build_app(
        password=cfg["password"], public_url=cfg["public_url"], data_dir=data_dir, backup=backup,
        extra_redirect_hosts=cfg["extra_redirect_hosts"],
    )
    if backup:
        backup.start()
    try:
        uvicorn.run(app, host=host, port=port or int(os.environ.get("PORT", "7860")), proxy_headers=True, forwarded_allow_ips="*")
    finally:
        if backup:
            backup.stop()
