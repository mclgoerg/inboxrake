"""FastAPI app: JSON API under /api/*, static React bundle everywhere else."""

from __future__ import annotations

import asyncio
import contextvars
import csv
import hashlib
import io
import json
from pathlib import Path
from typing import Literal
from urllib.parse import parse_qsl, urlparse

import logging
import os

from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import (FileResponse, HTMLResponse, JSONResponse,
                               RedirectResponse, StreamingResponse)
from fastapi.staticfiles import StaticFiles
from starlette.background import BackgroundTask
from starlette.concurrency import run_in_threadpool
from starlette.requests import ClientDisconnect
from pydantic import BaseModel, Field, StrictInt

from . import FORMER_ENV
from . import accountcopy
from . import accounts as accountsmod
from . import allaccounts
from . import addresses as addressesmod
from . import addressstore
from . import aifilter
from . import aihelper
from . import aliasservice
from . import assistantplans, assistanttokens
from . import auditlog
from . import auth as authmod
from . import bodyindex
from . import bodylimit
from . import checkin as checkinmod
from . import checkinstore
from . import autoscan as autoscanmod
from . import config as cfgmod
from . import copystore
from . import csvsafe
from . import digest as digestmod
from . import dupstore
from . import demo as demomod
from . import documents
from . import errortext
from . import habits as habitsmod
from . import habitstore
from . import knowledge as knowledgemod
from . import labels as labelsmod
from . import labelstore
from . import knowledgestore
from . import keepsafe as keepsafemod
from . import knownsenders
from . import mailops
from . import mcpserver
from . import mute as mutemod
from . import oauthflow
from . import oauthserver
from . import overview as overviewmod
from . import pastdate
from . import pinstore
from . import removefiles
from . import removejournal
from . import presets as presetsmod
from . import rhythm as rhythmmod
from . import rulecheck as rulecheckmod
from . import rulecheckstore
from . import senderchanges
from . import rules as rulesmod
from . import secretbox
from . import snooze as snoozemod
from . import snoozestore
from . import stats as statsmod
from . import substore
from . import subscriptions
from . import tenants
from . import timemachine
from . import trackers
from . import webguard
from . import yourfolders
from . import unsub
from . import unsubstore
from . import verdictstore
from . import waiting
from . import waitstore
from . import webpush
from . import wrapped
from . import aisort
from . import aisortstore
from .mailops import GROUPINGS

logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S")


class _RedactKnowledgeKeys(logging.Filter):
    """The sender knowledge is never logged. `DELETE /api/knowledge/<key>`
    carries a sender address or a company in its URL, so uvicorn's access
    line is rewritten before it is emitted."""

    PREFIX = "/api/knowledge/"

    def filter(self, record: logging.LogRecord) -> bool:
        args = record.args
        # uvicorn: (client, method, path, http version, status)
        if isinstance(args, tuple) and len(args) >= 3 \
                and isinstance(args[2], str) and args[2].startswith(self.PREFIX) \
                and not args[2].startswith(self.PREFIX + "keep_ai") \
                and not args[2].startswith(self.PREFIX + "forget_ai") \
                and not args[2].startswith(self.PREFIX + "remove_unused"):
            record.args = (*args[:2], self.PREFIX + "<key>", *args[3:])
        return True


class _DropHealthcheck(logging.Filter):
    """The Docker HEALTHCHECK probes GET /api/auth from inside the
    container every minute; that access line is noise. Only the access
    log is filtered, and only for loopback clients."""

    PATH = "/api/auth"

    def filter(self, record: logging.LogRecord) -> bool:
        args = record.args
        # uvicorn: (client, method, path, http version, status)
        if isinstance(args, tuple) and len(args) >= 3 \
                and args[1] == "GET" and args[2] == self.PATH \
                and isinstance(args[0], str) \
                and args[0].rsplit(":", 1)[0] in ("127.0.0.1", "::1"):
            return False
        return True


logging.getLogger("uvicorn.access").addFilter(_RedactKnowledgeKeys())
logging.getLogger("uvicorn.access").addFilter(_DropHealthcheck())

from contextlib import asynccontextmanager


def _sync_session_epoch() -> None:
    """Login settings changed in the environment while we were down (a
    rotated AUTH_PASSWORD, a new OIDC_ALLOWED, ...): end old sessions."""
    authmod.sync_epoch(cfgmod.auth_fingerprint(
        cfgmod.load_server()["auth"]))


def _log_accepted_hosts() -> None:
    """Startup note in no-login mode: the Host names the guard accepts."""
    if cfgmod.load_server()["auth"]["mode"] == "none":
        logging.getLogger("inboxrake.auth").info(
            "no login set - accepting requests for: %s",
            webguard.describe_accepted())


def _warn_open_oidc() -> None:
    """Startup warning: SSO with an empty allow-list admits every account
    at the identity provider."""
    auth_cfg = cfgmod.load_server()["auth"]
    if auth_cfg["mode"] != "oidc":
        return
    log = logging.getLogger("inboxrake.auth")
    if not (auth_cfg.get("oidc", {}).get("allowed") or []):
        log.warning(
            "SSO allow-list is empty - anyone with an account at the "
            "identity provider can sign in and gets their own workspace")
    if not (auth_cfg.get("admin") or "").strip():
        log.warning(
            "no SSO admin is set - restrict the allow-list to one identity for "
            "bootstrap, or set OIDC_ADMIN / enter it in Settings -> Server")


def _check_data_dir() -> None:
    folder = mailops.data_dir_problem()
    if folder is not None:
        logging.getLogger("inboxrake.data").error(
            "Cannot write to %s - nothing can be saved. Give the container's "
            "user ownership of the folder mounted there: "
            "`chown -R 1000:1000 <host folder>` (the image runs as uid 1000), "
            "or start the container with `--user <uid>:<gid>`.", folder)


# Read by the `ports:` line of the old starter compose file, not by the app:
# renaming them in .env alone would move the published port.
_COMPOSE_ONLY_ENV = ("MAILBROOM_BIND", "MAILBROOM_PORT")


def _log_former_env() -> None:
    """Startup hint per MAILBROOM_* setting (backend/__init__.py adopted
    each one where the INBOXRAKE_* name is unset)."""
    log = logging.getLogger("inboxrake.config")
    for old in FORMER_ENV:
        if old in _COMPOSE_ONLY_ENV:
            continue
        new = "INBOXRAKE_" + old[len("MAILBROOM_"):]
        if os.environ.get(new) == os.environ.get(old):
            log.warning("%s still works but is the former name - rename it "
                        "to %s", old, new)
        else:
            log.warning("%s is ignored - %s is set", old, new)


@asynccontextmanager
async def _lifespan(app: FastAPI):
    _log_former_env()
    from . import secretbox
    if not secretbox.enabled():
        logging.getLogger("inboxrake.secrets").warning(
            "INBOXRAKE_SECRET_KEY is not set - IMAP passwords and API keys "
            "are stored in plaintext in /data (they would be readable in "
            "volume backups). Generate a key with `openssl rand -base64 32` "
            "and keep it OUT of the backups.")
    authmod.sync_epoch(cfgmod.auth_fingerprint(
        cfgmod.load_server()["auth"]))
    _log_accepted_hosts()
    _warn_open_oidc()
    _check_data_dir()
    # Show the last scan of every tenant's accounts right away instead of
    # an empty view (safe: moves re-check UIDVALIDITY; undo works by
    # Message-ID).
    for tenant in tenants.known():
        with tenants.use(tenant):
            for name in accountsmod.names():
                mailops.load_snapshot(accountsmod.get(name))
                mailops.load_undo(accountsmod.get(name))
    accountcopy.resume_all()
    removefiles.start_sweep()
    rulesmod.start_scheduler()
    presetsmod.publish()
    digestmod.start_scheduler()
    autoscanmod.start_scheduler()
    subscriptions.start_scheduler()
    waiting.start_scheduler()
    checkinmod.start_scheduler()
    yield

def _app_version() -> str:
    """The release version (version.txt at the repo / image root)."""
    try:
        v = (Path(__file__).resolve().parent.parent
             / "version.txt").read_text().strip()
    except OSError:
        return "0.0.0-dev"
    return v or "0.0.0-dev"


app = FastAPI(title="inboxrake", version=_app_version(),
              docs_url=None, redoc_url=None, lifespan=_lifespan)


@app.exception_handler(RequestValidationError)
async def _validation_error(request: Request, exc: RequestValidationError):
    # FastAPI's default answer echoes the offending body; for the sender
    # knowledge that body is a list of addresses - answer with the stable code.
    if request.url.path.startswith("/api/knowledge"):
        return JSONResponse({"detail": knowledgestore.BAD_REQUEST},
                            status_code=400)
    return await request_validation_exception_handler(request, exc)

STATIC_DIR = Path(os.environ.get(
    "STATIC_DIR", Path(__file__).resolve().parent.parent / "static"))

SESSION_COOKIE = "pmc_session"

# Reachable without a session: the login endpoints themselves plus the
# auth-mode probe the login screen needs.
_PUBLIC_API = {"/api/auth", "/api/login", "/api/logout",
               "/api/oidc/login", "/api/oidc/callback", "/api/version"}


def _session_sub(request: Request) -> str | None:
    return authmod.verify_session(request.cookies.get(SESSION_COOKIE, ""))


def _session_ok(request: Request) -> bool:
    return _session_sub(request) is not None


def _resolve_tenant(mode: str, auth_cfg: dict, sub: str) -> tenants.Tenant:
    """The workspace of a verified session subject. Only OIDC mode is
    multi-tenant; the admin identity claims the pre-tenancy DEFAULT
    workspace, everyone else gets their own directory."""
    if mode != "oidc":
        return tenants.DEFAULT
    admin = (auth_cfg.get("admin") or "").strip().lower()
    if sub.startswith("oidc:"):
        if sub == auth_cfg.get("admin_subject") or sub == admin:
            return tenants.DEFAULT
        # Explicit operator mapping for pre-upgrade email-owned workspaces.
        # Never attach legacy mailboxes merely because an IdP reused an email.
        try:
            bindings = json.loads(os.environ.get("INBOXRAKE_OIDC_LEGACY_BINDINGS", "{}"))
        except ValueError:
            raise HTTPException(503, "INBOXRAKE_OIDC_LEGACY_BINDINGS must be a JSON object; fix the container environment.")
        legacy = bindings.get(sub) if isinstance(bindings, dict) else None
        if isinstance(legacy, str) and legacy:
            return tenants.for_subject(legacy)
        return tenants.for_subject(sub)
    if sub.strip().lower() == admin:
        return tenants.DEFAULT
    return tenants.for_subject(sub)


@app.middleware("http")
async def _auth(request: Request, call_next):
    tenants.activate(tenants.DEFAULT, "")     # per-request baseline
    _request_line.set(f"{request.method} {request.url.path}")

    auth_cfg = cfgmod.load_server()["auth"]
    mode = auth_cfg["mode"]
    if mode == "none":
        return await call_next(request)

    sub = _session_sub(request)
    # A password-mode session ("password" subject) does not carry over
    # into OIDC mode - it has no identity to map to a tenant.
    if mode == "oidc" and sub == "password":
        sub = None
    if sub:
        tenants.activate(_resolve_tenant(mode, auth_cfg, sub), sub)

    # Native login active: the SPA bundle and login endpoints stay public,
    # everything under /api/ needs a session.
    path = request.url.path
    if not path.startswith("/api/") or path in _PUBLIC_API:
        return await call_next(request)
    if sub:
        return await call_next(request)
    return JSONResponse({"detail": "login required"}, status_code=401)


@app.middleware("http")
async def _cross_site_guard(request: Request, call_next):
    # Registered after _auth, so it runs before it. The host check never
    # consults X-Forwarded-Host (a direct client could forge it).
    path = request.url.path
    if cfgmod.load_server()["auth"]["mode"] == "none":
        host = request.headers.get("host", "")
        if not webguard.host_allowed(host):
            if path.startswith("/api/") or path == "/mcp":
                return JSONResponse(
                    {"detail": "host_not_allowed",
                     "host": host[:100]}, status_code=403)
            return HTMLResponse(webguard.blocked_page(host), status_code=403)
    # The MCP endpoint is for programs: a browser page of another origin
    # must not reach it (spec: an invalid Origin gets 403).
    if path == "/mcp" and not webguard.origin_allowed(request.headers):
        return JSONResponse({"detail": "origin_not_allowed"}, status_code=403)
    if webguard.cross_site_write(request.method, path, request.headers):
        return JSONResponse({"detail": "cross_site_request"}, status_code=403)
    return await call_next(request)


@app.middleware("http")
async def _data_dir_guard(request: Request, call_next):
    # Outermost (added last). An unwritable data folder shows up as a bare
    # errno on the first save - in the auth step or an endpoint; answer with
    # the coded text that names the fix. Anything else stays a 500.
    try:
        return await call_next(request)
    except PermissionError:
        if mailops.data_dir_problem() is None:
            raise
        return JSONResponse({"detail": mailops.DATA_NOT_WRITABLE},
                            status_code=503)


def _external_base(request: Request) -> str:
    """Origin as the BROWSER sees it (honours the reverse proxy)."""
    cfg_base = cfgmod.load_config()["auth"]["oidc"].get("redirect_base")
    if cfg_base:
        return cfg_base.rstrip("/")
    proto = request.headers.get("x-forwarded-proto", request.url.scheme)
    host = request.headers.get("x-forwarded-host",
                               request.headers.get("host", ""))
    return f"{proto}://{host}"


def _set_session(resp, request: Request, sub: str):
    secure = _external_base(request).startswith("https://")
    resp.set_cookie(SESSION_COOKIE, authmod.make_session(sub),
                    httponly=True, samesite="lax", secure=secure,
                    max_age=authmod.SESSION_MAX_AGE)


class LoginBody(BaseModel):
    password: str


@app.get("/api/auth")
def get_auth(request: Request):
    """Public probe for the login screen; identity for the header."""
    auth_cfg = cfgmod.load_server()["auth"]
    mode = auth_cfg["mode"]
    sub = _session_sub(request)
    if mode == "oidc" and sub == "password":
        sub = None
    authed = mode == "none" or sub is not None
    out = {"mode": mode, "authed": authed}
    if mode == "oidc" and not authed:
        # the login page names where "Continue with SSO" goes; the host is
        # public anyway (the browser is redirected there)
        try:
            host = urlparse(auth_cfg["oidc"].get("issuer") or "").hostname
        except ValueError:          # a malformed issuer URL
            host = None
        if host:
            out["idp_host"] = host
    if demomod.enabled():
        out["demo"] = True      # the UI disables what the demo can't do
    if authed:
        # The middleware already resolved the tenant for this request.
        out["sub"] = (auth_cfg.get("identity_labels", {}).get(sub, sub)
                      if mode == "oidc" else "")
        out["is_admin"] = tenants.current().is_default
        if mode == "oidc":
            out["identity"] = sub
    return out


_build_id: str | None = None


@app.get("/api/version")
def get_version():
    """Public, unauthenticated: lets an already-open tab/PWA detect that a
    newer frontend build is live (see frontend's update-check poll) without
    depending on the browser ever re-fetching index.html on its own - an
    installed PWA (no service worker here) can otherwise keep a stale app
    shell indefinitely regardless of HTTP caching headers."""
    global _build_id
    if _build_id is None:
        idx = STATIC_DIR / "index.html"
        _build_id = (hashlib.sha256(idx.read_bytes()).hexdigest()[:12]
                     if idx.is_file() else "dev")
    return JSONResponse({"build": _build_id},
                         headers={"Cache-Control": "no-store"})


@app.post("/api/login")
async def post_login(body: LoginBody, request: Request):
    cfg = cfgmod.load_config()
    if cfg["auth"]["mode"] != "password":
        raise HTTPException(400, mailops.LOGIN_PASSWORD_OFF)
    peer = request.client.host if request.client else "?"
    wait = authmod.login_throttle.attempt(peer)   # counts it, before the hash
    if wait:
        # No hash check at all: even the right password waits its turn.
        logging.getLogger("inboxrake.auth").warning(
            "login from %s throttled for another %ds", peer, wait)
        raise HTTPException(
            429, mailops.coded(mailops.LOGIN_THROTTLED, n=-(-wait // 60)),
            headers={"Retry-After": str(wait)})
    # scrypt takes ~100 ms of CPU: keep it off the event loop.
    if not await run_in_threadpool(authmod.verify_password, body.password,
                                   cfg["auth"]["password_hash"]):
        logging.getLogger("inboxrake.auth").warning("failed login from %s", peer)
        await asyncio.sleep(0.5)          # soften brute force
        raise HTTPException(401, mailops.LOGIN_WRONG_PASSWORD)
    authmod.login_throttle.succeeded(peer)
    resp = JSONResponse({"ok": True})
    _set_session(resp, request, "password")
    logging.getLogger("inboxrake.auth").info("password login ok")
    return resp


@app.post("/api/logout")
def post_logout():
    resp = JSONResponse({"ok": True})
    resp.delete_cookie(SESSION_COOKIE)
    return resp


_PKCE_COOKIE = "pmc_oidc_pkce"
# the SSO legs are top-level navigations: a refusal lands on the login page
# as ?login_error=<code> (frontend/src/components/Login.tsx words it)
_LOGIN_ERROR_URL = "/?login_error=%s"


def _login_refused(code: str) -> RedirectResponse:
    """The callback leg ends on the login page with a code - nothing but the
    code is revealed before sign-in; the reason goes to the log."""
    resp = RedirectResponse(_LOGIN_ERROR_URL % code)
    resp.delete_cookie(_PKCE_COOKIE)
    return resp


@app.get("/api/oidc/login")
def get_oidc_login(request: Request):
    cfg = cfgmod.load_config()
    if cfg["auth"]["mode"] != "oidc":
        return _login_refused(mailops.LOGIN_SSO_OFF)
    redirect = _external_base(request) + "/api/oidc/callback"
    verifier = authmod.make_verifier()
    try:
        url = authmod.auth_url(cfg["auth"]["oidc"], redirect,
                               authmod.make_state(), verifier)
    except Exception as exc:
        # opened by a plain link: land on the login page, which words it
        _log_idp_failure(exc, "discovery")
        return RedirectResponse(_LOGIN_ERROR_URL % mailops.IDP_UNAVAILABLE)
    resp = RedirectResponse(url)
    # PKCE verifier for the callback leg. Lax still sends it on the IdP's
    # top-level redirect back to us; it never appears in any URL.
    resp.set_cookie(_PKCE_COOKIE, verifier, httponly=True, samesite="lax",
                    secure=_external_base(request).startswith("https://"),
                    max_age=authmod.STATE_MAX_AGE)
    return resp


@app.get("/api/oidc/callback")
def get_oidc_callback(request: Request, code: str = Query(""),
                      state: str = Query(""), error: str = Query(""),
                      error_description: str = Query("")):
    cfg = cfgmod.load_config()
    if cfg["auth"]["mode"] != "oidc":
        return _login_refused(mailops.LOGIN_SSO_OFF)
    if error:      # the IdP rejected the authorization request
        logging.getLogger("inboxrake.auth").warning(
            "OIDC login rejected by the IdP: %s (%s)",
            error, error_description)
        return _login_refused("sso_rejected")
    if not code or not authmod.verify_state(state):
        return _login_refused("sso_expired")
    redirect = _external_base(request) + "/api/oidc/callback"
    verifier = request.cookies.get(_PKCE_COOKIE, "")
    try:
        claims = authmod.exchange_code(cfg["auth"]["oidc"], redirect, code,
                                       verifier)
    except Exception as exc:
        _log_idp_failure(exc, "token exchange")
        return _login_refused(mailops.IDP_UNAVAILABLE)
    if authmod.email_unverified(claims):
        logging.getLogger("inboxrake.auth").warning(
            "OIDC login refused for %r (email not verified by the IdP)",
            claims.get("email") or claims.get("sub"))
        # a top-level navigation: land on the login page, which words it
        return _login_refused("email_unverified")
    sub = authmod.allowed_subject(claims,
                                  cfg["auth"]["oidc"].get("allowed") or [])
    if not sub:
        logging.getLogger("inboxrake.auth").warning(
            "OIDC login rejected for %r (not in allow-list)",
            claims.get("email") or claims.get("sub"))
        return _login_refused("sso_not_allowed")
    # No admin configured yet: the first allowed identity to sign in
    # claims the pre-tenancy workspace (set OIDC_ADMIN to pin it upfront).
    oidc = cfg["auth"]["oidc"]
    if not cfg["auth"].get("admin") and len(oidc.get("allowed") or []) != 1:
        logging.getLogger("inboxrake.auth").warning(
            "OIDC login refused: no SSO administrator is configured and "
            "the allow-list is not exactly one identity")
        return _login_refused("sso_no_admin")
    identity = authmod.oidc_identity(claims, oidc["issuer"])
    cfgmod.bind_oidc_admin(identity, sub, str(claims.get("sub") or ""))
    if cfgmod.claim_admin(sub):
        logging.getLogger("inboxrake.auth").warning(
            "OIDC admin claimed by %s - this identity now owns the "
            "existing workspace and the server settings", sub)
    # A hosted AI app's consent request is waiting (the cookie authorize set):
    # back to the consent page. A fixed target - no `next` parameter exists.
    resp = RedirectResponse(
        "/#/connect" if request.cookies.get(oauthserver.COOKIE) else "/")
    resp.delete_cookie(_PKCE_COOKIE)          # one roundtrip, one verifier
    _sync_session_epoch()
    _set_session(resp, request, identity)
    logging.getLogger("inboxrake.auth").info("OIDC login ok: %s", sub)
    return resp


# ------------------------------------------------------ IMAP account OAuth
#
# Connecting a mail ACCOUNT to Gmail/Outlook via OAuth, distinct from the
# OIDC login above (that authenticates an Inboxrake user; this authorizes
# XOAUTH2 access to one IMAP account). Requires an existing session - the
# tenant is whatever the middleware already resolved for this request.

_OAUTH_PENDING_COOKIE = "pmc_oauth_pending"


def _oauth_account_imap(account: str) -> dict:
    try:
        return cfgmod.account_imap(account)
    except ValueError as exc:
        raise HTTPException(400, str(exc))


@app.get("/api/oauth/imap/login")
def get_oauth_imap_login(request: Request, account: str = Query(...),
                         provider: str = Query(...)):
    if provider not in oauthflow.PROVIDERS:
        raise HTTPException(400, f"unknown provider {provider!r}")
    im = _oauth_account_imap(account)
    oauth = im.get("oauth") or {}
    client_id = oauth.get("client_id") if oauth.get("provider") == provider \
        else ""
    if not client_id:
        raise HTTPException(
            400, "enter this account's OAuth client ID first")
    redirect = _external_base(request) + "/api/oauth/imap/callback"
    verifier = authmod.make_verifier()
    url = oauthflow.auth_url(provider, client_id, redirect,
                             authmod.make_state(), verifier)
    resp = RedirectResponse(url)
    pending = json.dumps({"account": account, "provider": provider,
                          "verifier": verifier})
    resp.set_cookie(_OAUTH_PENDING_COOKIE, pending, httponly=True,
                    samesite="lax",
                    secure=_external_base(request).startswith("https://"),
                    max_age=authmod.STATE_MAX_AGE)
    return resp


@app.get("/api/oauth/imap/callback")
def get_oauth_imap_callback(request: Request, code: str = Query(""),
                            state: str = Query(""), error: str = Query(""),
                            error_description: str = Query("")):
    if error:
        raise HTTPException(
            502, f"the identity provider rejected the connection: "
                 f"{error_description or error}")
    if not code or not authmod.verify_state(state):
        raise HTTPException(400, "invalid or expired connection attempt - "
                            "try again")
    try:
        pending = json.loads(
            request.cookies.get(_OAUTH_PENDING_COOKIE, "") or "{}")
        account, provider = pending["account"], pending["provider"]
        verifier = pending["verifier"]
    except (json.JSONDecodeError, KeyError):
        raise HTTPException(400, "invalid or expired connection attempt - "
                            "try again")
    im = _oauth_account_imap(account)
    oauth = im.get("oauth") or {}
    client_id = oauth.get("client_id", "")
    client_secret = oauth.get("client_secret", "")
    redirect = _external_base(request) + "/api/oauth/imap/callback"
    try:
        tokens = oauthflow.exchange_code(provider, client_id, client_secret,
                                         redirect, code, verifier)
    except Exception as exc:
        raise HTTPException(502, f"token exchange failed: {exc}")
    cfgmod.save_oauth(account, {"provider": provider, "client_id": client_id,
                                "client_secret": client_secret, **tokens},
                      use=True)
    logging.getLogger("inboxrake.oauth").info(
        "IMAP OAuth connected: account=%r provider=%s", account, provider)
    resp = RedirectResponse("/")
    resp.delete_cookie(_OAUTH_PENDING_COOKIE)
    return resp


@app.post("/api/oauth/imap/device/start")
def post_oauth_imap_device_start(account: str = Query(...)):
    """Microsoft device-code flow, using the server's shared public
    client - no per-user app registration needed."""
    _oauth_account_imap(account)   # 400 on an unknown account
    try:
        info = oauthflow.device_start()
    except Exception as exc:
        raise HTTPException(502, str(exc))
    return {"device_code": info["device_code"],
            "user_code": info["user_code"],
            "verification_uri": info.get("verification_uri")
            or info.get("verification_uri_complete", ""),
            "expires_in": info.get("expires_in", 900),
            "interval": info.get("interval", 5)}


@app.post("/api/oauth/imap/device/poll")
def post_oauth_imap_device_poll(account: str = Query(...),
                                device_code: str = Query(...)):
    _oauth_account_imap(account)
    result = oauthflow.device_poll(device_code)
    if result["status"] == "complete":
        cfgmod.save_oauth(account, {k: v for k, v in result.items()
                                    if k != "status"}, use=True)
        logging.getLogger("inboxrake.oauth").info(
            "IMAP OAuth connected: account=%r provider=microsoft (device "
            "code)", account)
    # The tokens stay on the server: the browser only learns the outcome.
    out = {"status": result["status"]}
    if result.get("error"):
        out["error"] = result["error"]
    return out


@app.post("/api/oauth/imap/disconnect")
def post_oauth_imap_disconnect(account: str = Query(...)):
    _oauth_account_imap(account)
    cfgmod.update_config({"account": account, "imap": {
        "oauth": {"disconnect": True}}})
    return {"ok": True}


class GroupingBody(BaseModel):
    grouping: str = "sender"
    keys: list[str] | None = None    # None = every unrated group (default)
    rerate: bool = False             # with keys: also replace existing verdicts


class DeleteBody(BaseModel):
    grouping: str = "sender"
    keys: list[str] = Field(min_length=1)
    action: str = "trash"          # trash | archive | move | mark_read
    dest: str = ""                 # raw folder name, for action == "move"
    force: bool = False            # trash protected groups anyway
    keep_latest: int | None = Field(None, ge=1)       # keep N newest mails
    older_than_days: int | None = Field(None, ge=1)   # act only past N days
    only_addrs: list[str] | None = None   # act only on mails from these senders
    # a bulk path (the All accounts page) never touches a protected sender,
    # whatever the action; `force` is ignored then
    skip_protected: bool = False


class DeleteMessagesBody(BaseModel):
    items: list[tuple[str, int]] = Field(min_length=1)
    action: str = "trash"
    dest: str = ""
    force: bool = False            # confirmed: act on pinned mails too


class UndoBody(BaseModel):
    index: int = -1
    ident: dict | None = None    # {ts, label, count}: pick by identity
    assistant: bool = False      # an AI assistant's step (its own list)


class NoticeClearBody(BaseModel):
    keys: list[str] | None = None    # clear only a notice with one of these


class AiGroupBody(BaseModel):
    grouping: str = "sender"
    key: str
    offset: int = 0
    limit: int = 200
    # Restrict rating to exactly these (folder, uid) mails instead of the
    # whole group - the detail panel's "rate only what I selected" mode.
    uids: list[tuple[str, int]] | None = None


class UnsubOneBody(AiGroupBody):
    # a bulk path (the All accounts page) leaves a protected sender alone
    skip_protected: bool = False


class UnsubBulkBody(BaseModel):
    grouping: str = "sender"
    keys: list[str] = Field(min_length=1)


class UnsubPreviewBody(BaseModel):
    grouping: str = "sender"
    keys: list[str] = Field(min_length=1)
    single: bool = False           # the detail view's one-sender unsubscribe


class UnsubAckBody(BaseModel):
    addr: str
    done: bool = True              # false = forget the record, try again


def _check_grouping(grouping: str) -> None:
    if grouping not in GROUPINGS:
        raise HTTPException(400, "bad grouping")


def _acc(account: str | None = None):
    """AccountState for ?account=… (None = default); 400 on unknown names."""
    try:
        return accountsmod.get(account)
    except KeyError as exc:
        raise HTTPException(400, str(exc.args[0]))


# "METHOD /path" of the request being served (no query string: it can hold
# folder names), for the server log of `_internal_error`
_request_line: contextvars.ContextVar[str] = contextvars.ContextVar(
    "request_line", default="")


def _log_idp_failure(exc: Exception, step: str) -> None:
    """An unreachable IdP in the public OIDC login legs: the IdP's own error
    text (it can carry the issuer's URL or response body) goes to the log
    only; the browser is sent to the login page with a code."""
    logging.getLogger("inboxrake.auth").error(
        "OIDC %s failed: %s: %s", step, type(exc).__name__, exc,
        exc_info=exc)


def _internal_error(exc: Exception, acc=None) -> HTTPException:
    """The 500 for an exception no handler expected. The full exception goes
    to the server log with the request line; the client only gets a coded,
    generic text (the UI words it) - never `TypeName: message`, which can
    carry the shared AI endpoint, a provider's error text or a data path.
    Kept as they are: a coded refusal, and a RuntimeError's own text (the
    app's plain-English refusals, e.g. "unknown message"; the handlers show
    it as a 409 where they catch it). With `acc` (a handler that talks to
    that account's mail server) a well-known connection or sign-in failure
    gets its own code (mailops.error_text); anything else is
    `internal_error`."""
    log = logging.getLogger("inboxrake.api")
    line = _request_line.get() or "request"
    if mailops.is_coded(str(exc)):
        log.warning("%s refused: %s", line, exc)
        return HTTPException(500, str(exc))
    log.error("%s failed: %s: %s", line, type(exc).__name__, exc,
              exc_info=exc)       # a plain RuntimeError may be a real bug
    if isinstance(exc, RuntimeError):
        return HTTPException(500, str(exc))
    if acc is not None:
        try:
            host = cfgmod.account_imap(acc.name)["host"]
        except Exception:
            host = ""
        return HTTPException(500, mailops.error_text(
            exc, host, mailops.INTERNAL_ERROR))
    if demomod.denied(exc):
        return HTTPException(500, mailops.coded(mailops.NOT_IN_DEMO))
    return HTTPException(500, mailops.coded(mailops.INTERNAL_ERROR))


@app.get("/api/state")
def get_state(account: str | None = Query(None)):
    return mailops.public_state(_acc(account))


@app.post("/api/scan")
def post_scan(account: str | None = Query(None)):
    try:
        mailops.start_scan(_acc(account), push=True)
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))
    return {"ok": True}


# ------------------------------------------------------------- Web Push

class PushKeys(BaseModel):
    p256dh: str = Field(max_length=200)
    auth: str = Field(max_length=100)


class PushSubscribeBody(BaseModel):
    endpoint: str = Field(max_length=2048)
    keys: PushKeys
    lang: str = Field("en", max_length=10)


class PushEndpointBody(BaseModel):
    endpoint: str = Field(max_length=2048)


class PushPresenceBody(PushEndpointBody):
    visible: bool


def _push(fn, *args, **kwargs):
    """Run one Web Push call; its refusals are coded details. The demo
    refuses first (no key is made, nothing is dialled)."""
    if demomod.enabled():
        raise HTTPException(500, mailops.coded(mailops.NOT_IN_DEMO))
    try:
        return fn(*args, **kwargs)
    except webpush.PushError as exc:
        text = str(exc)
        raise HTTPException(
            400 if text == mailops.PUSH_INVALID
            else 404 if text == mailops.PUSH_UNKNOWN else 409, text)


@app.get("/api/push/key")
def get_push_key():
    """The instance's VAPID public key (what the browser subscribes with)."""
    return {"key": _push(webpush.public_key)}


@app.post("/api/push/subscribe")
def post_push_subscribe(body: PushSubscribeBody, request: Request):
    _push(webpush.subscribe, body.endpoint, body.keys.p256dh, body.keys.auth,
          body.lang, request.headers.get("origin", ""))
    return {"ok": True}


@app.post("/api/push/unsubscribe")
def post_push_unsubscribe(body: PushEndpointBody):
    _push(webpush.unsubscribe, body.endpoint)
    return {"ok": True}


@app.post("/api/push/test")
def post_push_test(body: PushEndpointBody):
    """Send the test notification to this device, now."""
    _push(webpush.send_test, body.endpoint)
    return {"ok": True}


@app.post("/api/push/presence")
def post_push_presence(body: PushPresenceBody):
    """The device says whether it is looking at the app (no pushes then)."""
    _push(webpush.set_presence, body.endpoint, body.visible)
    return {"ok": True}


# ------------------------------------------------------------ AI assistants

class AssistantTokenBody(BaseModel):
    name: str = Field(max_length=200)
    accounts: list[str] = Field(max_length=50)
    level: str = Field("read", max_length=20)
    subjects: bool = False
    expires_days: int | None = 90        # 30 / 90 / null = never
    daily_cap: int = assistanttokens.DAILY_CAP_DEFAULT


def _assistants_gate() -> None:
    if demomod.enabled():
        raise HTTPException(500, mailops.coded(mailops.NOT_IN_DEMO))


@app.get("/api/assistants/tokens")
def get_assistant_tokens():
    """This workspace's assistant access tokens (never their secrets), the
    admin cap and the levels a token can have right now."""
    _assistants_gate()
    # proposals of each token still waiting for the user (the token detail)
    waiting: dict[str, int] = {}
    for r in rulesmod.load_rules():
        by = r.get("proposed_by")
        if r.get("origin") == "mcp" and r.get("mode") == "report" \
                and isinstance(by, dict):
            waiting[by.get("token_id", "")] = \
                waiting.get(by.get("token_id", ""), 0) + 1
    return {"tokens": [{**t, "proposals": waiting.get(t["id"], 0)}
                       for t in assistanttokens.list_for(
                           tenants.current().id)],
            "access": cfgmod.assistant_access(),
            "levels": list(assistanttokens.AVAILABLE_LEVELS)}


@app.post("/api/assistants/tokens")
def post_assistant_token(body: AssistantTokenBody):
    """Create a token; the secret is in this answer and nowhere else."""
    _assistants_gate()
    if cfgmod.assistant_access() == "off":
        raise HTTPException(403, mailops.ASSISTANTS_OFF)
    known = accountsmod.names()
    if any(a not in known for a in body.accounts):
        raise HTTPException(400, assistanttokens.BAD_ACCOUNTS)
    try:
        rec, secret = assistanttokens.create(
            tenants.current().id, body.name, body.accounts, body.level,
            body.subjects, body.expires_days, body.daily_cap,
            tenants.current_subject())
    except assistanttokens.TokenError as exc:
        raise HTTPException(400, str(exc))
    for account in rec["accounts"]:
        auditlog.record("assistant_token_created", account=account,
                        label=rec["name"])
    return {"token": rec, "secret": secret}


class AssistantTokenPatch(BaseModel):
    daily_cap: StrictInt


@app.patch("/api/assistants/tokens/{token_id}")
def patch_assistant_token(token_id: str, body: AssistantTokenPatch):
    """Change a token's daily limit (mails it may move per day, 100-10,000);
    the next plan it applies follows it."""
    _assistants_gate()
    try:
        rec = assistanttokens.set_cap(tenants.current().id, token_id,
                                      body.daily_cap)
    except assistanttokens.TokenError as exc:
        raise HTTPException(
            404 if str(exc) == assistanttokens.UNKNOWN else 400, str(exc))
    for account in rec["accounts"]:
        auditlog.record("assistant_token_cap", account=account,
                        label=f"{rec['name']}: {rec['daily_cap']}")
    return {"token": rec}


@app.delete("/api/assistants/tokens/{token_id}")
def delete_assistant_token(token_id: str):
    """Revoke one token: it stops working at once."""
    _assistants_gate()
    try:
        rec = assistanttokens.revoke(tenants.current().id, token_id)
    except assistanttokens.TokenError as exc:
        raise HTTPException(404, str(exc))
    assistantplans.drop_token(token_id)
    if rec.get("kind") == assistanttokens.KIND_OAUTH:
        oauthserver.disconnected(rec, "user")     # a hosted app's grant
    else:
        for account in rec["accounts"]:
            auditlog.record("assistant_token_revoked", account=account,
                            label=rec["name"])
    return {"ok": True}


@app.api_route("/mcp", methods=["GET", "POST", "DELETE", "PUT", "PATCH"],
               include_in_schema=False)
async def mcp_endpoint(request: Request):
    """The MCP endpoint for AI assistants (backend/mcpserver.py). It
    authenticates by bearer token itself: no session cookie counts here."""
    try:
        body = await request.body() if request.method == "POST" else b""
    except ClientDisconnect:        # a chunked body over the limit
        return JSONResponse({"detail": bodylimit.TOO_LARGE},
                            status_code=413)
    reply = await run_in_threadpool(
        mcpserver.handle, request.method, request.headers,
        request.url.query, body, _resolve_tenant)
    headers = {**reply.headers, "Cache-Control": "no-store"}
    if reply.body is None:
        return Response(status_code=reply.status, headers=headers)
    return JSONResponse(reply.body, status_code=reply.status,
                        headers=headers)


# ------------------------------------------------ OAuth for hosted AI apps
#
# backend/oauthserver.py holds the logic; these routes only translate. Every
# one answers a plain 404 unless the admin switched OAuth on and its
# preconditions hold. They sit outside /api/ (so `_auth` lets them through
# and they authenticate themselves) except the consent API, which is a normal
# session route.

def _oauth_response(reply: oauthserver.Reply) -> Response:
    if reply.status == 302:
        resp: Response = RedirectResponse(reply.headers["Location"], 302)
    else:
        resp = JSONResponse(reply.body if reply.body is not None else {},
                            status_code=reply.status,
                            headers=reply.headers)
    if reply.cookie:
        resp.set_cookie(oauthserver.COOKIE, reply.cookie, httponly=True,
                        samesite="lax", max_age=oauthserver.PENDING_TTL,
                        secure=cfgmod.public_url().startswith("https://"))
    elif reply.cookie == "":
        resp.delete_cookie(oauthserver.COOKIE)
    return resp


def _peer(request: Request) -> str:
    return request.client.host if request.client else "?"


@app.get("/.well-known/oauth-protected-resource/mcp", include_in_schema=False)
@app.get("/.well-known/oauth-protected-resource", include_in_schema=False)
def get_oauth_protected_resource():
    return _oauth_response(oauthserver.protected_resource())


@app.get("/.well-known/oauth-authorization-server", include_in_schema=False)
def get_oauth_authorization_server():
    return _oauth_response(oauthserver.authorization_server())


@app.get("/oauth/authorize", include_in_schema=False)
def get_oauth_authorize(request: Request):
    try:
        query = parse_qsl(request.url.query, keep_blank_values=True,
                          max_num_fields=50)
    except ValueError:
        raise HTTPException(400, "bad_request")
    return _oauth_response(oauthserver.authorize(query, _peer(request)))


async def _oauth_form_post(request: Request, handler, *args):
    try:
        body = await request.body()
    except ClientDisconnect:        # a chunked body over the limit
        return JSONResponse({"detail": bodylimit.TOO_LARGE}, status_code=413)
    return _oauth_response(await run_in_threadpool(
        handler, body, request.headers.get("content-type", ""),
        request.headers.get("authorization", ""), _peer(request), *args))


@app.post("/oauth/token", include_in_schema=False)
async def post_oauth_token(request: Request):
    return await _oauth_form_post(request, oauthserver.token, _resolve_tenant)


@app.post("/oauth/revoke", include_in_schema=False)
async def post_oauth_revoke(request: Request):
    return await _oauth_form_post(request, oauthserver.revoke)


class AssistantConnectBody(BaseModel):
    request_id: str = Field(max_length=200)
    approve: bool
    name: str = Field("", max_length=200)
    accounts: list[str] = Field(default_factory=list, max_length=50)
    level: str = Field("read", max_length=20)
    subjects: bool = False
    expires_days: int | None = 90
    daily_cap: int = assistanttokens.DAILY_CAP_DEFAULT


@app.get("/api/assistants/connect")
def get_assistant_connect(request: Request):
    """The consent page's data for the hosted app that sent the user here."""
    return _oauth_response(oauthserver.consent_get(
        request.cookies.get(oauthserver.COOKIE), tenants.current_subject(),
        tenants.current().id, accountsmod.names()))


@app.post("/api/assistants/connect")
def post_assistant_connect(body: AssistantConnectBody, request: Request):
    """The user's decision: where to send the browser next."""
    return _oauth_response(oauthserver.consent_post(
        body.model_dump(), request.cookies.get(oauthserver.COOKIE),
        tenants.current_subject(), tenants.current().id,
        accountsmod.names()))


@app.get("/api/group")
def get_group(grouping: str = Query("sender"), key: str = Query(...),
              account: str | None = Query(None)):
    _check_grouping(grouping)
    return mailops.group_mails(grouping, key, acc=_acc(account))


@app.get("/api/message")
def get_message(folder: str = Query(...), uid: int = Query(...),
                account: str | None = Query(None)):
    acc = _acc(account)
    try:
        return mailops.fetch_message(folder, uid, acc)
    except Exception as exc:
        raise _internal_error(exc, acc)


class MessagesBody(BaseModel):
    items: list[list] = Field(max_length=mailops.MESSAGES_BATCH_MAX)


@app.post("/api/messages")
def post_messages(body: MessagesBody, account: str | None = Query(None)):
    """Several mails' text over one IMAP connection (the conversation
    reader); see mailops.fetch_messages."""
    acc = _acc(account)
    try:
        return {"messages": mailops.fetch_messages(body.items, acc)}
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except Exception as exc:
        raise _internal_error(exc, acc)


class IndexBuildBody(BaseModel):
    rebuild: bool = False


@app.get("/api/index")
def get_index(account: str | None = Query(None)):
    """Local body-search index of the account: mode, whether INBOXRAKE_
    SECRET_KEY allows it, persisted facts (docs, built_ts, usable/reason)
    and the running job's progress."""
    acc = _acc(account)
    with acc.lock:
        job = dict(acc.state["index"])
    return {"mode": cfgmod.account_imap(acc.name).get("body_search"),
            "secret_key_set": secretbox.enabled(),
            **bodyindex.info(acc), "estimate": bodyindex.estimate(acc),
            "estimate_full": bodyindex.estimate(acc, rebuild=True),
            "job": job}


@app.get("/api/trackers")
def get_trackers(account: str | None = Query(None)):
    """Tracker report from the local body index (backend/trackers.py):
    coverage, totals, the senders that track most and their hosts, plus
    what the index panel needs (mode, key, job, estimates)."""
    acc = _acc(account)
    with acc.lock:
        job = dict(acc.state["index"])
    return {**trackers.report(acc),
            "mode": cfgmod.account_imap(acc.name).get("body_search"),
            "secret_key_set": secretbox.enabled(),
            "scanned": acc.state["status"] == "done",
            "estimate_full": bodyindex.estimate(acc, rebuild=True),
            "job": job}


class SubscriptionKeyBody(BaseModel):
    key: str


class SubscriptionHideBody(SubscriptionKeyBody):
    hidden: bool = True


class SubscriptionRemindBody(SubscriptionKeyBody):
    on: bool = True


class SubscriptionKeepBody(SubscriptionKeyBody):
    pinned: bool = True


class SubscriptionSettingsBody(BaseModel):
    body_amounts: bool


@app.get("/api/subscriptions")
def get_subscriptions(account: str | None = Query(None)):
    """The senders that bill you on a schedule (backend/subscriptions.py):
    detected from receipt subjects in the scan index, with the amount from the
    subject (or, opt-in, from the latest receipt's text), the next expected
    receipt and whether the service looks in use. Local, no AI."""
    acc = _acc(account)
    with acc.lock:
        scanned = acc.state["status"] == "done"
    return {"scanned": scanned, **subscriptions.listing(acc)}


@app.get("/api/subscriptions/reminders")
def get_subscription_reminders(account: str | None = Query(None)):
    """Reminders that fired in the last days, for an open page to show once."""
    return {"reminders": subscriptions.recent_reminders(_acc(account))}


def _subscription_action(account, fn):
    acc = _acc(account)
    try:
        return fn(acc)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except Exception as exc:
        raise _internal_error(exc, acc)


# --------------------------------------------------- waiting for a reply

class WaitingKeyBody(BaseModel):
    id: str = Field(min_length=1, max_length=300)


class WaitingNeededBody(WaitingKeyBody):
    needed: bool = True


class WaitingRemindBody(WaitingKeyBody):
    at: int | None = None            # epoch seconds; None cancels


class WaitingSettingsBody(BaseModel):
    # this account's switch (Settings, Account) ...
    watch: bool | None = None
    # ... and the per-user ones (Settings, Notifications)
    notify: bool | None = None
    mode: str | None = None
    days: int | None = None
    subject: bool | None = None


def _waiting_action(account, fn):
    acc = _acc(account)
    try:
        return fn(acc)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except Exception as exc:
        raise _internal_error(exc, acc)


@app.get("/api/waiting")
def get_waiting(account: str | None = Query(None)):
    """The mails you sent that nobody answered (backend/waiting.py): matched
    from the headers of your Sent folder and the scan index, no mail text and
    no AI. Local data: nothing is asked of the mail server."""
    return _waiting_action(account, waiting.listing)


@app.get("/api/waiting/item")
def get_waiting_item(id: str = Query(..., min_length=1, max_length=300),
                     account: str | None = Query(None)):
    """One row's conversation timeline and what opens it."""
    return _waiting_action(account, lambda acc: waiting.detail(acc, id))


@app.post("/api/waiting/needed")
def post_waiting_needed(body: WaitingNeededBody,
                        account: str | None = Query(None)):
    """"No answer needed" (needed: true) / bring the mail back."""
    return _waiting_action(account, lambda acc: waiting.set_needed(
        acc, body.id, body.needed))


@app.post("/api/waiting/remind")
def post_waiting_remind(body: WaitingRemindBody,
                        account: str | None = Query(None)):
    """Remind me about one mail at a time (epoch seconds); `at: null` cancels."""
    return _waiting_action(account, lambda acc: waiting.set_reminder(
        acc, body.id, body.at))


@app.get("/api/waiting/reminders")
def get_waiting_reminders(account: str | None = Query(None)):
    """Reminders that fired in the last days, for an open page to show once."""
    return _waiting_action(account, lambda acc: {
        "reminders": waiting.recent_reminders(acc)})


@app.get("/api/waiting/sender")
def get_waiting_sender(addr: str = Query(..., min_length=1, max_length=320),
                       account: str | None = Query(None)):
    """The mail you are waiting on from this address (the sender pane's one
    line), or `waiting: null`."""
    return _waiting_action(account, lambda acc: {
        "waiting": waiting.for_sender(acc, addr)})


@app.get("/api/waiting/settings")
def get_waiting_settings(account: str | None = Query(None)):
    """This account's switch and the per-user notification settings, without
    a pass."""
    return _waiting_action(account, waiting.settings_view)


@app.post("/api/waiting/settings")
def post_waiting_settings(body: WaitingSettingsBody,
                          account: str | None = Query(None)):
    """`watch`: read the headers of this account's Sent folder (off - the
    default - reads nothing extra and drops the index). `notify`, `mode`,
    `days`, `subject`: when and how a push tells you a reply is overdue."""
    return _waiting_action(account, lambda acc: waiting.set_settings(
        acc, body.watch, body.notify, body.mode, body.days, body.subject))


# ------------------------------------------------------- your addresses

def _address_refusal(exc: Exception) -> HTTPException:
    """A coded refusal of the addresses / alias-service actions: the key,
    the missing service, an unknown address are the caller's to fix (400),
    a service that cannot be reached or answers badly is not (502)."""
    code = str(exc).partition(":")[0]
    unreachable = code in (mailops.ALIAS_UNREACHABLE, mailops.ALIAS_HTTP)
    return HTTPException(502 if unreachable else 400, str(exc))


@app.get("/api/addresses")
def get_addresses(account: str | None = Query(None)):
    """The Your addresses page: every address mail arrived on, its kind,
    who it was given to and whether it leaked (backend/addresses.py)."""
    return addressesmod.report(_acc(account))


@app.get("/api/addresses/summary")
def get_addresses_summary(account: str | None = Query(None)):
    """How many addresses look leaked (the sidebar badge)."""
    return addressesmod.summary(_acc(account))


class AddressBody(BaseModel):
    address: str
    new_alias: bool = False
    to_junk: bool = False
    undo: list[str] | None = None


def _address_action(fn, acc, *args):
    try:
        return fn(acc, *args)
    except aliasservice.AliasError as exc:
        raise _address_refusal(exc)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))
    except Exception as exc:
        raise _internal_error(exc, acc)


@app.post("/api/subscriptions/hide")
def post_subscription_hide(body: SubscriptionHideBody,
                           account: str | None = Query(None)):
    """"Not a subscription" (hidden: true) / bring it back."""
    def run(acc):
        subscriptions.item(acc, body.key)
        substore.set_hidden(body.key, body.hidden, acc.name)
        return {"ok": True, "hidden": body.hidden}
    return _subscription_action(account, run)


@app.post("/api/subscriptions/remind")
def post_subscription_remind(body: SubscriptionRemindBody,
                             account: str | None = Query(None)):
    """Remind me 3 days before the next expected receipt (on / off)."""
    def run(acc):
        subscriptions.item(acc, body.key)
        substore.set_reminder(body.key, body.on, acc.name)
        return {"ok": True, "on": body.on}
    return _subscription_action(account, run)


@app.post("/api/subscriptions/keep")
def post_subscription_keep(body: SubscriptionKeepBody,
                           account: str | None = Query(None)):
    """Keep the receipts: pin them (pinned mails are skipped by bulk actions)."""
    return _subscription_action(account, lambda acc: subscriptions.keep_receipts(
        acc, body.key, body.pinned))


@app.get("/api/subscriptions/settings")
def get_subscription_settings(account: str | None = Query(None)):
    """The opt-in switch alone (Settings), without a detection pass."""
    acc = _acc(account)
    return {"body_amounts": substore.load_account(acc.name)["body_amounts"]}


@app.post("/api/subscriptions/settings")
def post_subscription_settings(body: SubscriptionSettingsBody,
                               account: str | None = Query(None)):
    """The opt-in to read the latest receipt's text for its amount (off by
    default; switching it off forgets the amounts read)."""
    def run(acc):
        substore.set_body_amounts(body.body_amounts, acc.name)
        return {"ok": True, "body_amounts": body.body_amounts}
    return _subscription_action(account, run)


@app.post("/api/subscriptions/amounts")
def post_subscription_amounts(account: str | None = Query(None)):
    """Read the latest receipt of each subscription without a subject amount
    (only with the opt-in on): amount + currency are kept, nothing else."""
    return _subscription_action(account, subscriptions.read_amounts)

@app.post("/api/addresses/retire")
def post_address_retire(body: AddressBody, account: str | None = Query(None)):
    """Retire an alias at the connected alias service (reversible), and
    optionally make a new one for its sender / move the strangers to Junk."""
    return _address_action(addressesmod.retire, _acc(account), body.address,
                           body.new_alias, body.to_junk)


@app.post("/api/addresses/restore")
def post_address_restore(body: AddressBody, account: str | None = Query(None)):
    return _address_action(addressesmod.restore, _acc(account), body.address)


@app.post("/api/addresses/strangers_to_junk")
def post_address_strangers_to_junk(body: AddressBody,
                                   account: str | None = Query(None)):
    return _address_action(addressesmod.strangers_to_junk, _acc(account),
                           body.address)


@app.post("/api/addresses/related")
def post_address_related(body: AddressBody, account: str | None = Query(None)):
    """"Not a leak": the strangers belong to the sender it was given to."""
    return _address_action(addressesmod.mark_related, _acc(account),
                           body.address, body.undo)


class AliasServiceBody(BaseModel):
    service: str
    api_key: str | None = None


@app.get("/api/alias-service")
def get_alias_service():
    """The Settings -> Alias service row: which service, whether a key is
    stored (never the key), the last sync."""
    return aliasservice.status()


@app.put("/api/alias-service")
def put_alias_service(body: AliasServiceBody):
    """Choose the service and / or set the API key, then read the alias list
    (a changed key is tried at once)."""
    before = aliasservice.cached_aliases()
    try:
        aliasservice.configure(body.service, body.api_key)
    except aliasservice.AliasError as exc:
        raise _address_refusal(exc)
    out = aliasservice.refresh() if aliasservice.connected() \
        else aliasservice.status()
    addressesmod.alias_list_changed(before)
    return out


@app.post("/api/alias-service/refresh")
def post_alias_service_refresh():
    """"Check connection": read the alias list again."""
    before = aliasservice.cached_aliases()
    out = aliasservice.refresh()
    addressesmod.alias_list_changed(before)
    return out


@app.delete("/api/alias-service")
def delete_alias_service():
    before = aliasservice.cached_aliases()
    out = aliasservice.disconnect()
    addressesmod.alias_list_changed(before)
    return out


@app.post("/api/index/build")
def post_index_build(body: IndexBuildBody,
                     account: str | None = Query(None)):
    acc = _acc(account)
    if cfgmod.account_imap(acc.name).get("body_search") != "local":
        raise HTTPException(
            400, "set mail-text search to 'local index' (and save) first")
    try:
        bodyindex.start_build(acc, rebuild=body.rebuild)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))
    return {"ok": True}


@app.post("/api/index/delete")
def post_index_delete(account: str | None = Query(None)):
    acc = _acc(account)
    with acc.lock:
        if acc.state["index"]["status"] == "running":
            raise HTTPException(409, "the index is being built")
        acc.state["index"].update(status="idle", progress="", error="",
                                  done=0, total=0)
    bodyindex.drop(acc.name, acc.tenant)
    return {"ok": True}


@app.get("/api/thread")
def get_thread(folder: str = Query(...), uid: int = Query(...),
               account: str | None = Query(None)):
    """The conversation a scanned mail belongs to, oldest first (including
    the user's own replies found in Sent) - see mailops.thread_conversation."""
    acc = _acc(account)
    try:
        return mailops.thread_conversation(folder, uid, acc)
    except RuntimeError as exc:
        raise HTTPException(404, str(exc))
    except Exception as exc:
        raise _internal_error(exc, acc)


@app.post("/api/delete")
def post_delete(body: DeleteBody, account: str | None = Query(None)):
    _check_grouping(body.grouping)
    acc = _acc(account)
    try:
        return mailops.delete_groups(body.grouping, body.keys,
                                     body.action, body.dest, body.force,
                                     body.keep_latest, body.older_than_days,
                                     acc=acc, only_addrs=body.only_addrs,
                                     skip_protected=body.skip_protected)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))
    except Exception as exc:
        raise _internal_error(exc, acc)


@app.post("/api/delete_messages")
def post_delete_messages(body: DeleteMessagesBody,
                         account: str | None = Query(None)):
    acc = _acc(account)
    try:
        return mailops.delete_messages([list(i) for i in body.items],
                                       body.action, body.dest, acc=acc,
                                       force=body.force)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))
    except Exception as exc:
        raise _internal_error(exc, acc)


class PinBody(BaseModel):
    folder: str
    uid: int
    pinned: bool = True


@app.post("/api/pin")
def post_pin(body: PinBody, account: str | None = Query(None)):
    """Pin/unpin ONE mail ("Protect this mail"): a pinned mail is skipped by
    every bulk action, rule and AI pick. Stored per account by Message-ID."""
    acc = _acc(account)
    try:
        return mailops.set_pin(body.folder, body.uid, body.pinned, acc)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except Exception as exc:
        raise _internal_error(exc, acc)


class PinGroupBody(BaseModel):
    grouping: str
    key: str
    pinned: bool = True


@app.post("/api/pin_group")
def post_pin_group(body: PinGroupBody, account: str | None = Query(None)):
    """Pin/unpin every mail currently in one group."""
    _check_grouping(body.grouping)
    acc = _acc(account)
    try:
        return mailops.set_group_pin(body.grouping, body.key, body.pinned,
                                     acc)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except Exception as exc:
        raise _internal_error(exc, acc)


class PinMailsBody(BaseModel):
    items: list[tuple[str, int]] = Field(min_length=1,
                                         max_length=keepsafemod.MAX_ITEMS)
    pinned: bool = True


@app.post("/api/pin_mails")
def post_pin_mails(body: PinMailsBody, account: str | None = Query(None)):
    """Pin/unpin several mails ([folder, uid] pairs): "Protect these N" of
    one kind of a sender's mail. Like /api/pin_group for a chosen set."""
    acc = _acc(account)
    try:
        return mailops.set_mail_pins([list(i) for i in body.items],
                                     body.pinned, acc)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except Exception as exc:
        raise _internal_error(exc, acc)


class SnoozeBody(BaseModel):
    grouping: str = "sender"
    keys: list[str] | None = Field(None, max_length=50000)   # groups ...
    items: list[tuple[str, int]] | None = Field(None, max_length=5000)  # ... or mails
    until: int                      # epoch seconds, from the browser's clock
    unread_only: bool = True        # groups: only their unread mails


@app.post("/api/snooze")
def post_snooze(body: SnoozeBody, account: str | None = Query(None)):
    """Not now: move the unread mails of groups (`keys`) or exact mails
    (`items`) into the account's Snoozed folder until `until`; they come back
    unread. A background move job with an Undo step; pinned mails and (in a
    group or a selection) protected senders' mails are skipped and counted."""
    _check_grouping(body.grouping)
    if bool(body.keys) == bool(body.items):
        raise HTTPException(400, "give keys or items")
    acc = _acc(account)
    try:
        if body.keys:
            return snoozemod.snooze_groups(
                acc, body.grouping, body.keys, body.until,
                unread_only=body.unread_only)
        return snoozemod.snooze_items(
            acc, [list(i) for i in body.items], body.until)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))
    except Exception as exc:
        raise _internal_error(exc, acc)


class SnoozeBatchBody(BaseModel):
    key: str = Field(max_length=254)          # the sender's address
    slot: Literal["weekly", "daily", "off"]
    tz: str = Field("", max_length=64)        # the user's IANA time zone
    label: str = Field("", max_length=100)


@app.post("/api/snooze/batch")
def post_snooze_batch(body: SnoozeBatchBody,
                      account: str | None = Query(None)):
    """Deliver the NEW mail of one sender once a day / a week ("off" returns
    what is held and stops)."""
    acc = _acc(account)
    try:
        return snoozemod.set_batch(acc, body.key, body.slot, body.tz,
                                   body.label)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))
    except Exception as exc:
        raise _internal_error(exc, acc)


@app.get("/api/snoozed")
def get_snoozed(account: str | None = Query(None)):
    """The Snoozed page: batches and snoozed mails (see snooze.listing)."""
    acc = _acc(account)
    try:
        return snoozemod.listing(acc)
    except Exception as exc:
        raise _internal_error(exc, acc)


class SnoozeBackBody(BaseModel):
    msgids: list[str] = Field(default_factory=list, max_length=5000)
    batch: str = Field("", max_length=254)    # a batch: everything it holds
    addr: str = Field("", max_length=254)     # a sender: all of its snoozed mail


@app.post("/api/snoozed/back")
def post_snoozed_back(body: SnoozeBackBody,
                      account: str | None = Query(None)):
    """Back now: return snoozed mails (named, or a batch's) to where they
    were, unread."""
    acc = _acc(account)
    ids = set(body.msgids)
    if body.batch or body.addr:
        ids |= {m for m, r in snoozestore.load_account(acc.name)["mails"]
                .items() if (body.batch and r["batch"] == body.batch)
                or (body.addr and r["addr"] == body.addr)}
    if not ids:
        raise HTTPException(400, "nothing named")
    try:
        return snoozemod.release(acc, ids)
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))
    except Exception as exc:
        raise _internal_error(exc, acc)


class KeepSafeBody(BaseModel):
    """The mails a Trash move would act on: a selection (`items`) or groups
    (`grouping` + `keys` and the move's retention / sender limits)."""
    items: list[tuple[str, int]] | None = Field(None, max_length=keepsafemod.MAX_ITEMS)
    role: Literal["junk", "trash"] | None = None   # items live in that folder
    grouping: str = "sender"
    keys: list[str] = []
    keep_latest: int | None = Field(None, ge=1)
    older_than_days: int | None = Field(None, ge=1)
    only_addrs: list[str] | None = None
    classes: list[str] = []          # /api/keepsafe/pin: the ticked groups

    def scope(self) -> dict:
        if self.items is not None:
            return {"items": [list(i) for i in self.items],
                    "role": self.role}
        return {"grouping": self.grouping, "keys": self.keys,
                "keep_latest": self.keep_latest,
                "older_than_days": self.older_than_days,
                "only_addrs": self.only_addrs}


@app.post("/api/keepsafe/check")
def post_keepsafe_check(body: KeepSafeBody, account: str | None = Query(None)):
    """Which of the mails a Trash move would act on look worth keeping
    (invoices, bookings, contracts, job applications): the confirm's green
    box. Metadata only; read-only."""
    if body.items is None:
        _check_grouping(body.grouping)
    acc = _acc(account)
    try:
        return keepsafemod.check(body.scope(), acc)
    except Exception as exc:
        raise _internal_error(exc, acc)


@app.post("/api/keepsafe/pin")
def post_keepsafe_pin(body: KeepSafeBody, account: str | None = Query(None)):
    """Pin the keep-safe mails of the ticked classes before the move, so the
    move skips them (the existing pinned-mail mechanism)."""
    if body.items is None:
        _check_grouping(body.grouping)
    acc = _acc(account)
    try:
        return keepsafemod.pin(body.scope(), body.classes, acc)
    except Exception as exc:
        raise _internal_error(exc, acc)


@app.post("/api/ai")
def post_ai(body: GroupingBody, account: str | None = Query(None)):
    _check_grouping(body.grouping)
    acc = _acc(account)
    try:
        aihelper.start_group_review(body.grouping, acc, body.keys,
                                    rerate=body.rerate)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))
    return {"ok": True}


class AiFilterBody(BaseModel):
    text: str = Field(max_length=2000)        # the real cap (300) is a coded 400
    lang: str = "en"


@app.post("/api/ai/filter")
def post_ai_filter(body: AiFilterBody, account: str | None = Query(None)):
    """Write a filter query from a sentence (see aifilter.py): only the
    sentence, the filter syntax and the tag names go to the AI provider.
    Changes nothing, needs no scan, logs no text."""
    _acc(account)
    try:
        return aifilter.suggest(body.text, body.lang)
    except aifilter.FilterError as exc:
        raise HTTPException(400, exc.code)
    except Exception as exc:
        raise _internal_error(exc)


@app.get("/api/ai_sort/estimate")
def get_ai_sort_estimate(account: str | None = Query(None)):
    """What AI sorting of the Other row would send and cost (nothing is sent)."""
    return aisort.estimate(_acc(account))


@app.post("/api/ai_sort")
def post_ai_sort(account: str | None = Query(None)):
    """Ask the AI to sort the senders the rules left in Other (a manual,
    billed action; see aisort.py)."""
    try:
        return aisort.start_sort(_acc(account))
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))


@app.post("/api/ai_sort/clear")
def post_ai_sort_clear(account: str | None = Query(None)):
    """Remove every AI answer: the senders return to where the rules put them."""
    try:
        return aisort.clear(_acc(account))
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))


# ------------------------------------------------ private sender knowledge
# Per tenant, shared by all its accounts (backend/knowledge.py). Refusals are
# stable codes (knowledgestore.*) - never a message naming a key.

def _knowledge_refusal(exc: knowledgestore.KnowledgeError) -> HTTPException:
    busy = exc.code in (knowledgestore.AI_RUNNING, knowledgestore.UNSCANNED)
    return HTTPException(409 if busy else 400, exc.code)


@app.get("/api/knowledge")
def get_knowledge():
    """Every entry with what it does right now (matching senders, row, why
    it has no effect)."""
    return knowledgemod.listing()


@app.put("/api/knowledge")
def put_knowledge(body: dict):
    """File one entry ({key, kind, note?}), many ({entries: [...]}), and / or
    remove some ({remove: [...]}) in one atomic request. Returns `previous`
    (what an Undo restores)."""
    try:
        return knowledgemod.put(body)
    except knowledgestore.KnowledgeError as exc:
        raise _knowledge_refusal(exc)


@app.delete("/api/knowledge/{key:path}")
def delete_knowledge(key: str):
    try:
        return knowledgemod.forget(key)
    except knowledgestore.KnowledgeError as exc:
        raise _knowledge_refusal(exc)


@app.post("/api/knowledge/keep_ai")
def post_knowledge_keep_ai(body: dict, account: str | None = Query(None)):
    """Keep chosen cached AI answers of one account ({keys: [...]} or
    {all: true}): they move into the knowledge as `src: "ai"`."""
    try:
        return knowledgemod.keep_ai(_acc(account), body.get("keys"),
                                    body.get("all") is True)
    except knowledgestore.KnowledgeError as exc:
        raise _knowledge_refusal(exc)


@app.post("/api/knowledge/forget_ai")
def post_knowledge_forget_ai():
    """Remove every kept AI answer; the user's own filings stay."""
    try:
        return knowledgemod.forget_ai()
    except knowledgestore.KnowledgeError as exc:
        raise _knowledge_refusal(exc)


@app.post("/api/knowledge/remove_unused")
def post_knowledge_remove_unused():
    """Remove entries no sender matches - only when every account is scanned."""
    try:
        return knowledgemod.remove_unused()
    except knowledgestore.KnowledgeError as exc:
        raise _knowledge_refusal(exc)


# ------------------------------------------------------- sender labels
# The user's own verdict / tags per sender (backend/labels.py); per account.
# Refusals are stable codes (labelstore.*) - never a message naming a sender.

def _label_refusal(exc: labelstore.LabelError) -> HTTPException:
    busy = exc.code in (labelstore.UNSCANNED, labelstore.SCAN_RUNNING)
    return HTTPException(409 if busy else 400, exc.code)


@app.get("/api/labels")
def get_labels(key: str = Query(...), account: str | None = Query(None)):
    """One sender's labels now, what automatic would be, tag suggestions."""
    try:
        return labelsmod.detail(_acc(account), key)
    except labelstore.LabelError as exc:
        raise _label_refusal(exc)


@app.put("/api/labels")
def put_labels(body: dict, account: str | None = Query(None)):
    """Set / clear one sender's verdict and / or tags ({key, verdict?, tags?}
    - null = automatic - or {key, reset: true}); returns the new detail."""
    try:
        return labelsmod.put(_acc(account), body)
    except labelstore.LabelError as exc:
        raise _label_refusal(exc)


@app.post("/api/ai_group")
def post_ai_group(body: AiGroupBody, account: str | None = Query(None)):
    _check_grouping(body.grouping)
    acc = _acc(account)
    try:
        return aihelper.ai_group(body.grouping, body.key,
                                 body.offset, body.limit, acc,
                                 only=set(body.uids) if body.uids else None)
    except ValueError as exc:              # e.g. monthly budget reached
        raise HTTPException(400, str(exc))
    except Exception as exc:
        raise _internal_error(exc)


@app.post("/api/unsubscribe")
def post_unsubscribe(body: UnsubOneBody, account: str | None = Query(None)):
    _check_grouping(body.grouping)
    acc = _acc(account)
    try:
        return unsub.unsubscribe(body.grouping, body.key, acc,
                                 skip_protected=body.skip_protected)
    except Exception as exc:
        # a failed unsubscribe is a handled outcome: the code is the detail
        # (the UI words it); never raw exception text
        code = unsub.classify(exc)
        if code == mailops.UNSUB_FAILED:
            logging.getLogger("inboxrake.unsub").exception(
                "unsubscribe failed unexpectedly")
            raise HTTPException(500, code)
        raise HTTPException(400, code)


@app.post("/api/unsubscribe_bulk")
def post_unsubscribe_bulk(body: UnsubBulkBody,
                          account: str | None = Query(None)):
    """Unsubscribe from every sender of the selected groups, in the
    background (see unsub.start_bulk)."""
    _check_grouping(body.grouping)
    acc = _acc(account)
    try:
        return unsub.start_bulk(body.grouping, body.keys, acc)
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))
    except Exception as exc:
        raise _internal_error(exc, acc)


@app.post("/api/unsubscribe/preview")
def post_unsubscribe_preview(body: UnsubPreviewBody,
                             account: str | None = Query(None)):
    """How each sender of these groups would be unsubscribed (nothing is
    sent): the unsubscribe sheet's list. See unsub.preview."""
    _check_grouping(body.grouping)
    acc = _acc(account)
    try:
        return unsub.preview(body.grouping, body.keys, acc, body.single)
    except Exception as exc:
        code = unsub.classify(exc)
        if code == mailops.UNSUB_FAILED:
            logging.getLogger("inboxrake.unsub").exception(
                "unsubscribe preview failed unexpectedly")
            raise HTTPException(500, code)
        raise HTTPException(400, code)


@app.get("/api/unsubscribe/results")
def get_unsubscribe_results(account: str | None = Query(None)):
    """Per-sender outcomes of the newest bulk unsubscribe run."""
    return unsub.last_results(_acc(account))


@app.post("/api/unsubscribe/ack")
def post_unsubscribe_ack(body: UnsubAckBody,
                         account: str | None = Query(None)):
    """Confirm a sender whose unsubscribe needed a manual page, or (with
    done=false) forget a record so the sender can be tried again."""
    acc = _acc(account)
    if not body.addr.strip():
        raise HTTPException(400, "addr required")
    if body.done:
        return unsub.acknowledge(body.addr, acc)
    return unsub.forget(body.addr, acc)


@app.post("/api/attachments")
def post_attachments(account: str | None = Query(None)):
    """Start the lazy attachment analysis (BODYSTRUCTURE pass)."""
    try:
        mailops.start_att_scan(_acc(account))
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))
    return {"ok": True}


@app.get("/api/attachments")
def get_attachments(account: str | None = Query(None)):
    return mailops.attachments_list(acc=_acc(account))


@app.get("/api/attachments/summary")
def get_attachments_summary(account: str | None = Query(None)):
    return mailops.attachments_summary(acc=_acc(account))


class RemoveFilesBody(BaseModel):
    """Keep the mail, remove the file: the mails (folder, uid) and the files
    (name + size, as the attachment list shows them) to take out of them."""
    items: list[tuple[str, int]] = Field(
        min_length=1, max_length=removefiles.ITEMS_MAX)
    files: list[dict] = Field(min_length=1, max_length=removefiles.FILES_MAX)
    confirm: int = 0                 # the number of mails the confirm named
    lang: str = Field("en", max_length=8)   # the language of the note in a mail


def _removal(acc, call, *args):
    """A removal call: its refusals come back as a coded `refused` (409),
    anything unexpected is the usual 500."""
    try:
        out = call(acc, *args)
    except Exception as exc:
        raise _internal_error(exc, acc)
    if isinstance(out, dict) and out.get("refused"):
        raise HTTPException(409, out["refused"])
    return out


@app.post("/api/attachments/remove/check")
def post_remove_check(body: RemoveFilesBody, account: str | None = Query(None)):
    """What taking the files out of the mails would do (nothing is changed):
    the numbers for the confirm, the mails that stop it (pinned / protected),
    the ones that would stay as they are and why, the Keep-safe ones."""
    return _removal(_acc(account), removefiles.check, body.items, body.files)


@app.post("/api/attachments/remove")
def post_remove_files(body: RemoveFilesBody, account: str | None = Query(None)):
    """Take the files out of the mails and keep the mails: one background
    job that copies each mail without them, checks the copy and only then
    moves the original to Trash (one Undo step puts it all back)."""
    return _removal(_acc(account), removefiles.start, body.items, body.files,
                    body.confirm, body.lang)


@app.post("/api/attachments/remove/zip")
def post_remove_zip(body: RemoveFilesBody, account: str | None = Query(None)):
    """"Download the files first": the files as one .zip, read from the mails
    and built here."""
    got = _removal(_acc(account), removefiles.build_zip, body.items,
                   body.files)
    fh, size = got

    def chunks():
        try:
            while True:
                block = fh.read(1 << 20)
                if not block:
                    break
                yield block
        finally:
            fh.close()
    return StreamingResponse(
        chunks(), media_type="application/zip",
        headers={"Content-Length": str(size), "Content-Disposition":
                 'attachment; filename="inboxrake-files.zip"'})


@app.get("/api/documents/summary")
def get_documents_summary(account: str | None = Query(None)):
    """Your documents: the years with mails that carry a file and read like a
    document (invoices & bills, contracts & policies, bookings & tickets, tax
    & official), with the counts per kind. Read from the scan and the
    attachment analysis - nothing is asked of the mail server."""
    return documents.summary(_acc(account))


@app.get("/api/documents")
def get_documents(year: int = Query(..., ge=1970, le=2200),
                  account: str | None = Query(None)):
    """The documents of one year, newest first."""
    return documents.listing(_acc(account), year)


class DocumentFileBody(BaseModel):
    """One file of one listed document mail (name + size as the list shows)."""
    folder: str = Field(max_length=1000)
    uid: int = Field(ge=0, le=2**32)
    name: str = Field(min_length=1, max_length=300)
    size: int = Field(ge=0, le=2**40)


def _documents_refused(exc: "documents.Refused") -> HTTPException:
    return HTTPException(exc.status, exc.code)


@app.post("/api/documents/file")
def post_documents_file(body: DocumentFileBody,
                        account: str | None = Query(None)):
    """Download one file of one of the listed documents: read from the mail
    server now (BODY.PEEK - nothing is marked read, nothing is changed) and
    handed to the browser. POST so file names stay out of URLs and logs."""
    acc = _acc(account)
    try:
        data, name = documents.read_file(acc, body.folder, body.uid,
                                         body.name, body.size)
    except documents.Refused as exc:
        raise _documents_refused(exc)
    except Exception as exc:
        raise _internal_error(exc, acc)
    return Response(content=data, media_type="application/octet-stream",
                    headers={"Content-Disposition":
                             documents.content_disposition(name),
                             "Cache-Control": "no-store"})


class DocumentPlanBody(BaseModel):
    """A year and the kinds of document to put in its .zip."""
    year: int = Field(ge=1970, le=2200)
    kinds: list[str] = Field(min_length=1, max_length=8)


@app.post("/api/documents/zip/plan")
def post_documents_zip_plan(body: DocumentPlanBody,
                            account: str | None = Query(None)):
    """What the year's .zip would hold and in how many downloads (nothing is
    read from the mail server); each download names the `plan` it belongs to."""
    acc = _acc(account)
    try:
        return documents.plan(acc, body.year, body.kinds)
    except documents.Refused as exc:
        raise _documents_refused(exc)
    except Exception as exc:
        raise _internal_error(exc, acc)


class DocumentZipBody(DocumentPlanBody):
    part: int = Field(1, ge=1, le=documents.MAX_PARTS)
    parts: int = Field(1, ge=1, le=documents.MAX_PARTS)
    plan: str = Field(max_length=64)
    index: bool = True              # add index.csv
    pin: bool = False               # keep the mails that went in safe
    lang: str = Field("en", max_length=8)   # the folder names' language


@app.post("/api/documents/zip")
def post_documents_zip(body: DocumentZipBody,
                       account: str | None = Query(None)):
    """One download of the year's documents as a .zip (folders by kind and
    month, an optional index.csv), made from the mails on the mail server
    (read only); with `pin` the mails that went in are protected afterwards.
    What it holds and what it left out is in the `X-Docs-*` headers."""
    acc = _acc(account)
    try:
        built = documents.build_zip(
            acc, body.year, body.kinds, body.part, body.parts, body.plan,
            body.index, body.pin, body.lang)
    except documents.Refused as exc:
        raise _documents_refused(exc)
    except Exception as exc:
        raise _internal_error(exc, acc)

    def chunks():
        try:
            while True:
                block = built.fh.read(1 << 20)
                if not block:
                    break
                yield block
        finally:
            built.close()           # the temp file and the account's place
    name = f"inboxrake-documents-{body.year}" \
        + (f"-part-{body.part}-of-{body.parts}" if body.parts > 1 else "")
    return StreamingResponse(
        chunks(), media_type="application/zip",
        background=BackgroundTask(built.close),
        headers={"Content-Length": str(built.size),
                 "Content-Disposition": f'attachment; filename="{name}.zip"',
                 "Cache-Control": "no-store",
                 "X-Docs-Mails": str(built.mails),
                 "X-Docs-Files": str(built.files),
                 "X-Docs-Skipped": str(built.skipped),
                 "X-Docs-Pinned": str(built.pinned)})


@app.get("/api/duplicates")
def get_duplicates(account: str | None = Query(None)):
    return mailops.duplicates_list(acc=_acc(account))


@app.get("/api/duplicates/summary")
def get_duplicates_summary(account: str | None = Query(None)):
    return mailops.duplicates_summary(acc=_acc(account))


@app.get("/api/duplicates/versions")
def get_duplicate_versions(account: str | None = Query(None)):
    return mailops.versions_list(acc=_acc(account))


@app.get("/api/duplicates/possible")
def get_possible_duplicates(account: str | None = Query(None)):
    return mailops.possible_duplicates_list(acc=_acc(account))


class DupDismissBody(BaseModel):
    kind: str                      # identical | versions | possible
    key: str                       # the set's `key` from the list payload


class DupRestoreBody(BaseModel):
    kind: str | None = None
    key: str | None = None
    all: bool = False              # show every hidden set again


@app.post("/api/duplicates/dismiss")
def post_duplicates_dismiss(body: DupDismissBody,
                            account: str | None = Query(None)):
    """"Keep all": hide one duplicate set (nothing is moved or deleted)."""
    acc = _acc(account)
    try:
        return mailops.dismiss_duplicate_set(body.kind, body.key, acc=acc)
    except ValueError as exc:
        raise HTTPException(400, str(exc))


@app.post("/api/duplicates/restore")
def post_duplicates_restore(body: DupRestoreBody,
                            account: str | None = Query(None)):
    """Show one hidden set again (kind + key), or all of them (all)."""
    acc = _acc(account)
    try:
        return mailops.restore_duplicate_sets(body.kind, body.key, body.all,
                                              acc=acc)
    except ValueError as exc:
        raise HTTPException(400, str(exc))


@app.get("/api/admin/stats")
def get_admin_stats():
    """Usage overview over ALL tenants - admin only. Counts, spend and
    disk footprint; never account names or mail-derived data."""
    if not cfgmod.is_admin():
        raise HTTPException(403, "admin only")
    return {"tenants": statsmod.admin_overview()}


@app.get("/api/stats")
def get_stats(account: str | None = Query(None)):
    acc = _acc(account)
    history = statsmod.load(acc.name)
    return {**mailops.index_stats(acc),
            "scans": history["scans"][-30:],
            "actions": history["actions"]}


@app.get("/api/rhythm")
def get_rhythm(period: Literal["30d", "12m", "all"] = Query("30d"),
               tz: str = Query("", max_length=64),
               tzoff: int = Query(0, ge=-840, le=840),
               account: str | None = Query(None)):
    """When mail arrives: a 7 x 24 (Mon first) count per Smart kind for the
    period, in the caller's time zone (`tz` = IANA name, `tzoff` = minutes
    east of UTC as the fallback), the top senders per slot and the senders
    that mail at the same hour nearly every day. Counts and sender labels of
    this account only."""
    return rhythmmod.build(_acc(account), period, tz, tzoff)


@app.get("/api/overview")
def get_overview(since: int | None = Query(None, ge=0),
                 account: str | None = Query(None)):
    """Numbers behind the Overview of ONE account: arrivals per week for 8
    weeks, the last 7 days (and, with `since` = the previous visit's epoch
    seconds, the time since then), the last 30 days by kind and the size
    trend. Counts only - no subjects or addresses."""
    return overviewmod.build(_acc(account), since)


@app.get("/api/expired")
def get_expired(account: str | None = Query(None)):
    """Mail past its date in ONE account: how many mails and bytes per reason
    (stale codes, parcel updates of parcels that have arrived, reminders of
    things that are over, offers that have ended, and automatic mail:
    out-of-office replies, delivery failures, read receipts and calendar
    answers), what is kept. Counts only; worked out from subjects, dates and
    the scan's header notes on this server, nothing is stored."""
    return pastdate.summary(_acc(account))


@app.get("/api/expired/mails")
def get_expired_mails(reasons: str | None = Query(None, max_length=100),
                      account: str | None = Query(None)):
    """The [folder, uid] pairs of the listed mails of the comma-separated
    `reasons` (default: all) - what the Overview's sheet hands to the usual
    move-to-Trash step. Pinned mail and protected senders are never in it."""
    try:
        want = [r for r in (reasons or "").split(",") if r] or None
        return {"items": pastdate.items(_acc(account), want)}
    except ValueError as exc:
        raise HTTPException(400, str(exc))


# ------------------------------------------------------- weekly check-in

class CheckinSettingsBody(BaseModel):
    push: bool | None = None


@app.get("/api/checkin")
def get_checkin(since: int | None = Query(None, ge=0),
                account: str | None = Query(None)):
    """The Weekly check-in of ONE account: which places have something (new
    senders, still mailing, mail past its date, replies overdue, the Rule
    checkup, Junk), how many things that makes and about how many minutes.
    Same window as Overview's Last week card: the last 7 days, or - with
    `since` = the previous visit's epoch seconds - the time since then.
    Counts only; local data, nothing is asked of the mail server."""
    acc = _acc(account)
    try:
        return checkinmod.summary(acc, since)
    except Exception as exc:
        raise _internal_error(exc, acc)


@app.get("/api/checkin/settings")
def get_checkin_settings():
    """The per-user Monday-push switch (on unless switched off)."""
    return checkinmod.settings_view()


@app.post("/api/checkin/settings")
def post_checkin_settings(body: CheckinSettingsBody):
    """`push`: the Monday 09:00 notification of the weekly check-in."""
    return checkinmod.set_settings(body.push)


@app.get("/api/sender-changes")
def get_sender_changes(account: str | None = Query(None)):
    """The senders of ONE account that got louder (more than twice their
    usual week) or came back after 6+ months, in the last 30 days - the
    Statistics card. Read-only; the numbers are kept by each scan."""
    return overviewmod.changes_card(_acc(account))


@app.get("/api/wrapped")
def get_wrapped(year: int | None = Query(None, ge=1970, le=9999),
                tz: int = Query(0, ge=-840, le=840),
                account: str | None = Query(None)):
    """Your year in mail: aggregates of one account's index for `year`
    (default: the newest year with mail); `tz` = browser offset in minutes
    east of UTC. Metadata only - no subjects."""
    return wrapped.build(_acc(account), year, tz)


@app.get("/api/audit")
def get_audit(offset: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=500),
             account: str | None = Query(None),
             by: str = Query(
                 "all", pattern="^(all|user|rules|assistants|token:[0-9a-f]{1,32})$")):
    acc = _acc(account)
    if by.startswith("token:"):
        # one assistant token's steps: only a token of THIS workspace
        tid = by[6:]
        tk = next((t for t in assistanttokens.list_for(tenants.current().id)
                   if t["id"] == tid), None)
        if tk is None:
            raise HTTPException(404, assistanttokens.UNKNOWN)
        return auditlog.load(acc.name, offset, limit, "assistants",
                             actor=f"mcp:{tk['name']}")
    return auditlog.load(acc.name, offset, limit, by)


@app.get("/api/audit/export")
def get_audit_export(account: str | None = Query(None)):
    acc = _acc(account)
    entries = auditlog.load(acc.name, 0, 10**9)["entries"]
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["ts", "account", "actor", "action", "count", "bytes",
                "label", "outcome", "error"])
    for e in entries:
        w.writerow(csvsafe.row([
            e["ts"], e["account"], e["actor"], e["action"],
            e["count"], e["bytes"], e["label"], e["outcome"],
            # a coded error as English text (the UI's tooltip words it in
            # its language); older plain text as written
            errortext.describe(e["error"])]))
    return StreamingResponse(
        iter([buf.getvalue()]), media_type="text/csv",
        headers={"Content-Disposition":
                 'attachment; filename="inboxrake-audit-log.csv"'})


@app.post("/api/digest/test")
def post_digest_test(account: str | None = Query(None)):
    """'Send me one now' - verify the digest before enabling its
    schedule. Never advances last_sent (see digest.send_digest)."""
    acc = _acc(account)
    try:
        return digestmod.send_digest(acc.name, test=True)
    except ValueError as exc:
        raise HTTPException(400, str(exc))


class RuleBody(BaseModel):
    name: str = ""
    scope: str = "mail"            # mail | junk | trash (junk / trash purge)
    grouping: str = "sender"
    query: str = ""
    action: str | None = None      # None: "trash" (mail) / "purge" (junk, trash)
    dest: str = ""
    account: str | None = None     # None = default account
    schedule: str = "manual"
    mode: str | None = None        # only honoured on update
    keep_latest: int | None = None
    older_than_days: int | None = None
    only_kind: str | None = None   # the third retention choice (a mail kind)
    # only "auto_empty" (the Trash page's switch) can be set here, on create
    origin: str | None = None


@app.get("/api/rules")
def get_rules():
    """`cap`: the effective per-run cap (mails) every rule run obeys."""
    return {"rules": [rulesmod.public(r) for r in rulesmod.load_rules()],
            "cap": rulesmod.RULE_CAP}


@app.post("/api/rules")
def post_rules(body: RuleBody, account: str | None = Query(None)):
    """The rule belongs to the account in the body, else to the one in
    `?account=` (the account the UI is showing) - never silently to the
    default account."""
    data = body.model_dump(exclude_none=True)
    if data.get("origin") not in (None, "manual", rulesmod.AUTO_EMPTY):
        raise HTTPException(400, "bad origin")
    if not data.get("account") and account:
        data["account"] = _acc(account).name
    try:
        return rulesmod.create_rule(data)
    except ValueError as exc:
        raise HTTPException(400, str(exc))


@app.get("/api/rules/checkup")
def get_rules_checkup(account: str | None = Query(None)):
    """The Rule checkup of one account: overlapping, conflicting, broken and
    idle rules, found locally. Read-only - nothing is changed by it."""
    acc = _acc(account)
    try:
        return rulecheckmod.checkup(acc)
    except Exception as exc:
        raise _internal_error(exc, acc)


class CheckupIgnoreBody(BaseModel):
    id: str
    ignored: bool = True


@app.post("/api/rules/checkup/ignore")
def post_rules_checkup_ignore(body: CheckupIgnoreBody,
                              account: str | None = Query(None)):
    """Ignore one finding of the Rule checkup (or show it again)."""
    acc = _acc(account)
    try:
        rulecheckmod.set_ignored(acc, body.id, body.ignored)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    return {"ok": True}


@app.post("/api/rules/{rule_id}")
def post_rule_update(rule_id: str, body: dict):
    try:
        return rulesmod.public(rulesmod.update_rule(rule_id, body))
    except KeyError:
        raise HTTPException(404, "unknown rule")
    except ValueError as exc:
        raise HTTPException(400, str(exc))


@app.delete("/api/rules/{rule_id}")
def delete_rule(rule_id: str):
    try:
        rulesmod.delete_rule(rule_id)
    except KeyError:
        raise HTTPException(404, "unknown rule")
    return {"ok": True}


@app.post("/api/rules/{rule_id}/run")
def post_rule_run(rule_id: str):
    """Manual trigger; reuses the current scan when one is loaded."""
    try:
        return rulesmod.run_rule(rule_id, rescan=False)
    except KeyError:
        raise HTTPException(404, "unknown rule")
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))


@app.get("/api/habits")
def get_habits(account: str | None = Query(None)):
    """"You keep doing this" (backend/habits.py): the same cleanup done by hand
    again and again, as ready-to-make rules with the steps they are based
    on. Mined from this account's audit log; local, no AI. `enabled` False =
    switched off in Settings (nothing is mined)."""
    return habitsmod.suggestions(_acc(account))


class HabitBody(BaseModel):
    key: str


@app.post("/api/habits/dismiss")
def post_habit_dismiss(body: HabitBody, account: str | None = Query(None)):
    """"Not this one": never suggest this sender's habit again."""
    acc = _acc(account)
    if not habitstore.hide(body.key, acc.name):
        raise HTTPException(400, "bad sender key")
    return {"ok": True}


@app.post("/api/habits/show")
def post_habits_show(account: str | None = Query(None)):
    """Settings > General > Hidden suggestions > Show: the hidden senders may
    be suggested again."""
    return {"shown": habitstore.show_all(_acc(account).name)}


class PresetBody(BaseModel):
    name: str = ""
    query: str = ""


@app.get("/api/presets")
def get_presets():
    return {"presets": presetsmod.load_presets()}


@app.post("/api/presets")
def post_presets(body: PresetBody, account: str | None = Query(None)):
    try:
        return presetsmod.create_preset(
            {"name": body.name, "query": body.query, "account": account})
    except ValueError as exc:
        raise HTTPException(400, str(exc))


@app.post("/api/presets/{preset_id}")
def post_preset_update(preset_id: str, body: PresetBody):
    try:
        return presetsmod.update_preset(
            preset_id, {"name": body.name, "query": body.query})
    except KeyError:
        raise HTTPException(404, "unknown preset")
    except ValueError as exc:
        raise HTTPException(400, str(exc))


@app.delete("/api/presets/{preset_id}")
def delete_preset(preset_id: str):
    try:
        presetsmod.delete_preset(preset_id)
    except KeyError:
        raise HTTPException(404, "unknown preset")
    return {"ok": True}


class BlockBody(BaseModel):
    grouping: str                  # sender | domain
    key: str
    label: str = ""
    trash_existing: bool = False


@app.post("/api/block")
def post_block(body: BlockBody, account: str | None = Query(None)):
    """One-click "Block sender/domain": create a visible, ordinary rule
    that auto-trashes future mail on the daily schedule, optionally also
    trashing the group's existing mail right away. Unblock = delete the
    rule in the Rules modal.

    Rules must report-run at least once before they may execute (the
    usual safety rule - see rules._validate), so this runs one immediate
    report pass and then switches the fresh rule straight to execute."""
    if body.grouping not in ("sender", "domain"):
        raise HTTPException(400, "bad grouping")
    if not mailops.valid_block_key(body.grouping, body.key):
        raise HTTPException(400, mailops.coded(mailops.BLOCK_KEY_INVALID))
    acc = _acc(account)
    check_addr = body.key if body.grouping == "sender" else f"@{body.key}"
    plist = cfgmod.normalize_protected(cfgmod.load_config().get("protected"))
    if cfgmod.is_protected(check_addr, plist):
        raise HTTPException(400, "refusing to block a protected sender")
    query = f"{'from' if body.grouping == 'sender' else 'domain'}:{body.key}"
    # "already blocked" is per account: the same sender may be blocked in
    # each of the user's accounts (the All accounts page does exactly that)
    if any(r.get("origin") == "block" and r["grouping"] == body.grouping
           and r["query"] == query
           and (r.get("account") or accountsmod.default_name()) == acc.name
           for r in rulesmod.load_rules()):
        raise HTTPException(400, "already blocked")
    rule = rulesmod.create_rule({
        "name": body.label or body.key, "grouping": body.grouping,
        "query": query, "action": "trash", "schedule": "daily",
        "account": account, "origin": "block"})
    try:
        rulesmod.run_rule(rule["id"], rescan=False)   # satisfies report-first
        rule = rulesmod.update_rule(rule["id"], {"mode": "execute"})
    except Exception as exc:
        rulesmod.delete_rule(rule["id"])
        raise _internal_error(exc, acc)
    result: dict = {"rule": rule}
    if body.trash_existing:
        try:
            result["trashed"] = mailops.delete_groups(
                body.grouping, [body.key], "trash", acc=acc)
        except (ValueError, RuntimeError) as exc:
            result["trash_error"] = str(exc)
    return result


class MuteBody(BaseModel):
    key: str                       # the Thread group's key (the conversation)
    name: str = ""                 # the rule's name; "" = "Mute: <subject>"
    archive_existing: bool = False


def _mute_rule_of(acc, key: str) -> dict | None:
    """The mute rule of this conversation in this account, if there is one:
    by a key the conversation had, or by the Message-IDs its mails carry (a
    reply can change the key of a thread that is the same conversation)."""
    for r in rulesmod.load_rules():
        if r.get("origin") != rulesmod.ORIGIN_MUTE or (
                r.get("account") or accountsmod.default_name()) != acc.name:
            continue
        info = mutemod.clean_info(r.get("mute"))
        if info is not None and mutemod.same_conversation(acc, info, key):
            return r
    return None


def _mute_now(acc, key: str) -> tuple[dict, bool]:
    """What muting the conversation would do to the mail that is there now:
    `(mutemod.plan of every mail in the Inbox, has an Archive folder)`.
    Without an Archive folder only unread mail counts (it is only marked
    read)."""
    protected = cfgmod.normalize_protected(
        cfgmod.load_config().get("protected"))
    with acc.lock:
        archive = bool(acc.folder_roles.get("archive"))
    return mutemod.plan(acc, key, unread_only=not archive,
                        pinned=pinstore.load_account(acc.name),
                        protected=protected), archive


@app.get("/api/mute/preview")
def get_mute_preview(key: str = Query(...),
                     account: str | None = Query(None)):
    """What the Mute dialog says about a conversation: its mails and people,
    how many mails in the Inbox "also archive what is there" would take
    (`now`; pinned and protected ones are left out and counted apart), and
    whether it is muted already (`muted` = the rule's id). Read-only."""
    acc = _acc(account)
    conv = mutemod.conversation(acc, key)
    if conv is None:
        raise HTTPException(400, mailops.coded(mailops.MUTE_UNKNOWN))
    plan, archive = _mute_now(acc, key)
    rule = _mute_rule_of(acc, key)
    return {"key": key, "label": conv["label"], "mails": conv["mails"],
            "people": conv["people"], "now": len(plan["items"]),
            "protected": plan["protected"], "pinned": plan["pinned"],
            "archive": archive, "muted": rule["id"] if rule else None}


@app.post("/api/mute")
def post_mute(body: MuteBody, account: str | None = Query(None)):
    """One-click "Mute this conversation": a visible, ordinary rule (see
    backend/mute.py) that archives and marks as read the NEW mail of this
    one conversation after each scan, optionally also archiving what is in
    the Inbox now (one step with Undo). Unmute = delete the rule.

    Like Block, the rule starts armed: it runs one report pass (it satisfies
    the report-first gate, it changes nothing) and is then switched to
    execute. Nothing existing is touched unless `archive_existing`."""
    acc = _acc(account)
    conv = mutemod.conversation(acc, body.key)
    if conv is None:
        raise HTTPException(400, mailops.coded(mailops.MUTE_UNKNOWN))
    if _mute_rule_of(acc, body.key):
        raise HTTPException(400, mailops.coded(mailops.MUTE_ALREADY))
    info = mutemod.info_for(conv)
    try:
        rule = rulesmod.create_rule({
            "name": body.name.strip() or f"Mute: {conv['label']}",
            "grouping": "thread", "query": mutemod.query_of(info),
            "action": rulesmod.ARCHIVE_READ,
            "schedule": rulesmod.AFTER_SCAN, "account": acc.name,
            "origin": rulesmod.ORIGIN_MUTE, "mute": info})
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    try:
        rulesmod.run_rule(rule["id"], rescan=False)   # satisfies report-first
        rule = rulesmod.update_rule(rule["id"], {"mode": "execute"})
    except Exception as exc:
        rulesmod.delete_rule(rule["id"])
        raise _internal_error(exc, acc)
    result: dict = {"rule": rulesmod.public(rule)}
    if body.archive_existing:
        plan, archive = _mute_now(acc, body.key)
        if plan["items"]:
            try:
                result["queued"] = mailops.delete_messages(
                    plan["items"], "archive" if archive else "mark_read",
                    acc=acc, read=archive, label=plan["label"])["queued"]
            except (ValueError, RuntimeError) as exc:
                result["archive_error"] = str(exc)
    return result


class ProtectBody(BaseModel):
    entry: str = ""                # "user@example.com" or "@example.com"
    entries: list[str] | None = None   # several at once (one save, one rebuild)
    on: bool = True


@app.post("/api/protect")
def post_protect(body: ProtectBody, account: str | None = Query(None)):
    acc = _acc(account)
    entries = body.entries if body.entries is not None else [body.entry]
    if len(entries) > 5000:
        raise HTTPException(400, "too many entries")
    try:
        protected = cfgmod.set_protected_many(entries, body.on)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    logging.getLogger("inboxrake.mail").info(
        "protected list %s %d entr%s (%d entries)",
        "add" if body.on else "remove", len(entries),
        "y" if len(entries) == 1 else "ies", len(protected))
    if body.on and entries:
        # the Time machine lists it ("Protected 3 senders"); additive
        auditlog.record("protect", account=acc.name, count=len(entries),
                        label=", ".join(str(e) for e in entries))
    # Smart rows keep a protected sender in the protected bucket: re-derive.
    mailops.rebuild_smart_all()
    return {"protected": protected}


@app.post("/api/undo")
def post_undo(body: UndoBody, account: str | None = Query(None)):
    acc = _acc(account)
    try:
        return mailops.undo_last(body.index, acc, body.ident,
                                 assistant=body.assistant)
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))
    except Exception as exc:
        raise _internal_error(exc, acc)


class TimeMachineBody(BaseModel):
    point: str = Field("", max_length=64)     # a step id; "" = before all
    top: str | None = Field(None, max_length=64)   # newest step counted
    senders: list[str] | None = Field(None, max_length=5000)
    pause: list[str] = Field(default_factory=list, max_length=100)


@app.get("/api/timemachine")
def get_timemachine(account: str | None = Query(None)):
    """The Time machine page: the last 30 days as steps and sessions."""
    acc = _acc(account)
    try:
        return timemachine.listing(acc)
    except Exception as exc:
        raise _internal_error(exc, acc)


@app.post("/api/timemachine/preview")
def post_timemachine_preview(body: TimeMachineBody,
                             account: str | None = Query(None)):
    """What a restore to `point` would do (live: looks at the server)."""
    acc = _acc(account)
    try:
        return timemachine.preview(acc, body.point, body.senders, body.top)
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))
    except Exception as exc:
        raise _internal_error(exc, acc)


@app.post("/api/timemachine/restore")
def post_timemachine_restore(body: TimeMachineBody,
                             account: str | None = Query(None)):
    """Start the restore job (progress in `state.restore`)."""
    acc = _acc(account)
    try:
        return timemachine.start(acc, body.point, body.top, body.senders,
                                 body.pause)
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))
    except Exception as exc:
        raise _internal_error(exc, acc)


class TrashRestoreBody(BaseModel):
    uids: list[int] = Field(min_length=1)
    dest: str
    uv: int = 0


@app.get("/api/trash")
def get_trash(account: str | None = Query(None)):
    acc = _acc(account)
    try:
        return mailops.trash_list(acc=acc)
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))
    except Exception as exc:
        raise _internal_error(exc, acc)


@app.post("/api/trash/restore")
def post_trash_restore(body: TrashRestoreBody,
                       account: str | None = Query(None)):
    acc = _acc(account)
    try:
        return mailops.trash_restore(body.uids, body.dest, body.uv, acc)
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))
    except Exception as exc:
        raise _internal_error(exc, acc)


class FolderMoveBody(BaseModel):
    role: str = "junk"
    action: str                      # not_junk | trash
    uids: list[int] = Field(min_length=1)
    uv: int = 0                      # UIDVALIDITY of the listing the UI saw
    force: bool = False              # trash protected / pinned mails anyway


@app.get("/api/folders_panel")
def get_folders_panel(role: str = Query("trash"),
                      account: str | None = Query(None)):
    """Listing of a managed special folder (junk | trash) through its role
    index: mails, `senders` (sender grouping), counted uv / max_uid."""
    if role not in mailops.ROLE_COUNTED:
        raise HTTPException(400, "bad role")
    acc = _acc(account)
    try:
        return mailops.role_list(role, acc=acc)
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))
    except Exception as exc:
        raise _internal_error(exc, acc)


@app.post("/api/folders_panel/move")
def post_folders_panel_move(body: FolderMoveBody,
                            account: str | None = Query(None)):
    """Reversible moves out of a special folder (Junk: Not junk -> Inbox,
    Move to Trash). Exact UIDs, UIDVALIDITY-checked, undoable."""
    acc = _acc(account)
    try:
        return mailops.role_move(body.role, body.action, body.uids,
                                 body.uv, body.force, acc)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))
    except Exception as exc:
        raise _internal_error(exc, acc)


class PurgePreviewBody(BaseModel):
    role: str = "junk"
    # exactly one of these selects the mails (a selection, every mail of
    # some senders, received more than N days ago, everything listed)
    uids: list[int] | None = None
    senders: list[str] | None = None
    older_than_days: int | None = Field(None, ge=1, le=36500)
    everything: bool = False
    # on top of the selection: only mails Inboxrake has seen in the folder
    # for at least this many days (what a purge rule counts - the Trash
    # page's "next run" preview); it only ever narrows
    in_folder_days: int | None = Field(None, ge=1, le=36500)


class PurgeBody(BaseModel):
    role: str = "junk"
    uids: list[int] = []     # the exact UIDs the confirm counted
    uv: int = 0              # UIDVALIDITY of the listing they were counted in
    folder: str = ""         # the folder they were counted in (from the preview)
    trash_folder: str | None = None   # Junk: the Trash it goes through


@app.post("/api/folders_panel/purge_preview")
def post_purge_preview(body: PurgePreviewBody,
                       account: str | None = Query(None)):
    """The live count a permanent delete would act on (fresh server
    listing): counted uv + exact UIDs + skipped protected / pinned. Deletes
    nothing."""
    acc = _acc(account)
    try:
        return mailops.purge_preview(
            body.role, uids=body.uids, senders=body.senders,
            older_than_days=body.older_than_days,
            everything=body.everything,
            in_folder_days=body.in_folder_days, acc=acc)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))
    except Exception as exc:
        raise _internal_error(exc, acc)


@app.post("/api/folders_panel/purge")
def post_purge(body: PurgeBody, account: str | None = Query(None)):
    """Permanently delete exactly the counted UIDs of Trash / Junk (Junk
    goes via Trash). Refused without the counted uv and UIDs; protected
    and pinned mails are skipped; irreversible."""
    acc = _acc(account)
    try:
        return mailops.purge_mails(
            body.role, body.uids, body.uv, acc, folder=body.folder,
            trash_folder=body.trash_folder)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))
    except Exception as exc:
        raise _internal_error(exc, acc)


class EmptyTrashBody(BaseModel):
    uv: int = 0           # UIDVALIDITY of the Trash the count was read from
    max_uid: int = 0      # highest UID the confirm counted (0 = count was 0)


@app.post("/api/empty_trash")
def post_empty_trash(body: EmptyTrashBody,
                     account: str | None = Query(None)):
    acc = _acc(account)
    try:
        return mailops.empty_trash(acc, body.uv, body.max_uid)
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))
    except Exception as exc:
        raise _internal_error(exc, acc)


class RoleBody(BaseModel):
    role: str
    folder: str = ""       # "" = back to the automatic pick


@app.post("/api/folders/role")
def post_folder_role(body: RoleBody, account: str | None = Query(None)):
    """Confirm which folder is the account's Trash / Junk / ... (config
    `role_overrides`); anything but one of that role's candidates is
    refused with a stable error code."""
    acc = _acc(account)
    try:
        return mailops.set_role_override(body.role, body.folder, acc)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except Exception as exc:
        raise _internal_error(exc, acc)


class LookalikeBody(BaseModel):
    folder: str
    uv: int = 0           # UIDVALIDITY of the folder the count was read from
    max_uid: int = 0      # highest UID the confirm counted


@app.get("/api/folders/lookalike")
def get_lookalike(folder: str = Query(...), account: str | None = Query(None)):
    """Live count for moving a look-alike folder's mail to its role folder."""
    acc = _acc(account)
    try:
        return mailops.lookalike_count(folder, acc)
    except ValueError as exc:
        raise HTTPException(409, str(exc))
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))
    except Exception as exc:
        raise _internal_error(exc, acc)


@app.post("/api/folders/move_contents")
def post_move_lookalike(body: LookalikeBody,
                        account: str | None = Query(None)):
    acc = _acc(account)
    try:
        return mailops.move_lookalike(body.folder, body.uv, body.max_uid, acc)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(409, str(exc))
    except Exception as exc:
        raise _internal_error(exc, acc)


@app.get("/api/your_folders")
def get_your_folders(account: str | None = Query(None)):
    """The Your folders page: every folder with what the last scan knows of
    it, the rules that use it, hints and what each operation may do."""
    acc = _acc(account)
    try:
        return yourfolders.overview(acc)
    except Exception as exc:
        raise _internal_error(exc, acc)


class YourFolderBody(BaseModel):
    folder: str = ""
    target: str = ""
    name: str = ""
    op: Literal["merge", "rename", "delete"] = "merge"
    uv: int = 0
    max_uid: int = 0
    delete_after: bool = False
    rules: list[str] | None = None       # the rule ids the confirm named


def _folder_call(acc, fn, *args, **kw):
    """Run a Your folders operation: its coded refusals are 409s."""
    try:
        return fn(acc, *args, **kw)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(409, str(exc))
    except Exception as exc:
        raise _internal_error(exc, acc)


@app.post("/api/your_folders/check")
def post_your_folders_check(body: YourFolderBody,
                            account: str | None = Query(None)):
    """Live numbers + the rules an operation would change, for its confirm
    (nothing is changed)."""
    acc = _acc(account)
    return _folder_call(acc, yourfolders.check, body.op, body.folder,
                        body.target, body.name)


@app.post("/api/your_folders/create")
def post_your_folders_create(body: YourFolderBody,
                             account: str | None = Query(None)):
    acc = _acc(account)
    return _folder_call(acc, yourfolders.create, body.name)


@app.post("/api/your_folders/rename")
def post_your_folders_rename(body: YourFolderBody,
                             account: str | None = Query(None)):
    acc = _acc(account)
    return _folder_call(acc, yourfolders.rename, body.folder, body.name,
                        body.rules)


@app.post("/api/your_folders/merge")
def post_your_folders_merge(body: YourFolderBody,
                            account: str | None = Query(None)):
    acc = _acc(account)
    return _folder_call(acc, yourfolders.merge, body.folder, body.target,
                        body.uv, body.max_uid, body.delete_after, body.rules)


@app.post("/api/your_folders/delete")
def post_your_folders_delete(body: YourFolderBody,
                             account: str | None = Query(None)):
    acc = _acc(account)
    return _folder_call(acc, yourfolders.delete, body.folder, body.uv)


class CancelBody(BaseModel):
    target: str  # "scan" | "ai" | "delete" | "atts" | "unsub"


@app.post("/api/cancel")
def post_cancel(body: CancelBody, account: str | None = Query(None)):
    acc = _acc(account)
    try:
        mailops.request_cancel(body.target, acc)
    except RuntimeError as exc:
        raise HTTPException(400, str(exc))
    return {"ok": True}


# ------------------------------------------------- copy to another account

class CopyStartBody(BaseModel):
    source: str = Field(max_length=100)
    target: str = Field(max_length=100)
    kinds: list[str] = Field(max_length=20)
    folder: str = Field("", max_length=200)


class CopyTellBody(BaseModel):
    source: str = Field(max_length=100)
    target: str = Field(max_length=100)
    addr: str = Field(max_length=254)
    done: bool = True


def _copy(fn, *args):
    """One accountcopy call: its refusals are coded details (400 for what the
    caller asked wrongly, 409 for a state that stops it)."""
    try:
        return fn(*args)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))


@app.get("/api/account_copy/plan")
def get_copy_plan(source: str = Query(..., max_length=100),
                  target: str = Query(..., max_length=100)):
    return _copy(accountcopy.plan, source, target)


@app.get("/api/account_copy/space")
def get_copy_space(target: str = Query(..., max_length=100),
                   folder: str = Query("", max_length=200)):
    """The target's free space and, for the new folder's name, whether the
    folder exists (the mails are added to it) or is one the server uses for
    something else."""
    return _copy(accountcopy.target_info, target, folder)


@app.get("/api/account_copy/status")
def get_copy_status():
    return accountcopy.status()


@app.post("/api/account_copy/start")
def post_copy_start(body: CopyStartBody):
    return _copy(accountcopy.start, body.source, body.target, body.kinds,
                 body.folder)


@app.post("/api/account_copy/pause")
def post_copy_pause():
    return _copy(accountcopy.pause)


@app.post("/api/account_copy/resume")
def post_copy_resume():
    return _copy(accountcopy.resume)


@app.post("/api/account_copy/cancel")
def post_copy_cancel():
    return _copy(accountcopy.cancel)


@app.post("/api/account_copy/dismiss")
def post_copy_dismiss():
    return _copy(accountcopy.dismiss)


@app.get("/api/account_copy/tell")
def get_copy_tell(source: str = Query(..., max_length=100),
                  target: str = Query(..., max_length=100)):
    return _copy(accountcopy.tell, source, target)


@app.post("/api/account_copy/tell")
def post_copy_tell(body: CopyTellBody):
    return _copy(accountcopy.set_told, body.source, body.target, body.addr,
                 body.done)


@app.post("/api/notice/clear")
def post_notice_clear(body: NoticeClearBody = NoticeClearBody(),
                      account: str | None = Query(None)):
    """Drop the notice - or, with `keys`, only if it is one of those (a
    caller that showed a notice elsewhere must not drop another one)."""
    acc = _acc(account)
    with acc.lock:
        n = acc.state["notice"]
        if body.keys is None or (n and n["key"] in body.keys):
            acc.state["notice"] = None
    return {"ok": True}


@app.post("/api/test_connection")
def post_test_connection(account: str | None = Query(None)):
    """Onboarding helper: can we reach and log into the IMAP server?"""
    acc = _acc(account)
    im = cfgmod.account_imap(acc.name)
    if not cfgmod.has_credentials(im):
        raise HTTPException(400, mailops.coded(mailops.NO_ACCOUNT))
    sig = cfgmod.conn_sig(im)          # what this test vouches for
    try:
        conn = mailops.connect(im, acc.name)
        try:
            n = len(mailops.selectable_folders(conn))
        finally:
            try:
                conn.logout()
            except Exception:
                pass
    except Exception as exc:
        logging.getLogger("inboxrake.mail").warning(
            "test_connection failed: %s", type(exc).__name__)
        text = mailops.error_text(exc, im["host"])
        raise HTTPException(502, text if mailops.is_coded(text)
                            else mailops.coded(mailops.CONNECT_FAILED))
    cfgmod.mark_verified(acc.name, sig)
    return {"ok": True, "folders": n}


@app.get("/api/folders")
def get_folders(account: str | None = Query(None)):
    """Live folder list with exclusion flags, for the settings picker."""
    acc = _acc(account)
    cfg = cfgmod.load_config()
    try:
        conn = mailops.connect(cfgmod.account_imap(acc.name), acc.name)
        try:
            pairs = mailops.list_folders_ex(conn)
            hidden = mailops.unselectable(pairs=pairs)
            names = [n for n, _ in pairs if n not in hidden]
            found = mailops.resolve_roles(conn, acc, pairs=pairs)
            acc.folder_roles.update(found["roles"])
            roles = found["roles"]
            views = mailops.virtual_views(pairs=pairs)
        finally:
            try:
                conn.logout()
            except Exception:
                pass
    except Exception as exc:
        logging.getLogger("inboxrake.mail").warning(
            "folder listing failed: %s: %s", type(exc).__name__, exc)
        raise HTTPException(500, mailops.error_text(
            exc, cfgmod.account_imap(acc.name)["host"],
            mailops.CONNECT_FAILED))
    rules = cfgmod.account_imap(acc.name).get("excluded_folders") or []
    # a folder can hold several roles (flagged \All and \Archive): report
    # the first in a fixed order, excluded if any of them is excluded
    role_of: dict[str, str] = {}
    held: dict[str, set[str]] = {}
    for role in (*mailops.EXCLUDED_ROLES, "archive"):
        if role in roles:
            role_of.setdefault(roles[role], role)
            held.setdefault(roles[role], set()).add(role)
    looks_like = found["looks_like"]
    delims = getattr(pairs, "delims", {})
    # Mails per folder from the local scan index (no IMAP round trip):
    # only folders the last scan actually saw appear.
    mail_counts: dict[str, int] = {}
    with acc.lock:
        for m in acc.index.values():
            mail_counts[m["folder"]] = mail_counts.get(m["folder"], 0) + 1
    return {
        "mail_counts": mail_counts,
        # one row per detected role: where it points, how it was found,
        # and - when several folders tie - the choices with their counts
        "special": [
            {"role": role, "raw": raw, "name": mailops.decode_mutf7(raw),
             "source": found["source"][role],
             "ambiguous": role in found["ambiguous"],
             "choices": [{"raw": c, "name": mailops.decode_mutf7(c),
                          "count": found["counts"].get(c)}
                         for c in found["choices"].get(role, [])]}
            for role, raw in roles.items()],
        "folders": [
            {"raw": f, "name": mailops.decode_mutf7(f),
             "delim": delims.get(f),
             "role": role_of.get(f),
             # how the role was found ("flag" / "name" / "override"), and
             # whether another folder is just as good a candidate
             "role_source": found["source"].get(role_of.get(f)),
             "ambiguous": role_of.get(f) in found["ambiguous"]
             or looks_like.get(f) in found["ambiguous"],
             "looks_like": looks_like.get(f),
             "view": f in views,
             "excluded": bool(held.get(f, set())
                              & set(mailops.EXCLUDED_ROLES))
             or looks_like.get(f) in mailops.EXCLUDED_ROLES
             or f in views
             or mailops.excluded(f, rules)
             or mailops.excluded(mailops.decode_mutf7(f), rules)}
            for f in names],
        "wildcards": [r for r in rules if r.strip().endswith("*")],
    }


@app.get("/api/search")
def get_search(q: str = Query(...),
               scope: Literal["meta", "body"] = Query("meta"),
               account: str | None = Query(None)):
    """{"mails": [...], "notes": [{key, params}]}. scope=body additionally
    asks the IMAP server to look inside message bodies (per-account
    `body_search` setting)."""
    acc = _acc(account)
    if scope == "body":
        mode = cfgmod.account_imap(acc.name).get("body_search")
        if mode == "disabled":
            raise HTTPException(
                400, "body search is disabled for this account")
        try:
            if mode == "local":
                return mailops.search_local(q, acc=acc)
            return mailops.search_body(q, acc=acc)
        except HTTPException:
            raise
        except Exception as exc:
            raise _internal_error(exc, acc)
    return {"mails": mailops.search_mails(q, acc=acc), "notes": []}


@app.get("/api/mails")
def get_mails(offset: int = Query(0, ge=0),
              limit: int = Query(100, ge=1, le=1000),
              sort: Literal["date", "size", "sender"] = Query("date"),
              dir: Literal["asc", "desc"] | None = Query(None),
              q: str = Query(""),
              slot: str = Query("", max_length=80),
              slot_kind: str = Query("all"),
              slot_period: str = Query("all"),
              slot_days: str = Query("0,1,2,3,4,5,6", max_length=20),
              tz: str = Query("", max_length=64),
              tzoff: int = Query(0, ge=-840, le=840),
              finding: str = Query("", max_length=80),
              account: str | None = Query(None)):
    """Flat "All mails" view: one page of the scan index as
    {total, offset, mails, ignored}. `finding` (a Rule checkup finding's
    id) narrows it to the mails that finding is about. `q` takes plain words plus the
    per-mail qualifiers age:/size:/att:/from:/domain:/folder:/is:unread|read/
    has:pinned/is:expired/is:auto/expired:<reasons>; group-level qualifiers (tag:, ai:, unread:<pct>, eng:, grade:, ...)
    do not apply per mail and are echoed back in `ignored`. No IMAP traffic."""
    arrival = None
    if slot:                    # "<from>-<to>": the arrival-rhythm slot
        try:
            lo, hi = (int(x) for x in slot.split("-"))
            arrival = rhythmmod.clean_slot({
                "kind": slot_kind, "period": slot_period, "from": lo, "to": hi,
                "days": [int(d) for d in slot_days.split(",")],
                "tz": tz, "offset": tzoff})
        except ValueError:
            raise HTTPException(400, "bad slot")
    acc = _acc(account)
    only = None
    if finding.startswith(allaccounts.COPIES_VIEW):
        # "Just show them" of the All accounts page: the mails that have an
        # exact copy in that other account (a name that is not the
        # workspace's is a 400 like everywhere)
        try:
            only = allaccounts.copy_handles(
                acc.name, finding[len(allaccounts.COPIES_VIEW):])
        except KeyError as exc:
            raise HTTPException(400, str(exc.args[0]))
    elif finding == pastdate.KEPT_VIEW:   # "Show them" of Mail past its date
        only = pastdate.kept_handles(acc)
    elif finding:               # "Show the N mails" of a Rule checkup finding
        if not rulecheckstore.valid_fingerprint(finding):
            raise HTTPException(400, "bad finding")
        only = rulecheckmod.finding_mails(acc, finding)
    return mailops.list_mails(offset, limit, sort, dir, q, acc,
                              slot=arrival, only=only)


@app.get("/api/export")
def get_export(grouping: str = Query("sender"),
               keys: list[str] | None = Query(None),
               account: str | None = Query(None)):
    """CSV of every group in `grouping`, or (when `keys` is given, e.g.
    `?keys=a&keys=b`) just those - the user's current selection instead
    of the whole view."""
    _check_grouping(grouping)
    acc = _acc(account)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["key", "label", "mails", "size_bytes", "unread", "first",
                "last", "tags", "ai_verdict", "ai_reason"])
    with acc.lock:
        all_recs = acc.state["groups"][grouping]
        wanted = all_recs.values() if keys is None \
            else (all_recs[k] for k in keys if k in all_recs)
        recs = sorted(wanted, key=lambda r: -r["count"])
        for r in recs:
            w.writerow(csvsafe.row([
                r["key"], r["label"], r["count"], r["size"],
                r["unread"], r["first"], r["last"],
                " ".join(r["tags"]),
                r["ai"]["verdict"] if r["ai"] else "",
                r["ai"]["reason"] if r["ai"] else ""]))
    return StreamingResponse(
        iter([buf.getvalue()]), media_type="text/csv",
        headers={"Content-Disposition":
                 f'attachment; filename="mail-groups-{grouping}.csv"'})


@app.get("/api/export_config")
def get_export_config():
    """Portable backup of settings + learned state. NO secrets: IMAP
    passwords, OAuth tokens / client secrets and the AI API key never leave
    the server (cfgmod.*_SECRET_FIELDS)."""
    cfg = cfgmod.load_config()
    data = {
        "version": 2, "app": "inboxrake",
        "config": {
            "accounts": {n: cfgmod.strip_account_secrets(b)
                         for n, b in cfg["accounts"].items()},
            "protected": cfgmod.normalize_protected(cfg.get("protected")),
            "categories": cfg.get("categories") or {},
            "keep_safe": cfgmod.keep_safe_of(cfg),
            "habits": cfgmod.habits_of(cfg),
            "ai": cfgmod.strip_ai_secrets(cfg["ai"]),
        },
        "rules": rulesmod.sealed(rulesmod.load_rules()),
        "verdicts": verdictstore.load(),
        "unsub": unsubstore.load(),
        "replied": {n: sorted(mailops.load_replied(accountsmod.get(n)))
                    for n in accountsmod.names()},
        # sender addresses the user filed in Smart (private; see the export
        # note in the UI - `replied` and the AI verdicts list addresses too)
        "knowledge": knowledgemod.export_section(),
        # per account: the verdicts / tags the user set per sender (private)
        "labels": labelstore.export_section(),
    }
    return StreamingResponse(
        iter([json.dumps(data, indent=1)]), media_type="application/json",
        headers={"Content-Disposition":
                 'attachment; filename="mailcleaner-config.json"'})


@app.post("/api/import_config")
def post_import_config(body: dict):
    """Apply an exported backup (v2 shape). Secrets are never importable;
    imported rules are forced back to report mode (safety floor)."""
    c = body.get("config") or {}
    update = {k: c[k] for k in ("accounts", "protected", "categories", "keep_safe",
                         "habits", "ai") if k in c}
    if isinstance(update.get("accounts"), dict):
        update["accounts"] = {
            n: cfgmod.strip_account_secrets(b) if isinstance(b, dict) else b
            for n, b in update["accounts"].items()}
    if isinstance(update.get("ai"), dict):
        update["ai"] = cfgmod.strip_ai_secrets(update["ai"])
    try:
        cfgmod.update_config(update, safe_import=True)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    # The sender knowledge goes in AFTER the config (a `cat:` entry needs its
    # category) and BEFORE the rebuild below. Absent in older backups.
    nknowledge = knowledgemod.import_section(body.get("knowledge"))
    # Imported protected entries / categories / knowledge change Smart
    # placement.
    mailops.rebuild_smart_all()

    nrules = 0
    skipped_rules: list[str] = []
    if isinstance(body.get("rules"), list):
        for r in rulesmod.load_rules():
            rulesmod.delete_rule(r["id"])
        for r in body["rules"]:
            if not isinstance(r, dict):
                continue
            try:
                # always lands in report mode; a filter with mistyped parts
                # (a backup of a flagged rule) comes in flagged, its execute
                # runs blocked
                # an assistant's proposal comes back as the user's own rule
                if r.get("origin") == rulesmod.ORIGIN_MCP:
                    r = {**r, "origin": "manual"}
                rulesmod.create_rule(r, lenient_filter=True)
                nrules += 1
            except ValueError:
                skipped_rules.append(str(r.get("name") or "?")[:80])

    def _import_groupings(entries: dict, account: str | None) -> int:
        n = 0
        for grouping, verd in entries.items():
            if grouping in GROUPINGS and isinstance(verd, dict):
                clean = {k: v for k, v in verd.items()
                         if isinstance(v, dict) and "verdict" in v}
                verdictstore.save(grouping, clean, account)
                n += len(clean)
        return n

    nlabels = labelstore.import_section(body.get("labels"),
                                        set(accountsmod.names()))
    if nlabels:
        for name in accountsmod.names():
            labelsmod.refresh(accountsmod.get(name),
                              labelstore.load_account(name))

    nverdicts = 0
    verdicts = body.get("verdicts")
    if isinstance(verdicts, dict):
        mails = verdicts.get("_mails")
        if isinstance(mails, dict):
            clean = {k: v for k, v in mails.items()
                     if v in ("delete_safe", "review", "keep")}
            verdictstore.save_mails(clean)
            nverdicts += len(clean)
        if isinstance(verdicts.get("accounts"), dict):
            known = set(accountsmod.names())
            for name, entries in verdicts["accounts"].items():
                if name in known and isinstance(entries, dict):
                    nverdicts += _import_groupings(entries, name)

    def _import_replied(acc, entries: list) -> int:
        mailops.load_replied(acc)
        addrs = {str(a).strip().lower() for a in entries
                 if isinstance(a, str) and "@" in a}
        new = len(addrs - acc.replied)
        acc.replied.update(addrs)
        mailops.save_replied(acc)
        return new

    nreplied = 0
    replied = body.get("replied")
    if isinstance(replied, dict):                        # per account
        known = set(accountsmod.names())
        for name, entries in replied.items():
            if name in known and isinstance(entries, list):
                nreplied += _import_replied(accountsmod.get(name), entries)

    # Absent in backups taken before bulk unsubscribe existed. Merges (like
    # every other import path) so restoring an older backup never erases
    # unsubscribe records made since.
    nunsub = 0
    if isinstance(body.get("unsub"), dict):
        nunsub = unsubstore.merge_import(body["unsub"],
                                         set(accountsmod.names()))

    logging.getLogger("inboxrake.mail").info(
        "config import: %d rules, %d verdicts, %d replied addrs, "
        "%d unsubscribed senders, %d knowledge entries", nrules, nverdicts,
        nreplied, nunsub, nknowledge)
    return {"ok": True, "rules": nrules, "verdicts": nverdicts,
            "replied": nreplied, "unsub": nunsub, "knowledge": nknowledge,
            "skipped_rules": skipped_rules}


@app.get("/api/events")
async def get_events(account: str | None = Query(None)):
    """Server-sent events: streams ONE account's slim status (~1/s).
    Group lists are NOT included - clients refetch /api/state when the
    payload's groups_rev changes."""
    acc = _acc(account)

    async def gen():
        while True:
            yield f"data: {json.dumps(mailops.public_status(acc))}\n\n"
            await asyncio.sleep(1.0)
    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache",
                                      "X-Accel-Buffering": "no"})


@app.get("/api/config")
def get_config():
    return cfgmod.masked_config(cfgmod.load_config())


@app.get("/api/accounts/summary")
def get_accounts_summary():
    """Per account of this workspace: what its last scan holds (mails, bytes,
    when, current job status). The account switcher's cards; read from the
    in-memory state / restored snapshot, so no mail server is contacted."""
    out = {}
    for name in accountsmod.names():
        acc = accountsmod.get(name)
        with acc.lock:
            senders = acc.state["groups"].get("sender") or {}
            out[name] = {
                "status": acc.state["status"],
                "scanned_ts": acc.state["scanned_ts"],
                "mails": sum(r["count"] for r in senders.values()),
                "size": sum(r["size"] for r in senders.values())}
    return out


@app.get("/api/accounts/overview")
def get_accounts_overview(since: str | None = Query(None, max_length=4000)):
    """The All accounts PAGE (read-only, no mail server is contacted, no
    account is selected): per account of this workspace its size, mails, new
    mails and last scan, plus the senders that write to more than one account
    (see allaccounts.py). `since` = a JSON object {account: epoch seconds},
    the visit each account's "+N new" counts from; anything unreadable is
    ignored."""
    marks: dict[str, float] = {}
    try:
        raw = json.loads(since) if since else {}
    except ValueError:
        raw = {}
    if isinstance(raw, dict):
        for name, ts in raw.items():
            if isinstance(ts, (int, float)) and not isinstance(ts, bool) \
                    and 0 <= ts < 1e11:
                marks[str(name)] = float(ts)
    return allaccounts.build(marks)


@app.get("/api/accounts/copies")
def get_accounts_copies():
    """"Same mails in several accounts": the exact copies (same Message-ID and
    size) per pair of accounts, with what a move to Trash in either would take
    (pinned and protected taken out) - see allaccounts.py. Read-only, no mail
    server, selects nothing."""
    return allaccounts.copies()


class CopiesTrashBody(BaseModel):
    keep: str = Field(min_length=1, max_length=200)
    drop: str = Field(min_length=1, max_length=200)
    # how many copies the user confirmed: more than that is refused
    expect: int = Field(ge=0, le=10_000_000)


@app.post("/api/accounts/copies/trash")
def post_accounts_copies_trash(body: CopiesTrashBody):
    """Move the copies in `drop` of the mails `keep` holds to Trash: one step
    in `drop` (its own Undo and Activity entry), worked out again here from
    both accounts as they are now and checked on the two mail servers (read
    only); never more than `expect`; `keep` is never touched."""
    try:
        return allaccounts.trash_copies(body.keep, body.drop, body.expect)
    except KeyError as exc:
        raise HTTPException(400, str(exc.args[0]))
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))
    except Exception as exc:
        raise _internal_error(exc, None)


@app.get("/api/accounts/search")
def get_accounts_search(q: str = Query(..., max_length=500),
                        scope: Literal["meta", "body"] = Query("meta")):
    """Search over EVERY account of this workspace (see allaccounts.search):
    hits and notes carry their account, hits whether they are pinned or from
    a protected sender, plus the senders that match. Nothing is selected."""
    return allaccounts.search(q, body=scope == "body")


def _keep_caller_signed_in(request: Request, response: Response,
                           old_sub: str | None) -> None:
    """After THIS request signed everyone out (new epoch) the person who did
    it keeps their own browser signed in: a fresh cookie for the identity
    that fits the CURRENT mode (a password session has no identity in SSO
    mode). Never called for a request that merely overlapped someone else's
    change."""
    mode = cfgmod.load_server()["auth"]["mode"]
    if mode == "password":
        sub = "password"
    elif mode == "oidc" and old_sub and old_sub != "password":
        sub = old_sub
    else:
        return
    _set_session(response, request, sub)


@app.post("/api/auth/sign_out_all")
def post_sign_out_all(request: Request, response: Response):
    """Admin only: every session cookie issued so far stops working (the
    caller's own browser gets a fresh one)."""
    if not cfgmod.is_admin():
        raise HTTPException(403, "admin only")
    old_sub = _session_sub(request)
    authmod.renew_epoch()
    logging.getLogger("inboxrake.auth").info("all sessions signed out")
    _keep_caller_signed_in(request, response, old_sub)
    return {"ok": True}


@app.post("/api/config")
def post_config(body: dict, request: Request, response: Response):
    old_sub = _session_sub(request)
    if body.get("reset_ai_stats"):
        cfgmod.reset_stats()
    if body.get("clear_ai_verdicts"):
        verdictstore.clear()
        mailops.clear_ai_marks()
    try:
        cfg = cfgmod.update_config(body)
    except PermissionError as exc:
        if exc.errno is not None:       # the OS refused a write, not "not admin"
            raise                       # -> _data_dir_guard words it
        raise HTTPException(403, str(exc))
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    # Leaving "local" mode (for the account being edited) wipes its index.
    imap_in = body.get("imap") if isinstance(body.get("imap"), dict) else {}
    if imap_in.get("body_search") in ("disabled", "server"):
        bodyindex.drop(str(body.get("account") or accountsmod.default_name()))
    if body.get("delete_account"):
        accountsmod.drop(str(body["delete_account"]))
        mailops.drop_snapshot(str(body["delete_account"]))
        mailops.drop_undo(str(body["delete_account"]))
        removejournal.drop(str(body["delete_account"]),
                           tenants.current(), mailops.SNAPSHOT_DIR)
        bodyindex.drop(str(body["delete_account"]))
        unsubstore.drop_account(str(body["delete_account"]))
        aisortstore.drop_account(str(body["delete_account"]))
        presetsmod.drop_account(str(body["delete_account"]))
        digestmod.drop_account(str(body["delete_account"]))
        knownsenders.drop_account(str(body["delete_account"]))
        pinstore.drop_account(str(body["delete_account"]))
        habitstore.drop_account(str(body["delete_account"]))
        substore.drop_account(str(body["delete_account"]))
        rulecheckstore.drop_account(str(body["delete_account"]))
        senderchanges.drop_account(str(body["delete_account"]))
        waitstore.drop_account(str(body["delete_account"]))
        snoozestore.drop_account(str(body["delete_account"]))
        addressstore.drop_account(str(body["delete_account"]))
        labelstore.drop_account(str(body["delete_account"]))
        dupstore.drop_account(str(body["delete_account"]))
        assistanttokens.drop_account(tenants.current().id,
                                     str(body["delete_account"]))
        rulesmod.drop_account(str(body["delete_account"]))
        autoscanmod.drop_account(str(body["delete_account"]))
        accountcopy.drop_account(str(body["delete_account"]))
        copystore.drop_account(str(body["delete_account"]))
        checkinstore.drop_account(str(body["delete_account"]))
    if isinstance(body.get("rename_account"), dict):
        # The config rename succeeded - carry every per-account artifact
        # (runtime state, verdicts, unsubscribes, replied cache, stats,
        # rules) along.
        old = str(body["rename_account"].get("from") or "")
        new = str(body["rename_account"].get("to") or "").strip()[:60]
        if old != new:
            accountsmod.rename(old, new)
            mailops.rename_snapshot(old, new)
            mailops.rename_undo(old, new)
            removejournal.rename(old, new, tenants.current(),
                                 mailops.SNAPSHOT_DIR)
            bodyindex.rename(old, new)
            verdictstore.rename_account(old, new)
            aisortstore.rename_account(old, new)
            unsubstore.rename_account(old, new)
            mailops.rename_replied_account(old, new)
            statsmod.rename_account(old, new)
            rulesmod.rename_account(old, new)
            presetsmod.rename_account(old, new)
            digestmod.rename_account(old, new)
            knownsenders.rename_account(old, new)
            pinstore.rename_account(old, new)
            habitstore.rename_account(old, new)
            substore.rename_account(old, new)
            rulecheckstore.rename_account(old, new)
            senderchanges.rename_account(old, new)
            waitstore.rename_account(old, new)
            snoozestore.rename_account(old, new)
            addressstore.rename_account(old, new)
            labelstore.rename_account(old, new)
            dupstore.rename_account(old, new)
            autoscanmod.rename_account(old, new)
            accountcopy.rename_account(old, new)
            copystore.rename_account(old, new)
            checkinstore.rename_account(old, new)
            auditlog.rename_account(old, new)
            assistanttokens.rename_account(tenants.current().id, old, new)
            logging.getLogger("inboxrake.mail").info(
                "account renamed: %r -> %r (state, verdicts, unsubscribes, "
                "replied, stats, rules, presets, digest, known senders, "
                "pins, auto-scan, audit log migrated)", old, new)
    # Own-row threshold or protected list changed -> smart rows re-derive
    # (no-op otherwise, so unrelated saves never reshuffle the list).
    mailops.rebuild_smart_all()
    if cfgmod.sessions_renewed():
        _keep_caller_signed_in(request, response, old_sub)
    return cfgmod.masked_config(cfg)


# Static React bundle (single-page app: unknown paths fall back to index.html)
if STATIC_DIR.is_dir():
    if (STATIC_DIR / "assets").is_dir():       # a bare placeholder has none
        app.mount("/assets", StaticFiles(directory=STATIC_DIR / "assets"),
                  name="assets")

    # Resolve the base ONCE: comparing a resolved child against an
    # unresolved (possibly relative or symlinked) base would break the
    # containment check below.
    _STATIC_ROOT = STATIC_DIR.resolve()

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        # An unknown API path must be a real 404, not the HTML shell with
        # a 200 - clients and probes would otherwise take it for success.
        # The same for /.well-known (MCP clients probe for OAuth metadata
        # there after a 401), /oauth (a typo must not look like the app) and
        # any stray /mcp path.
        if path in ("api", "mcp", "oauth", ".well-known") or path.startswith(
                ("api/", "mcp/", "oauth/", ".well-known/")):
            raise HTTPException(404, "not found")
        # Containment check: `path` is percent-decoded and may contain ../ or
        # be absolute (pathlib discards the left side then) - never serve
        # anything that resolves outside the static dir. CodeQL's
        # py/path-injection sanitizer model does not recognize
        # Path.is_relative_to() as a guard (confirmed against its query
        # source - no built-in or stdlib-modeled sanitizer covers it), so
        # it flags both returns below despite the check actually being
        # correct; test_spa_fallback_is_contained exercises real traversal
        # payloads (../, double-encoded, absolute) and asserts none escape.
        file = (_STATIC_ROOT / path).resolve()
        # codeql[py/path-injection]
        if path and file.is_relative_to(_STATIC_ROOT) and file.is_file():
            # codeql[py/path-injection]
            return FileResponse(file)
        # index.html references the CURRENT build's hashed /assets bundle -
        # it must always be revalidated, or an installed PWA can keep
        # showing a stale shell (and stale hashed bundle) indefinitely.
        return FileResponse(_STATIC_ROOT / "index.html",
                             headers={"Cache-Control": "no-cache"})


_SECURITY_HEADERS = {
    "X-Frame-Options": "DENY",
    "Content-Security-Policy": "frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "same-origin",
}


# Added before the security-headers middleware, so it is the outermost
# check on the request yet its 413 still carries the headers.
app.add_middleware(bodylimit.BodyLimit, public=_PUBLIC_API)


# Registered last = outermost, so it also covers the 401/403 answers other
# middleware return without calling the app.
@app.middleware("http")
async def _security_headers(request: Request, call_next):
    resp = await call_next(request)
    for name, value in _SECURITY_HEADERS.items():
        resp.headers[name] = value
    if request.url.path == "/sw.js":
        # The service worker is re-fetched on every start, so a new build's
        # worker (and the push handling in it) is picked up.
        resp.headers["Cache-Control"] = "no-cache"
    return resp
