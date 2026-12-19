import base64
import copy
import hashlib
import hmac
import json
import os
import queue
import re
import secrets
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.parse import quote, urlparse

import requests
from requests.adapters import HTTPAdapter
from flask import Flask, Response, jsonify, redirect, render_template, request, send_from_directory, stream_with_context
from flask_cors import CORS


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
STATIC_DIR = os.path.join(BASE_DIR, "static")
MEDIA_DIR = os.path.join(STATIC_DIR, "uploads")

app = Flask(__name__, template_folder="templates", static_folder="static")
app.json.ensure_ascii = False
CORS(app)

PORT = int(os.environ.get("PORT", 5002))
MAIN_APP_URL = os.environ.get("MAIN_APP_URL", "http://localhost:5000").strip().rstrip("/") or "http://localhost:5000"
BOARD_SITE_URL = os.environ.get("BOARD_SITE_URL", "http://localhost:5001").strip().rstrip("/") or "http://localhost:5001"
BOARD_ID = os.environ.get("BOARD_ID", "ST-BOARD-CH01").strip()

OPENAI_API_KEY = os.environ.get(
    "OPENAI_API_KEY",
    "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",
).strip()

# --- External Image Request / Sender Module Webhook ---
IMAGE_REQUEST_API_KEY = (
    os.environ.get("IMAGE_REQUEST_API_KEY")
    or "taaraa_img_req_9f4c2b8e7a1d6053c8b2e4f1a9d7c305"
).strip()
IMAGE_SENDER_WEBHOOK_URL = (
    os.environ.get("IMAGE_SENDER_WEBHOOK_URL")
    or "http://127.0.0.1:5001/api/image-requests/webhook"
).strip()


# ===========================================================================
# Supabase Database (Postgres app_documents + Storage Bucket) Credentials
# ===========================================================================

SUPABASE_URL = (
    os.environ.get("SUPABASE_URL")
    or "https://merscfrtbbufafegohcl.supabase.co"
).strip().rstrip("/")
SUPABASE_PUBLISHABLE_KEY = (
    os.environ.get("SUPABASE_PUBLISHABLE_KEY")
    or "sb_publishable_adieypxkANto0yfIfH1rkA_hYSmmhLe"
).strip()
SUPABASE_SECRET_KEY = (
    os.environ.get("SUPABASE_SECRET_KEY")
    or os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    or "sb_secret_rX8SNSPN723FWb3ASsg09w_7_jpI97h"
).strip()
SUPABASE_JWKS_URL = (
    os.environ.get("SUPABASE_JWKS_URL")
    or "https://merscfrtbbufafegohcl.supabase.co/auth/v1/.well-known/jwks.json"
).strip()
SUPABASE_BUCKET = (os.environ.get("SUPABASE_BUCKET") or "TaaraOS").strip() or "TaaraOS"
SUPABASE_PUBLIC_BASE = (
    os.environ.get("SUPABASE_PUBLIC_BASE")
    or f"{SUPABASE_URL}/storage/v1/object/public/{SUPABASE_BUCKET}"
).strip().rstrip("/")

# JSON data lives in Postgres table app_documents (auto = use table when it exists, else bucket)
SUPABASE_STORAGE_MODE = (os.environ.get("SUPABASE_STORAGE_MODE") or "auto").strip().lower() or "auto"
SUPABASE_DB_TABLE = (os.environ.get("SUPABASE_DB_TABLE") or "app_documents").strip() or "app_documents"
SUPABASE_MIRROR_TO_BUCKET = str(os.environ.get("SUPABASE_MIRROR_TO_BUCKET", "1")).strip().lower() in ("1", "true", "yes", "on")

VALID_ROLES = ("printer", "fabricator", "logistics", "installer", "proof-runner")
BOARD_PROCESS_SEQUENCE = (
    {"step": 1, "role": "fabricator", "label": "Fabricator", "processLabel": "Process 1"},
    {"step": 2, "role": "printer", "label": "Printer", "processLabel": "Process 2"},
    {"step": 3, "role": "logistics", "label": "Logistics", "processLabel": "Process 3"},
    {"step": 4, "role": "installer", "label": "Installer", "processLabel": "Process 4"},
    {"step": 5, "role": "proof-runner", "label": "Proof Runner", "processLabel": "Process 5"},
)
_STATUS_WEIGHT = {
    "completed": 3,
    "dispatched": 2,
    "uploaded": 2,
    "pending": 1,
    "locked": 0,
}

def _build_pooled_session() -> requests.Session:
    s = requests.Session()
    adapter = HTTPAdapter(pool_connections=24, pool_maxsize=24, max_retries=1)
    s.mount("https://", adapter)
    s.mount("http://", adapter)
    return s


_SESSION = _build_pooled_session()
_TLS = threading.local()


def _get_session() -> requests.Session:
    s = getattr(_TLS, "session", None)
    if s is None:
        s = _build_pooled_session()
        _TLS.session = s
    return s


_LOCK = threading.RLock()
_CACHE_LOCK = threading.RLock()
_JSON_CACHE: dict[str, tuple[float, str, object]] = {}
_IMG_LIST_CACHE: dict[str, object] = {"ts": 0.0, "data": None, "refreshing": False}
_JSON_TTL = 1.5
_IMG_TTL = 12.0
_SYNC_LOCK = threading.RLock()
_SYNC_VERSION = 1
_LAST_SYNC_META: dict[str, object] = {"version": 1, "reason": "init", "ts": ""}
_SSE_SUBSCRIBERS: set[queue.Queue] = set()
_WATCHER_STARTED = False
_IS_SERVERLESS = bool(os.environ.get("VERCEL") or os.environ.get("AWS_LAMBDA_FUNCTION_NAME"))
_HOT_WATCH_PATHS = (
    "records/workspace.json",
    "json_db/campaigns.json",
    "records/stakeholder_dispatches.json",
    "json_db/board_workflow.json",
    "records/app_state.json",
    "json_db/board_signals.json",
    "json_db/brand_creatives.json",
    "records/ibox_feeds.json",
)
_TABLE_STATE: dict[str, object] = {"available": None, "checkedAt": 0.0}
_SUPABASE_AUTH_STATE: dict[str, object] = {
    "mode": "unknown",
    "canWrite": False,
    "secretKeyValid": False,
    "warning": None,
}


def _get_sync_version() -> int:
    with _SYNC_LOCK:
        return _SYNC_VERSION


def _bump_sync_version(reason: str = "update", meta: dict | None = None) -> int:
    global _SYNC_VERSION
    now_iso = datetime.now(timezone.utc).isoformat()
    with _SYNC_LOCK:
        _SYNC_VERSION += 1
        ver = _SYNC_VERSION
        payload = {"version": ver, "reason": reason, "ts": now_iso, **(meta or {})}
        _LAST_SYNC_META.clear()
        _LAST_SYNC_META.update(payload)
        dead = []
        for q in list(_SSE_SUBSCRIBERS):
            try:
                q.put_nowait(payload)
            except Exception:
                dead.append(q)
        for q in dead:
            _SSE_SUBSCRIBERS.discard(q)
        return ver


def invalidate_supabase_cache(paths: list[str] | None = None, reason: str = "invalidate") -> int:
    with _CACHE_LOCK:
        if paths:
            for p in paths:
                clean = (p or "").lstrip("/")
                _JSON_CACHE.pop(clean, None)
        else:
            _JSON_CACHE.clear()
            _IMG_LIST_CACHE["ts"] = 0.0
    return _bump_sync_version(reason, {"invalidated": paths or "all"})


def _auth_headers(extra: dict | None = None) -> dict:
    headers = {
        "apikey": SUPABASE_SECRET_KEY,
        "Authorization": f"Bearer {SUPABASE_SECRET_KEY}",
    }
    if extra:
        headers.update(extra)
    return headers


def _publishable_headers(extra: dict | None = None) -> dict:
    headers = {
        "apikey": SUPABASE_PUBLISHABLE_KEY,
        "Authorization": f"Bearer {SUPABASE_PUBLISHABLE_KEY}",
    }
    if extra:
        headers.update(extra)
    return headers


def _is_auth_rejection(resp) -> bool:
    if resp is None:
        return False
    if resp.status_code in (401, 403):
        return True
    if resp.status_code == 400:
        txt = (resp.text or "").lower()
        return (
            "unauthorized" in txt
            or "invalid compact jws" in txt
            or "accessdenied" in txt
            or "unregistered api key" in txt
            or "invalid jwt" in txt
        )
    return False


def _set_auth_state(mode: str, can_write: bool, secret_valid: bool, warning: str | None = None) -> None:
    _SUPABASE_AUTH_STATE["mode"] = mode
    _SUPABASE_AUTH_STATE["canWrite"] = bool(can_write)
    _SUPABASE_AUTH_STATE["secretKeyValid"] = bool(secret_valid)
    _SUPABASE_AUTH_STATE["warning"] = warning


def get_supabase_auth_state() -> dict:
    return dict(_SUPABASE_AUTH_STATE)


def ensure_bucket_exists() -> tuple[bool, dict, str | None]:
    """Create the public Supabase storage bucket if it does not exist yet."""
    try:
        resp = _get_session().post(
            f"{SUPABASE_URL}/storage/v1/bucket",
            json={"id": SUPABASE_BUCKET, "name": SUPABASE_BUCKET, "public": True},
            headers=_auth_headers({"Content-Type": "application/json"}),
            timeout=12,
        )
        if resp.ok or resp.status_code == 409 or "already exists" in (resp.text or "").lower():
            return True, (resp.json() if resp.content else {"id": SUPABASE_BUCKET, "public": True}), None
        return False, {}, f"Supabase bucket create HTTP {resp.status_code}: {resp.text[:200]}"
    except Exception as err:
        return False, {}, str(err)


def normalize_role(raw_role: str) -> str:
    r = (raw_role or "").strip().lower().replace("_", "-")
    return r if r in VALID_ROLES else ""


def is_supabase_url(url: str | None) -> bool:
    return bool(
        url
        and isinstance(url, str)
        and (
            f"{SUPABASE_URL}/storage/v1/object/public/" in url
            or ".supabase.co/storage/v1/object/public/" in url
        )
    )


def get_masked_summary() -> str:
    host = SUPABASE_URL.replace("https://", "").replace("http://", "")
    return f"supabase://{host}/storage/{SUPABASE_BUCKET}"


def _probe_supabase_key(api_key: str) -> tuple[bool, str | None]:
    """Verify whether a Supabase API key is registered for this project via /auth/v1/health."""
    if not api_key:
        return False, "Missing API key"
    try:
        r = _get_session().get(
            f"{SUPABASE_URL}/auth/v1/health",
            headers={"apikey": api_key},
            timeout=8,
        )
        if r.ok:
            return True, None
        return False, f"HTTP {r.status_code}: {r.text[:160]}"
    except Exception as err:
        return False, str(err)


def check_bucket_health() -> tuple[bool, dict, int, str | None]:
    start = time.time()
    try:
        sec_ok, sec_probe_err = _probe_supabase_key(SUPABASE_SECRET_KEY)
        if sec_ok:
            resp = _get_session().get(
                f"{SUPABASE_URL}/storage/v1/bucket/{quote(SUPABASE_BUCKET, safe='')}",
                headers=_auth_headers(),
                timeout=12,
            )
            latency_ms = int((time.time() - start) * 1000)
            if resp.ok:
                _set_auth_state("secret", True, True, None)
                return True, resp.json(), latency_ms, None
            if resp.status_code == 404 or (resp.status_code == 400 and "nosuchbucket" in (resp.text or "").lower()):
                created_ok, created_info, create_err = ensure_bucket_exists()
                if created_ok:
                    _set_auth_state("secret", True, True, None)
                    return True, created_info, int((time.time() - start) * 1000), None
                _set_auth_state("disconnected", False, False, create_err)
                return False, {}, int((time.time() - start) * 1000), create_err

        # Secret key unregistered/rejected — verify publishable key + public bucket access
        pub_ok, _pub_err = _probe_supabase_key(SUPABASE_PUBLISHABLE_KEY)
        secret_err = (
            f"SUPABASE_SECRET_KEY rejected by Supabase ({sec_probe_err or 'Unregistered API key'}). "
            "Paste the active Secret key from Supabase Dashboard → Project Settings → API Keys into app.py, "
            "or run supabase_schema.sql in SQL Editor to allow TaaraOS bucket writes."
        )
        for probe_path in ("records/app_state.json", "records/workspace.json", "json_db/board_workflow.json"):
            pub_resp = _get_session().get(
                f"{SUPABASE_PUBLIC_BASE}/{quote(probe_path, safe='/')}",
                timeout=10,
            )
            if pub_resp.ok:
                _set_auth_state("publishable-readonly", False, False, secret_err)
                return True, {"id": SUPABASE_BUCKET, "public": True, "authMode": "publishable-readonly"}, int((time.time() - start) * 1000), secret_err

        if pub_ok:
            _set_auth_state("publishable-readonly", False, False, secret_err)
            return True, {"id": SUPABASE_BUCKET, "public": True, "authMode": "publishable-readonly"}, int((time.time() - start) * 1000), secret_err

        jwks_resp = _get_session().get(SUPABASE_JWKS_URL, timeout=8)
        if jwks_resp.ok:
            _set_auth_state("publishable-readonly", False, False, secret_err)
            return True, {"id": SUPABASE_BUCKET, "public": True, "authMode": "publishable-readonly"}, int((time.time() - start) * 1000), secret_err

        latency_ms = int((time.time() - start) * 1000)
        _set_auth_state("disconnected", False, False, secret_err)
        return False, {}, latency_ms, secret_err
    except Exception as err:
        latency_ms = int((time.time() - start) * 1000)
        _set_auth_state("disconnected", False, False, str(err))
        return False, {}, latency_ms, str(err)


# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Supabase Postgres Table (app_documents) + Bucket Mirror JSON Operations
# ---------------------------------------------------------------------------

def _use_db_table() -> bool:
    """Return True when Postgres table app_documents should be used for JSON documents."""
    if SUPABASE_STORAGE_MODE == "bucket":
        return False
    if SUPABASE_STORAGE_MODE == "table":
        return True
    now = time.time()
    avail = _TABLE_STATE.get("available")
    checked_at = float(_TABLE_STATE.get("checkedAt") or 0.0)
    if avail is True:
        return True
    if avail is False and (now - checked_at) < 60.0:
        return False
    try:
        resp = _get_session().get(
            f"{SUPABASE_URL}/rest/v1/{quote(SUPABASE_DB_TABLE, safe='')}?select=path&limit=1",
            headers=_auth_headers(),
            timeout=10,
        )
        ok = resp.ok
        _TABLE_STATE["available"] = ok
        _TABLE_STATE["checkedAt"] = now
        if ok:
            _set_auth_state("secret", True, True, None)
        return ok
    except Exception:
        _TABLE_STATE["available"] = False
        _TABLE_STATE["checkedAt"] = now
        return False


def _read_table_doc(clean_path: str) -> tuple[bool, object, str]:
    """Read a single JSON document from Postgres app_documents. Returns (found, data, marker)."""
    resp = _get_session().get(
        f"{SUPABASE_URL}/rest/v1/{quote(SUPABASE_DB_TABLE, safe='')}",
        params={"path": f"eq.{clean_path}", "select": "path,data,version,updated_at", "limit": "1"},
        headers=_auth_headers(),
        timeout=15,
    )
    if not resp.ok:
        raise RuntimeError(f"Postgres table read({clean_path}) HTTP {resp.status_code}: {resp.text[:200]}")
    rows = resp.json() if resp.content else []
    if not rows:
        return False, None, ""
    row = rows[0] or {}
    marker = f"v{row.get('version', '')}:{row.get('updated_at', '')}"
    return True, row.get("data"), marker


def _read_table_docs_batch(paths: list[str]) -> dict[str, tuple[object, str]]:
    """Read multiple JSON documents from Postgres app_documents in ONE PostgREST query."""
    clean_paths = list(dict.fromkeys([(p or "").lstrip("/") for p in paths if p]))
    if not clean_paths:
        return {}
    in_expr = "(" + ",".join(clean_paths) + ")"
    resp = _get_session().get(
        f"{SUPABASE_URL}/rest/v1/{quote(SUPABASE_DB_TABLE, safe='')}",
        params={"path": f"in.{in_expr}", "select": "path,data,version,updated_at"},
        headers=_auth_headers(),
        timeout=15,
    )
    if not resp.ok:
        raise RuntimeError(f"Postgres batch read HTTP {resp.status_code}: {resp.text[:200]}")
    rows = resp.json() if resp.content else []
    found = {}
    for row in rows or []:
        if not isinstance(row, dict) or not row.get("path"):
            continue
        p = str(row["path"]).lstrip("/")
        marker = f"v{row.get('version', '')}:{row.get('updated_at', '')}"
        found[p] = (row.get("data"), marker)
    return found


def _write_table_docs_batch(items: list[tuple[str, object]]) -> None:
    """Upsert one or more JSON documents into Postgres app_documents in ONE PostgREST call."""
    if not items:
        return
    now_iso = datetime.now(timezone.utc).isoformat()
    dedup: dict[str, object] = {}
    for path, payload in items:
        clean_path = (path or "").lstrip("/")
        if clean_path:
            dedup[clean_path] = payload
    rows = [{"path": p, "data": val, "updated_at": now_iso} for p, val in dedup.items()]
    resp = _get_session().post(
        f"{SUPABASE_URL}/rest/v1/{quote(SUPABASE_DB_TABLE, safe='')}",
        params={"on_conflict": "path"},
        json=rows,
        headers=_auth_headers({
            "Content-Type": "application/json",
            "Prefer": "resolution=merge-duplicates,return=minimal",
        }),
        timeout=20,
    )
    if not resp.ok:
        raise RuntimeError(f"Postgres table upsert HTTP {resp.status_code}: {resp.text[:200]}")
    _set_auth_state("secret", True, True, None)
    now = time.time()
    marker = f"w:{now_iso}"
    with _CACHE_LOCK:
        for p, val in dedup.items():
            _JSON_CACHE[p] = (now, marker, copy.deepcopy(val))
    _bump_sync_version("local_write", {"paths": list(dedup.keys())})


def _read_storage_bucket_json_raw(clean_path: str, default=None, cached_etag: str = "", cached_val=None, has_cached: bool = False):
    cond_hdrs = {"Cache-Control": "no-cache"}
    if cached_etag and not cached_etag.startswith(("v", "w:")):
        cond_hdrs["If-None-Match"] = cached_etag

    if _SUPABASE_AUTH_STATE.get("mode") == "publishable-readonly":
        pub_url = f"{SUPABASE_PUBLIC_BASE}/{quote(clean_path, safe='/')}"
        resp = _get_session().get(pub_url, headers=cond_hdrs, timeout=15)
    else:
        url = f"{SUPABASE_URL}/storage/v1/object/{quote(SUPABASE_BUCKET, safe='')}/{quote(clean_path, safe='/')}"
        resp = _get_session().get(
            url,
            headers=_auth_headers(cond_hdrs),
            timeout=15,
        )
        if _is_auth_rejection(resp):
            _set_auth_state(
                "publishable-readonly",
                False,
                False,
                f"Supabase secret key rejected (HTTP {resp.status_code}). Running in read-only mode until SUPABASE_SECRET_KEY is updated.",
            )
            pub_url = f"{SUPABASE_PUBLIC_BASE}/{quote(clean_path, safe='/')}"
            resp = _get_session().get(pub_url, headers=cond_hdrs, timeout=15)

    if resp.status_code == 304 and has_cached:
        with _CACHE_LOCK:
            _JSON_CACHE[clean_path] = (time.time(), cached_etag, cached_val)
        return copy.deepcopy(cached_val)

    if resp.status_code == 404 or (
        resp.status_code == 400 and ("not_found" in resp.text or "Object not found" in resp.text)
    ):
        val = copy.deepcopy(default)
        with _CACHE_LOCK:
            _JSON_CACHE[clean_path] = (time.time(), "", copy.deepcopy(val))
        return val
    if not resp.ok:
        raise RuntimeError(f"Supabase read_bucket_json({clean_path}) HTTP {resp.status_code}: {resp.text[:200]}")

    new_etag = (resp.headers.get("ETag") or "").strip()
    parsed = resp.json() if resp.content else copy.deepcopy(default)
    with _CACHE_LOCK:
        _JSON_CACHE[clean_path] = (time.time(), new_etag, copy.deepcopy(parsed))
    if new_etag and cached_etag and new_etag != cached_etag:
        _bump_sync_version("remote_update", {"path": clean_path})
    return parsed


def _write_storage_bucket_json_raw(clean_path: str, payload) -> dict:
    url = f"{SUPABASE_URL}/storage/v1/object/{quote(SUPABASE_BUCKET, safe='')}/{quote(clean_path, safe='/')}"
    body_bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    extra_hdrs = {
        "Content-Type": "application/json",
        "Cache-Control": "no-cache",
        "x-upsert": "true",
    }
    resp = _get_session().post(
        url,
        data=body_bytes,
        headers=_auth_headers(extra_hdrs),
        timeout=20,
    )
    if _is_auth_rejection(resp) and SUPABASE_PUBLISHABLE_KEY:
        resp = _get_session().post(
            url,
            data=body_bytes,
            headers=_publishable_headers(extra_hdrs),
            timeout=20,
        )
        if resp.ok:
            _set_auth_state("publishable-readwrite", True, False, None)
    elif resp.ok:
        _set_auth_state("secret", True, True, None)
    if not resp.ok:
        raise RuntimeError(f"Supabase write_bucket_json({clean_path}) HTTP {resp.status_code}: {resp.text[:200]}")

    new_etag = (resp.headers.get("ETag") or "").strip()
    with _CACHE_LOCK:
        _JSON_CACHE[clean_path] = (time.time(), new_etag, copy.deepcopy(payload))
    return resp.json() if resp.content else {"Key": f"{SUPABASE_BUCKET}/{clean_path}"}


def read_bucket_json(full_path: str, default=None, force_refresh: bool = False):
    clean_path = (full_path or "").lstrip("/")
    now = time.time()
    cached_etag = ""
    cached_val = None
    has_cached = False
    with _CACHE_LOCK:
        cached = _JSON_CACHE.get(clean_path)
        if cached is not None:
            has_cached = True
            cached_ts, cached_etag, cached_val = cached
            if not force_refresh and (now - cached_ts) < _JSON_TTL:
                return copy.deepcopy(cached_val)

    if _use_db_table():
        try:
            found, data, marker = _read_table_doc(clean_path)
            if found:
                parsed = data if data is not None else copy.deepcopy(default)
                with _CACHE_LOCK:
                    _JSON_CACHE[clean_path] = (time.time(), marker, copy.deepcopy(parsed))
                if marker and cached_etag and marker != cached_etag:
                    _bump_sync_version("remote_update", {"path": clean_path})
                return copy.deepcopy(parsed)
        except Exception:
            if SUPABASE_STORAGE_MODE == "table":
                raise

    return _read_storage_bucket_json_raw(
        clean_path,
        default=default,
        cached_etag=cached_etag,
        cached_val=cached_val,
        has_cached=has_cached,
    )


def write_bucket_json(full_path: str, payload) -> dict:
    clean_path = (full_path or "").lstrip("/")
    if _use_db_table():
        _write_table_docs_batch([(clean_path, payload)])
        if SUPABASE_MIRROR_TO_BUCKET:
            try:
                _write_storage_bucket_json_raw(clean_path, payload)
            except Exception:
                pass
        return {"table": SUPABASE_DB_TABLE, "path": clean_path, "mirrored": SUPABASE_MIRROR_TO_BUCKET}
    res = _write_storage_bucket_json_raw(clean_path, payload)
    _bump_sync_version("local_write", {"path": clean_path})
    return res


def read_json_record(name: str, default=None, force_refresh: bool = False):
    return read_bucket_json(f"records/{name.lstrip('/')}", default=default, force_refresh=force_refresh)


def write_json_record(name: str, payload) -> dict:
    return write_bucket_json(f"records/{name.lstrip('/')}", payload)


def _parallel_read_json(spec: dict, force_refresh: bool = False) -> dict:
    if not spec:
        return {}
    out = {}
    now = time.time()
    need_fetch: dict[str, tuple[str, object]] = {}
    prev_markers: dict[str, str] = {}

    with _CACHE_LOCK:
        for k, (path, default) in spec.items():
            clean_path = (path or "").lstrip("/")
            cached = _JSON_CACHE.get(clean_path)
            if cached is not None:
                cached_ts, cached_marker, cached_val = cached
                prev_markers[clean_path] = cached_marker
                if not force_refresh and (now - cached_ts) < _JSON_TTL:
                    out[k] = copy.deepcopy(cached_val)
                    continue
            need_fetch[k] = (clean_path, default)

    if not need_fetch:
        return out

    still_missing: dict[str, tuple[str, object]] = {}
    if _use_db_table():
        try:
            batch = _read_table_docs_batch([p for p, _ in need_fetch.values()])
            changed_paths = []
            ts_now = time.time()
            with _CACHE_LOCK:
                for k, (clean_path, default) in need_fetch.items():
                    if clean_path in batch:
                        data, marker = batch[clean_path]
                        parsed = data if data is not None else copy.deepcopy(default)
                        _JSON_CACHE[clean_path] = (ts_now, marker, copy.deepcopy(parsed))
                        out[k] = copy.deepcopy(parsed)
                        if marker and prev_markers.get(clean_path) and marker != prev_markers[clean_path]:
                            changed_paths.append(clean_path)
                    else:
                        still_missing[k] = (clean_path, default)
            if changed_paths:
                _bump_sync_version("remote_update", {"paths": changed_paths})
        except Exception:
            if SUPABASE_STORAGE_MODE == "table":
                raise
            still_missing = need_fetch
    else:
        still_missing = need_fetch

    if still_missing:
        with ThreadPoolExecutor(max_workers=min(8, len(still_missing))) as ex:
            futs = {
                k: ex.submit(read_bucket_json, path, default, force_refresh)
                for k, (path, default) in still_missing.items()
            }
            for k, fut in futs.items():
                out[k] = fut.result()
    return out


def _parallel_write_json(items: list) -> None:
    if not items:
        return
    if _use_db_table():
        _write_table_docs_batch(items)
        if SUPABASE_MIRROR_TO_BUCKET:
            with ThreadPoolExecutor(max_workers=min(8, len(items))) as ex:
                futs = [ex.submit(_write_storage_bucket_json_raw, (path or "").lstrip("/"), payload) for path, payload in items]
                for fut in futs:
                    try:
                        fut.result()
                    except Exception:
                        pass
        return
    with ThreadPoolExecutor(max_workers=min(8, len(items))) as ex:
        futs = [ex.submit(write_bucket_json, path, payload) for path, payload in items]
        for fut in futs:
            fut.result()


def _sanitize_campaign_dict(item: dict) -> dict:
    clean = {k: v for k, v in (item or {}).items() if k not in ("_id", "creativeDataUrl")}
    cu = clean.get("creativeUrl")
    if isinstance(cu, str) and cu.strip().lower().startswith("data:"):
        clean["creativeUrl"] = ""
    return clean


def upload_image_bytes(raw_bytes: bytes, object_key: str, content_type: str = "image/jpeg"):
    clean_key = re.sub(r"[^a-zA-Z0-9/._-]", "_", (object_key or "image.jpg").lstrip("/"))
    if clean_key.startswith("taaraa_os/") or clean_key.startswith("images/"):
        final_key = clean_key
    else:
        final_key = f"taaraa_os/{clean_key}"

    url = f"{SUPABASE_URL}/storage/v1/object/{quote(SUPABASE_BUCKET, safe='')}/{quote(final_key, safe='/')}"
    extra_hdrs = {
        "Content-Type": content_type or "image/jpeg",
        "Cache-Control": "public, max-age=31536000",
        "x-upsert": "true",
    }
    resp = _get_session().post(
        url,
        data=raw_bytes,
        headers=_auth_headers(extra_hdrs),
        timeout=30,
    )
    if _is_auth_rejection(resp) and SUPABASE_PUBLISHABLE_KEY:
        resp = _get_session().post(
            url,
            data=raw_bytes,
            headers=_publishable_headers(extra_hdrs),
            timeout=30,
        )
    if resp.ok:
        with _CACHE_LOCK:
            _IMG_LIST_CACHE["ts"] = 0.0
            _IMG_LIST_CACHE["data"] = None
        public_url = f"{SUPABASE_PUBLIC_BASE}/{quote(final_key, safe='/')}"
        return True, public_url, final_key, None
    return False, None, final_key, f"Supabase Storage HTTP {resp.status_code}: {resp.text[:200]}"


def delete_objects(prefixes: list[str]) -> tuple[bool, str | None]:
    clean = [p.lstrip("/") for p in (prefixes or []) if p]
    if not clean:
        return True, None
    resp = _get_session().delete(
        f"{SUPABASE_URL}/storage/v1/object/{quote(SUPABASE_BUCKET, safe='')}",
        json={"prefixes": clean},
        headers=_auth_headers({"Content-Type": "application/json"}),
        timeout=15,
    )
    if _is_auth_rejection(resp) and SUPABASE_PUBLISHABLE_KEY:
        resp = _get_session().delete(
            f"{SUPABASE_URL}/storage/v1/object/{quote(SUPABASE_BUCKET, safe='')}",
            json={"prefixes": clean},
            headers=_publishable_headers({"Content-Type": "application/json"}),
            timeout=15,
        )
    with _CACHE_LOCK:
        for p in clean:
            _JSON_CACHE.pop(p, None)
            if p.startswith("records/"):
                _JSON_CACHE.pop(p[len("records/"):], None)
        _IMG_LIST_CACHE["ts"] = 0.0
        _IMG_LIST_CACHE["data"] = None
    if resp.ok:
        return True, None
    return False, f"Supabase DELETE HTTP {resp.status_code}: {resp.text[:200]}"


def _is_real_creative_url(url: str | None) -> bool:
    return bool(url and isinstance(url, str) and url.strip() and not url.strip().lower().startswith("data:image/svg+xml"))


DAILY_SLOT_KEYS = {
    1: "iboxMorning",
    2: "iboxEvening",
    3: "proofRunnerMorning",
    4: "proofRunnerEvening",
}
DAILY_SLOT_NUMS = {v: k for k, v in DAILY_SLOT_KEYS.items()}


def _normalize_daily_slot(slot=None, slot_key: str | None = None) -> tuple[int, str]:
    sk = (slot_key or "").strip()
    if sk in DAILY_SLOT_NUMS:
        return DAILY_SLOT_NUMS[sk], sk
    try:
        sn = int(slot or 1)
    except Exception:
        sn = 1
    if sn not in DAILY_SLOT_KEYS:
        sn = 1
    return sn, DAILY_SLOT_KEYS[sn]


def _extract_image_metadata(key: str):
    clean_key = (key or "").lstrip("/")
    parts = [p for p in clean_key.split("/") if p]
    filename = parts[-1] if parts else ""
    lower_name = filename.lower()
    lower_key = clean_key.lower()
    lower_parts = [p.lower() for p in parts[:-1]]

    slot = ""
    m_slot = re.search(r"(?:^|[_\-/])(?:slot|space)?([1-4])(?:[_\-.]|$)", lower_name)
    if m_slot:
        slot = m_slot.group(1)
    else:
        for s_num in ("1", "2", "3", "4"):
            if f"_slot{s_num}_" in lower_name or f"_space{s_num}_" in lower_name or f"slot{s_num}" in lower_key or f"space{s_num}" in lower_key:
                slot = s_num
                break

    day = ""
    m_day = re.search(r"(?:^|[_\-/])day0?([1-9]\d*)(?:[_\-.]|$)", lower_name)
    if m_day:
        day = str(int(m_day.group(1)))

    role = ""
    campaign_id = ""
    if "daily_audit" in lower_parts or "ibox" in lower_parts or (day and slot in ("1", "2", "3", "4")):
        kind = "daily_audit"
    elif "creative" in lower_parts or "brand_creative" in lower_parts:
        kind = "creative"
    else:
        kind = "stakeholder"

    for idx, seg in enumerate(parts[:-1]):
        norm_r = normalize_role(seg)
        if norm_r:
            role = norm_r
            if idx > 0 and parts[idx - 1].lower() not in {"images", "taaraa_os", "stakeholders", "media", "campaigns"}:
                campaign_id = parts[idx - 1]
            break
    if not role and kind == "stakeholder":
        for known in ("proof-runner", "proof_runner", "fabricator", "printer", "logistics", "installer"):
            if lower_name.startswith(known):
                role = normalize_role(known)
                break
    if not campaign_id:
        for seg in parts[:-1]:
            if seg.upper().startswith("CMP-") or seg.upper().startswith("IND-"):
                campaign_id = seg
                break

    return filename, role, campaign_id, slot, kind, day


def _list_prefix_recursive(prefix: str, depth: int = 0) -> list[dict]:
    if depth > 6 or _SUPABASE_AUTH_STATE.get("mode") == "publishable-readonly":
        return []
    resp = _SESSION.post(
        f"{SUPABASE_URL}/storage/v1/object/list/{quote(SUPABASE_BUCKET, safe='')}",
        json={
            "prefix": prefix,
            "limit": 200,
            "offset": 0,
            "sortBy": {"column": "updated_at", "order": "desc"},
        },
        headers=_auth_headers({"Content-Type": "application/json"}),
        timeout=12,
    )
    if not resp.ok:
        return []
    rows = resp.json() if resp.content else []
    if not isinstance(rows, list):
        return []

    collected = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = (row.get("name") or "").strip("/")
        if not name or name == ".emptyFolderPlaceholder":
            continue
        full_key = f"{prefix}/{name}" if prefix else name
        if row.get("id") is None:
            if depth == 0 and name in ("records", "json_db"):
                continue
            collected.extend(_list_prefix_recursive(full_key, depth + 1))
        else:
            ts = row.get("updated_at") or row.get("created_at") or ""
            collected.append({"key": full_key, "lastModified": ts})
    return collected


def build_image_index(raw_items: list[dict]) -> dict:
    entries = []
    for item in raw_items or []:
        key_text = (item.get("key") or "").lstrip("/")
        if not key_text or key_text.startswith(("records/", "json_db/")):
            continue
        if key_text.lower().endswith((".json", ".txt")):
            continue
        filename, role, campaign_id, slot, kind, day = _extract_image_metadata(key_text)
        url = f"{SUPABASE_PUBLIC_BASE}/{quote(key_text, safe='/')}"
        entries.append({
            "key": key_text,
            "filename": filename,
            "url": url,
            "role": role,
            "campaignId": campaign_id,
            "slot": slot,
            "kind": kind,
            "day": day,
            "lastModified": item.get("lastModified") or "",
        })

    entries.sort(key=lambda it: it.get("lastModified") or "", reverse=True)
    by_campaign_role: dict = {}
    by_campaign_creative: dict = {}
    by_campaign_daily_audit: dict = {}
    by_role: dict = {}
    by_filename: dict = {}
    for item in entries:
        fn = item["filename"]
        role = item["role"]
        cid = item["campaignId"]
        slot = item["slot"]
        day = item["day"]
        url = item["url"]
        if fn and fn not in by_filename:
            by_filename[fn] = url
        if item.get("kind") == "creative" and cid and cid not in by_campaign_creative:
            by_campaign_creative[cid] = url
        if item.get("kind") == "daily_audit" and cid and day and slot in ("1", "2", "3", "4"):
            d_map = by_campaign_daily_audit.setdefault(cid, {}).setdefault(day, {})
            if slot not in d_map:
                d_map[slot] = url
            sk = DAILY_SLOT_KEYS.get(int(slot))
            if sk and sk not in d_map:
                d_map[sk] = url
        if role and slot in ("1", "2"):
            r_map = by_role.setdefault(role, {})
            if slot not in r_map:
                r_map[slot] = url
            if cid:
                c_map = by_campaign_role.setdefault(cid, {}).setdefault(role, {})
                if slot not in c_map:
                    c_map[slot] = url

    return {
        "count": len(entries),
        "publicUrl": SUPABASE_PUBLIC_BASE,
        "byCampaignRole": by_campaign_role,
        "byCampaignCreative": by_campaign_creative,
        "byCampaignDailyAudit": by_campaign_daily_audit,
        "byRole": by_role,
        "byFilename": by_filename,
        "objects": entries[:500],
    }


def _collect_known_supabase_image_keys() -> list[dict]:
    """Fallback image index synthesis from persisted JSON records when bucket listing is unavailable."""
    seen: set[str] = set()
    items: list[dict] = []
    marker = f"/storage/v1/object/public/{SUPABASE_BUCKET}/"

    def _add_url(u, ts=""):
        if not isinstance(u, str) or marker not in u:
            return
        key = u.split(marker, 1)[1].split("?", 1)[0].lstrip("/")
        if key and key not in seen:
            seen.add(key)
            items.append({"key": key, "lastModified": ts or ""})

    try:
        app_state = read_json_record("app_state.json", default={}, force_refresh=False) or {}
        bw = app_state.get("boardWorkflow") if isinstance(app_state, dict) else {}
        if isinstance(bw, dict):
            for entry in bw.values():
                if not isinstance(entry, dict):
                    continue
                ts = str(entry.get("updatedAt") or "")
                _add_url(entry.get("creativeUrl"), ts)
                _add_url(entry.get("brandCreativeUrl"), ts)
                steps = entry.get("steps")
                if isinstance(steps, dict):
                    for st in steps.values():
                        if isinstance(st, dict):
                            _add_url(st.get("space1Image"), st.get("uploadedAt") or ts)
                            _add_url(st.get("space2Image"), st.get("uploadedAt") or ts)
        creatives = app_state.get("brandCreativesMap") if isinstance(app_state, dict) else {}
        if isinstance(creatives, dict):
            for cr in creatives.values():
                if isinstance(cr, dict):
                    _add_url(cr.get("imageUrl") or cr.get("supabaseUrl"), cr.get("uploadedAt") or "")
    except Exception:
        pass
    try:
        proofs = read_json_record("stakeholder_proofs.json", default=[], force_refresh=False) or []
        for p in proofs:
            if isinstance(p, dict):
                _add_url(p.get("imageUrl") or p.get("supabaseUrl"), p.get("createdAt") or "")
    except Exception:
        pass
    return items


def _refresh_image_index_sync() -> dict:
    now = time.time()
    try:
        raw_items = _list_prefix_recursive("", depth=0)
        if not raw_items:
            raw_items = _collect_known_supabase_image_keys()
        parsed = build_image_index(raw_items)
        result = {
            "success": True,
            "connected": True,
            "status": 200,
            "bucket": SUPABASE_BUCKET,
            "authMode": _SUPABASE_AUTH_STATE.get("mode", "unknown"),
            **parsed,
        }
        with _CACHE_LOCK:
            _IMG_LIST_CACHE["ts"] = time.time()
            _IMG_LIST_CACHE["data"] = result
            _IMG_LIST_CACHE["refreshing"] = False
        return result
    except Exception as err:
        with _CACHE_LOCK:
            _IMG_LIST_CACHE["refreshing"] = False
        return {
            "success": False,
            "connected": False,
            "status": 500,
            "bucket": SUPABASE_BUCKET,
            "publicUrl": SUPABASE_PUBLIC_BASE,
            "count": 0,
            "byCampaignRole": {},
            "byCampaignCreative": {},
            "byCampaignDailyAudit": {},
            "byRole": {},
            "byFilename": {},
            "objects": [],
            "error": str(err),
        }


def list_image_objects(force_refresh: bool = False) -> dict:
    now = time.time()
    if not force_refresh:
        with _CACHE_LOCK:
            cached = _IMG_LIST_CACHE.get("data")
            age = now - float(_IMG_LIST_CACHE.get("ts") or 0.0)
            if cached is not None:
                if age < _IMG_TTL:
                    return cached
                # Stale-while-revalidate: return cached index instantly and refresh in background
                if not _IMG_LIST_CACHE.get("refreshing") and not _IS_SERVERLESS:
                    _IMG_LIST_CACHE["refreshing"] = True
                    threading.Thread(target=_refresh_image_index_sync, daemon=True).start()
                    return cached
    return _refresh_image_index_sync()


def compact_bucket_index(force_refresh: bool = False) -> dict:
    try:
        data = list_image_objects(force_refresh=force_refresh)
        return {
            "connected": bool(data.get("connected")),
            "bucket": data.get("bucket", SUPABASE_BUCKET),
            "publicUrl": data.get("publicUrl", SUPABASE_PUBLIC_BASE),
            "count": int(data.get("count", 0)),
            "byCampaignRole": data.get("byCampaignRole") or {},
            "byCampaignCreative": data.get("byCampaignCreative") or {},
            "byCampaignDailyAudit": data.get("byCampaignDailyAudit") or {},
            "byRole": data.get("byRole") or {},
            "byFilename": data.get("byFilename") or {},
        }
    except Exception:
        return {
            "connected": False,
            "bucket": SUPABASE_BUCKET,
            "publicUrl": SUPABASE_PUBLIC_BASE,
            "count": 0,
            "byCampaignRole": {},
            "byCampaignCreative": {},
            "byCampaignDailyAudit": {},
            "byRole": {},
            "byFilename": {},
        }


# ---------------------------------------------------------------------------
# Sequential Board Workflow Helpers
# ---------------------------------------------------------------------------

def _build_empty_board_steps() -> dict:
    return {
        m["role"]: {
            "step": m["step"],
            "role": m["role"],
            "label": m["label"],
            "processLabel": m["processLabel"],
            "status": "pending",
            "space1Image": None,
            "space2Image": None,
            "signalId": None,
            "uploadedAt": None,
            "completedAt": None,
            "completedBy": None,
        }
        for m in BOARD_PROCESS_SEQUENCE
    }


def _merge_step(s_a: dict | None, s_b: dict | None, a_newer: bool) -> dict:
    sa = s_a if isinstance(s_a, dict) else {}
    sb_step = s_b if isinstance(s_b, dict) else {}
    wa = _STATUS_WEIGHT.get(str(sa.get("status") or "").lower(), 0)
    wb = _STATUS_WEIGHT.get(str(sb_step.get("status") or "").lower(), 0)
    if wa > wb:
        primary, secondary = sa, sb_step
    elif wb > wa:
        primary, secondary = sb_step, sa
    else:
        primary, secondary = (sa, sb_step) if a_newer else (sb_step, sa)

    merged = {**secondary, **primary}
    for field in (
        "space1Image",
        "space2Image",
        "space1IsR2",
        "space2IsR2",
        "space1ObjectKey",
        "space2ObjectKey",
        "space1Provider",
        "space2Provider",
        "space1Note",
        "space2Note",
        "signalId",
        "uploadedAt",
        "completedAt",
        "completedBy",
    ):
        if not merged.get(field) and secondary.get(field):
            merged[field] = secondary.get(field)
    return merged


def merge_board_workflow_maps(map_a: dict | None, map_b: dict | None) -> dict:
    a = map_a if isinstance(map_a, dict) else {}
    b = map_b if isinstance(map_b, dict) else {}
    merged: dict = {}
    for cid in set(a.keys()) | set(b.keys()):
        if not cid:
            continue
        ea = a.get(cid) if isinstance(a.get(cid), dict) else {}
        eb = b.get(cid) if isinstance(b.get(cid), dict) else {}
        if not ea:
            merged[cid] = copy.deepcopy(eb)
            continue
        if not eb:
            merged[cid] = copy.deepcopy(ea)
            continue
        ta = str(ea.get("updatedAt") or ea.get("createdAt") or "")
        tb = str(eb.get("updatedAt") or eb.get("createdAt") or "")
        a_newer = ta >= tb
        base_entry = {**(eb if a_newer else ea), **(ea if a_newer else eb)}
        steps_a = ea.get("steps") if isinstance(ea.get("steps"), dict) else {}
        steps_b = eb.get("steps") if isinstance(eb.get("steps"), dict) else {}
        base_steps = _build_empty_board_steps()
        merged_steps = {}
        for rk in list(base_steps.keys()) + [k for k in (set(steps_a.keys()) | set(steps_b.keys())) if k not in base_steps]:
            merged_steps[rk] = {
                **(base_steps.get(rk) or {}),
                **_merge_step(steps_a.get(rk), steps_b.get(rk), a_newer),
            }
        base_entry["steps"] = merged_steps
        base_entry["campaignId"] = base_entry.get("campaignId") or cid
        base_entry["updatedAt"] = ta if a_newer else tb
        merged[cid] = base_entry
    return merged


def _pick_winning_creative_url(*candidates: str | None) -> str:
    real_urls = [str(u).strip() for u in candidates if _is_real_creative_url(u)]
    for u in real_urls:
        if is_supabase_url(u):
            return u
    return real_urls[0] if real_urls else ""


def ensure_workflow_entries_for_campaigns(
    wf_map: dict | None,
    campaigns: list | None,
    agency: dict | None = None,
    brand_creatives_map: dict | None = None,
    ibox_feeds_map: dict | None = None,
) -> dict:
    merged = copy.deepcopy(wf_map) if isinstance(wf_map, dict) else {}
    ag = agency if isinstance(agency, dict) else {}
    cr_map = brand_creatives_map if isinstance(brand_creatives_map, dict) else {}
    ib_map = ibox_feeds_map if isinstance(ibox_feeds_map, dict) else {}
    now_iso = datetime.now(timezone.utc).isoformat()
    for c in campaigns or []:
        if not isinstance(c, dict) or not c.get("id"):
            continue
        cid = str(c["id"])
        existing = merged.get(cid) if isinstance(merged.get(cid), dict) else {}
        cr_entry = cr_map.get(f"id:{cid}") if isinstance(cr_map.get(f"id:{cid}"), dict) else {}
        ib_entry = ib_map.get(cid) if isinstance(ib_map.get(cid), dict) else {}
        raw_jc = str(c.get("jobCode") or existing.get("jobCode") or "").strip()
        if not raw_jc:
            raw_jc = f"JOB-{cid}" if not cid.startswith("CMP-") else f"JOB-{cid[4:]}"
        base_steps = _build_empty_board_steps()
        ex_steps = existing.get("steps") if isinstance(existing.get("steps"), dict) else {}
        steps = {rk: {**base_steps[rk], **(ex_steps.get(rk) or {})} for rk in base_steps}

        creative_url = _pick_winning_creative_url(
            c.get("creativeUrl"),
            cr_entry.get("imageUrl"),
            cr_entry.get("supabaseUrl"),
            existing.get("creativeUrl"),
            existing.get("brandCreativeUrl"),
        )
        creative_name = (
            c.get("creative")
            or cr_entry.get("fileName")
            or existing.get("creativeName")
            or existing.get("creative")
            or ""
        )
        creative_obj_key = (
            c.get("creativeObjectKey")
            or cr_entry.get("objectKey")
            or existing.get("creativeObjectKey")
            or ""
        )
        creative_uploaded_at = (
            c.get("creativeUploadedAt")
            or cr_entry.get("uploadedAt")
            or existing.get("creativeUploadedAt")
            or ""
        )
        creative_is_sb = bool(
            c.get("creativeIsSupabase")
            or cr_entry.get("isSupabase")
            or existing.get("creativeIsSupabase")
            or is_supabase_url(creative_url)
        )

        merged_entry = {
            **existing,
            "campaignId": cid,
            "jobCode": raw_jc,
            "campaignName": c.get("name") or existing.get("campaignName") or cid,
            "brandName": c.get("brand") or c.get("brandName") or existing.get("brandName") or "",
            "location": c.get("location") or existing.get("location") or "Chennai",
            "agencyName": c.get("agencyName") or existing.get("agencyName") or ag.get("name") or "Kraft Media Solutions",
            "agencyCode": c.get("agencyCode") or existing.get("agencyCode") or ag.get("code") or "AGY-4827-1936",
            "creative": creative_name,
            "creativeName": creative_name,
            "creativeUrl": creative_url,
            "brandCreativeUrl": creative_url,
            "creativeObjectKey": creative_obj_key,
            "creativeUploadedAt": creative_uploaded_at,
            "creativeIsSupabase": creative_is_sb,
            "createdAt": existing.get("createdAt") or c.get("createdAt") or now_iso,
            "updatedAt": existing.get("updatedAt") or now_iso,
            "steps": steps,
        }
        if ib_entry:
            merged_entry["ibox"] = ib_entry
            if isinstance(ib_entry.get("days"), dict):
                merged_entry["dailyProofs"] = ib_entry["days"]
        elif existing.get("ibox"):
            merged_entry["ibox"] = existing["ibox"]
        if c.get("ibox") and not merged_entry.get("ibox"):
            merged_entry["ibox"] = c["ibox"]
        merged[cid] = merged_entry
    return merged


def sync_campaigns_to_board_workflow(campaigns: list | None, agency: dict | None = None, extra_wf: dict | None = None) -> dict:
    with _LOCK:
        cur_jbw = read_bucket_json("json_db/board_workflow.json", default={}, force_refresh=True)
        cur_app = read_json_record("app_state.json", default={}, force_refresh=True)
        jdb_cr = read_bucket_json("json_db/brand_creatives.json", default={}, force_refresh=True)
        jdb_ib = read_bucket_json("json_db/ibox_feeds.json", default={}, force_refresh=True)
        cr_map = {
            **(jdb_cr if isinstance(jdb_cr, dict) else {}),
            **(cur_app.get("brandCreativesMap") if isinstance(cur_app, dict) and isinstance(cur_app.get("brandCreativesMap"), dict) else {}),
        }
        ib_map = {
            **(cur_app.get("iboxFeeds") if isinstance(cur_app, dict) and isinstance(cur_app.get("iboxFeeds"), dict) else {}),
            **(jdb_ib if isinstance(jdb_ib, dict) else {}),
        }
        merged = merge_board_workflow_maps(cur_jbw, cur_app.get("boardWorkflow") if isinstance(cur_app, dict) else {})
        if isinstance(extra_wf, dict):
            merged = merge_board_workflow_maps(merged, extra_wf)
        merged = ensure_workflow_entries_for_campaigns(
            merged,
            campaigns,
            agency,
            brand_creatives_map=cr_map,
            ibox_feeds_map=ib_map,
        )
        write_bucket_json("json_db/board_workflow.json", merged)
        if not isinstance(cur_app, dict):
            cur_app = {}
        cur_app["boardWorkflow"] = merged
        if cr_map:
            cur_app["brandCreativesMap"] = cr_map
        if ib_map:
            cur_app["iboxFeeds"] = ib_map
        write_json_record("app_state.json", cur_app)
        write_bucket_json("json_db/app_state.json", cur_app)
        return merged


# ---------------------------------------------------------------------------
# Unified Record Helpers (mirrored across json_db/ and records/)
# ---------------------------------------------------------------------------

def default_workspace() -> dict:
    return {
        "agency": {},
        "signedIn": False,
        "wallet": 500000,
        "brands": [],
        "partners": [],
        "assets": [],
        "campaigns": [],
        "orders": [],
        "cart": {},
        "lastUpdated": None,
    }


def _merge_campaigns_lists(lists: list[list], wf_map: dict | None = None) -> list:
    by_id: dict = {}
    for arr in lists:
        for item in arr or []:
            if not isinstance(item, dict) or not item.get("id"):
                continue
            cid = str(item["id"])
            prev = by_id.get(cid)
            if not prev:
                by_id[cid] = copy.deepcopy(item)
            else:
                merged = {**prev, **item}
                if prev.get("paid") and not merged.get("paid"):
                    merged["paid"] = True
                winning_url = _pick_winning_creative_url(item.get("creativeUrl"), prev.get("creativeUrl"))
                if winning_url:
                    merged["creativeUrl"] = winning_url
                    if winning_url == prev.get("creativeUrl") and prev.get("creative") and not item.get("creative"):
                        merged["creative"] = prev.get("creative")
                    elif item.get("creative"):
                        merged["creative"] = item.get("creative")
                    elif prev.get("creative"):
                        merged["creative"] = prev.get("creative")
                merged["creativeIsSupabase"] = bool(
                    merged.get("creativeIsSupabase")
                    or prev.get("creativeIsSupabase")
                    or is_supabase_url(merged.get("creativeUrl"))
                )
                if not merged.get("creativeObjectKey") and prev.get("creativeObjectKey"):
                    merged["creativeObjectKey"] = prev["creativeObjectKey"]
                if not merged.get("creativeUploadedAt") and prev.get("creativeUploadedAt"):
                    merged["creativeUploadedAt"] = prev["creativeUploadedAt"]
                by_id[cid] = merged

    if isinstance(wf_map, dict):
        for cid, wf in wf_map.items():
            if not cid or not isinstance(wf, dict):
                continue
            wf_url = _pick_winning_creative_url(wf.get("creativeUrl"), wf.get("brandCreativeUrl"))
            wf_name = wf.get("creativeName") or wf.get("creative") or ""
            if cid not in by_id:
                by_id[cid] = {
                    "id": cid,
                    "jobCode": wf.get("jobCode") or f"JOB-{cid}",
                    "name": wf.get("campaignName") or cid,
                    "brand": wf.get("brandName") or "",
                    "location": wf.get("location") or "Chennai",
                    "agencyName": wf.get("agencyName") or "Kraft Media Solutions",
                    "agencyCode": wf.get("agencyCode") or "AGY-4827-1936",
                    "creative": wf_name,
                    "creativeUrl": wf_url,
                    "creativeObjectKey": wf.get("creativeObjectKey") or "",
                    "creativeUploadedAt": wf.get("creativeUploadedAt") or "",
                    "creativeIsSupabase": bool(wf.get("creativeIsSupabase") or is_supabase_url(wf_url)),
                    "status": "Live" if any((st or {}).get("status") in ("dispatched", "completed") for st in (wf.get("steps") or {}).values()) else "Pending",
                }
            elif wf_url and (not _is_real_creative_url(by_id[cid].get("creativeUrl")) or (is_supabase_url(wf_url) and not is_supabase_url(by_id[cid].get("creativeUrl")))):
                by_id[cid]["creativeUrl"] = wf_url
                if wf_name:
                    by_id[cid]["creative"] = wf_name
                if wf.get("creativeObjectKey"):
                    by_id[cid]["creativeObjectKey"] = wf["creativeObjectKey"]
                if wf.get("creativeUploadedAt"):
                    by_id[cid]["creativeUploadedAt"] = wf["creativeUploadedAt"]
                by_id[cid]["creativeIsSupabase"] = bool(wf.get("creativeIsSupabase") or is_supabase_url(wf_url))
    return list(by_id.values())


def load_workspace(force_refresh: bool = False) -> dict:
    fetched = _parallel_read_json(
        {
            "rec_ws": ("records/workspace.json", {}),
            "jdb_ws": ("json_db/workspace.json", {}),
            "jdb_cmps": ("json_db/campaigns.json", []),
            "jdb_bw": ("json_db/board_workflow.json", {}),
            "rec_disp": ("records/stakeholder_dispatches.json", {}),
        },
        force_refresh=force_refresh,
    )
    rec_ws = fetched["rec_ws"]
    jdb_ws = fetched["jdb_ws"]
    jdb_cmps = fetched["jdb_cmps"]
    jdb_bw = fetched["jdb_bw"]
    rec_disp = fetched["rec_disp"]

    rw = rec_ws if isinstance(rec_ws, dict) else {}
    jw = jdb_ws if isinstance(jdb_ws, dict) else {}
    rw_ts = str(rw.get("lastUpdated") or "")
    jw_ts = str(jw.get("lastUpdated") or "")
    primary, secondary = (rw, jw) if rw_ts >= jw_ts else (jw, rw)

    base = default_workspace()
    for k in ("agency", "signedIn", "wallet", "brands", "partners", "assets", "orders", "cart", "lastUpdated"):
        val = primary.get(k)
        if not val and secondary.get(k):
            val = secondary.get(k)
        if val is not None:
            base[k] = val

    dispatched_camps = []
    if isinstance(rec_disp, dict):
        for d_cid, d_obj in rec_disp.items():
            if not isinstance(d_obj, dict):
                continue
            cid = str(d_obj.get("campaignId") or d_obj.get("id") or d_cid or "").strip()
            if not cid:
                continue
            dispatched_camps.append({
                "id": cid,
                "jobCode": d_obj.get("jobCode") or f"JOB-{cid.replace('CMP-', '')}",
                "name": d_obj.get("campaignName") or d_obj.get("name") or cid,
                "brand": d_obj.get("brandName") or d_obj.get("brand") or "",
                "location": d_obj.get("location") or "Chennai",
                "channel": d_obj.get("channel") or "Billboard",
                "start": d_obj.get("start") or "",
                "end": d_obj.get("end") or "",
                "budget": d_obj.get("budget") or "",
                "assetIds": d_obj.get("assetIds") or [],
                "participants": d_obj.get("participants") or [],
                "agencyName": d_obj.get("agencyName") or "",
                "agencyCode": d_obj.get("agencyCode") or "",
                "creative": d_obj.get("creative") or "",
                "creativeUrl": d_obj.get("creativeUrl") or "",
                "paid": bool(d_obj.get("paid", True)),
                "status": d_obj.get("status") or "Live",
                "pushedToStakeholders": True,
                "pushedToStakeholdersAt": d_obj.get("pushedAt") or d_obj.get("updatedAt") or "",
                "updatedAt": d_obj.get("updatedAt") or d_obj.get("pushedAt") or "",
                "stakeholderStatus": "Dispatched",
                "stakeholderRoles": d_obj.get("roles") or [],
                "roleAssignments": d_obj.get("roleAssignments") or {},
            })

    base["campaigns"] = _merge_campaigns_lists(
        [
            secondary.get("campaigns") or [],
            primary.get("campaigns") or [],
            jdb_cmps if isinstance(jdb_cmps, list) else [],
            dispatched_camps,
        ],
        wf_map=jdb_bw if isinstance(jdb_bw, dict) else {},
    )
    return base


def save_workspace_payload(body: dict) -> tuple[dict, dict]:
    with _LOCK:
        ws = load_workspace(force_refresh=True)
        now_iso = datetime.now(timezone.utc).isoformat()
        updated_at = body.get("lastUpdated") or body.get("updatedAt") or now_iso
        if isinstance(body.get("agency"), dict):
            ws["agency"] = body["agency"]
        if "signedIn" in body:
            ws["signedIn"] = bool(body.get("signedIn", False))
        if "wallet" in body:
            ws["wallet"] = float(body.get("wallet", 500000) or 0)
        counts = {}
        for list_key in ("brands", "partners", "assets", "campaigns", "orders"):
            if list_key in body and isinstance(body.get(list_key), list):
                incoming_clean = [x for x in body[list_key] if isinstance(x, dict)]
                if list_key == "campaigns":
                    sanitized_in = [_sanitize_campaign_dict(x) for x in incoming_clean]
                    existing_ids = {str(x.get("id")) for x in (ws.get("campaigns") or []) if isinstance(x, dict) and x.get("id")}
                    new_ids = {str(x.get("id")) for x in sanitized_in if x.get("id") and str(x.get("id")) not in existing_ids}
                    merged_camps = _merge_campaigns_lists([ws.get("campaigns") or [], sanitized_in])
                    if new_ids:
                        merged_camps = (
                            [x for x in merged_camps if str(x.get("id")) in new_ids]
                            + [x for x in merged_camps if str(x.get("id")) not in new_ids]
                        )
                    ws["campaigns"] = merged_camps
                else:
                    ws[list_key] = incoming_clean
                counts[list_key] = len(ws[list_key])
        if "cart" in body:
            ws["cart"] = body.get("cart") or {}
        ws["lastUpdated"] = updated_at

        _parallel_write_json([
            ("records/workspace.json", ws),
            ("json_db/workspace.json", ws),
            ("json_db/campaigns.json", ws.get("campaigns") or []),
        ])
        sync_campaigns_to_board_workflow(ws.get("campaigns") or [], ws.get("agency"))
        return ws, counts


def save_campaign_record(
    campaign: dict,
    agency: dict | None = None,
    creative_data_url: str | None = None,
    creative_file_name: str | None = None,
) -> dict:
    """Atomically save a single campaign, optional creative image, and Board workflow state to Supabase Storage."""
    if not isinstance(campaign, dict):
        raise ValueError("campaign payload must be an object")
    cid = str(campaign.get("id") or "").strip()
    if not cid:
        raise ValueError("campaign.id is required")

    now_iso = datetime.now(timezone.utc).isoformat()
    resolved_jc = str(campaign.get("jobCode") or "").strip() or (
        f"JOB-{cid[4:]}" if cid.startswith("CMP-") else f"JOB-{cid}"
    )

    clean_camp = _sanitize_campaign_dict(campaign)
    clean_camp["id"] = cid
    clean_camp["jobCode"] = resolved_jc
    clean_camp["createdAt"] = clean_camp.get("createdAt") or now_iso
    clean_camp["updatedAt"] = now_iso

    raw_creative_data = (
        creative_data_url
        if isinstance(creative_data_url, str) and creative_data_url.strip().lower().startswith("data:")
        else (
            campaign.get("creativeUrl")
            if isinstance(campaign.get("creativeUrl"), str) and campaign.get("creativeUrl").strip().lower().startswith("data:")
            else ""
        )
    )
    if raw_creative_data:
        try:
            header, b64_part = raw_creative_data.split(",", 1)
            m_mime = re.match(r"data:([^;]+);", header, re.IGNORECASE)
            mime_type = m_mime.group(1) if m_mime else "image/png"
            raw_bytes = base64.b64decode(b64_part)
            ext = (mime_type.split("/")[-1] or "jpg").replace("jpeg", "jpg")
            if "+" in ext:
                ext = ext.split("+")[0]
            orig_name = (creative_file_name or clean_camp.get("creative") or f"creative.{ext}").strip()
            stem = re.sub(r"[^a-zA-Z0-9._-]", "_", orig_name.rsplit(".", 1)[0])[:48] or "creative"
            ts_ms = int(time.time() * 1000)
            obj_key = f"taaraa_os/campaigns/{cid}/creative/{stem}_{ts_ms}.{ext}"
            ok, pub_url, final_key, err = upload_image_bytes(raw_bytes, obj_key, mime_type)
            if ok and pub_url:
                clean_camp["creative"] = orig_name
                clean_camp["creativeUrl"] = pub_url
                clean_camp["creativeObjectKey"] = final_key
                clean_camp["creativeUploadedAt"] = now_iso
                clean_camp["creativeIsSupabase"] = True
        except Exception as img_err:
            print(f"[save_campaign_record] Creative upload skipped for {cid}: {img_err}")

    with _LOCK:
        fetched = _parallel_read_json(
            {
                "rec_ws": ("records/workspace.json", {}),
                "jdb_ws": ("json_db/workspace.json", {}),
                "jdb_cmps": ("json_db/campaigns.json", []),
                "jdb_bw": ("json_db/board_workflow.json", {}),
                "rec_app": ("records/app_state.json", {}),
                "jdb_cr": ("json_db/brand_creatives.json", {}),
                "jdb_ib": ("json_db/ibox_feeds.json", {}),
            },
            force_refresh=True,
        )
        rw = fetched["rec_ws"] if isinstance(fetched["rec_ws"], dict) else {}
        jw = fetched["jdb_ws"] if isinstance(fetched["jdb_ws"], dict) else {}
        rw_ts = str(rw.get("lastUpdated") or "")
        jw_ts = str(jw.get("lastUpdated") or "")
        primary, secondary = (rw, jw) if rw_ts >= jw_ts else (jw, rw)

        ws = default_workspace()
        for k in ("agency", "signedIn", "wallet", "brands", "partners", "assets", "orders", "cart", "lastUpdated"):
            val = primary.get(k)
            if not val and secondary.get(k):
                val = secondary.get(k)
            if val is not None:
                ws[k] = val
        if isinstance(agency, dict) and agency:
            ws["agency"] = {**(ws.get("agency") if isinstance(ws.get("agency"), dict) else {}), **agency}

        merged_camps = _merge_campaigns_lists(
            [
                secondary.get("campaigns") or [],
                primary.get("campaigns") or [],
                fetched["jdb_cmps"] if isinstance(fetched["jdb_cmps"], list) else [],
                [clean_camp],
            ],
            wf_map=fetched["jdb_bw"] if isinstance(fetched["jdb_bw"], dict) else {},
        )
        final_camp = next((x for x in merged_camps if str(x.get("id")) == cid), clean_camp)
        camps = [final_camp] + [x for x in merged_camps if str(x.get("id")) != cid]
        ws["campaigns"] = camps
        ws["lastUpdated"] = now_iso

        cur_app = fetched["rec_app"] if isinstance(fetched["rec_app"], dict) else {}
        cr_map = {
            **(fetched["jdb_cr"] if isinstance(fetched["jdb_cr"], dict) else {}),
            **(cur_app.get("brandCreativesMap") if isinstance(cur_app.get("brandCreativesMap"), dict) else {}),
        }
        ib_map = {
            **(cur_app.get("iboxFeeds") if isinstance(cur_app.get("iboxFeeds"), dict) else {}),
            **(fetched["jdb_ib"] if isinstance(fetched["jdb_ib"], dict) else {}),
        }

        final_url = final_camp.get("creativeUrl") or ""
        final_is_sb = bool(final_camp.get("creativeIsSupabase") or is_supabase_url(final_url))
        brand_nm = str(final_camp.get("brand") or "").strip()
        camp_nm = str(final_camp.get("name") or cid).strip()
        if _is_real_creative_url(final_url):
            cr_entry = {
                "campaignId": cid,
                "jobCode": resolved_jc,
                "brandName": brand_nm,
                "campaignName": camp_nm,
                "fileName": final_camp.get("creative") or "Ad Creative",
                "imageUrl": final_url,
                "supabaseUrl": final_url if final_is_sb else "",
                "objectKey": final_camp.get("creativeObjectKey") or "",
                "isSupabase": final_is_sb,
                "uploadedAt": final_camp.get("creativeUploadedAt") or now_iso,
            }
            cr_map[f"id:{cid}"] = cr_entry
            if resolved_jc:
                cr_map[f"job:{resolved_jc}"] = cr_entry
            norm_b = re.sub(r"\s+", " ", brand_nm.lower()).strip()
            if norm_b:
                cr_map[f"brand:{norm_b}"] = cr_entry
            norm_c = re.sub(r"\s+", " ", camp_nm.lower()).strip()
            if norm_c:
                cr_map[f"campaign:{norm_c}"] = cr_entry

        merged_bw = merge_board_workflow_maps(
            fetched["jdb_bw"] if isinstance(fetched["jdb_bw"], dict) else {},
            cur_app.get("boardWorkflow") if isinstance(cur_app.get("boardWorkflow"), dict) else {},
        )
        merged_bw = ensure_workflow_entries_for_campaigns(
            merged_bw,
            camps,
            ws.get("agency"),
            brand_creatives_map=cr_map,
            ibox_feeds_map=ib_map,
        )
        prev_entry = merged_bw.get(cid) if isinstance(merged_bw.get(cid), dict) else {}
        board_entry = {
            **prev_entry,
            "campaignId": cid,
            "jobCode": resolved_jc,
            "campaignName": camp_nm,
            "brandName": brand_nm or prev_entry.get("brandName") or "",
            "location": final_camp.get("location") or prev_entry.get("location") or "Chennai",
            "channel": final_camp.get("channel") or prev_entry.get("channel") or "Billboard",
            "status": final_camp.get("status") or prev_entry.get("status") or "Pending",
            "paid": bool(final_camp.get("paid", False)),
            "budget": final_camp.get("budget") or prev_entry.get("budget") or "",
            "start": final_camp.get("start") or prev_entry.get("start") or "",
            "end": final_camp.get("end") or prev_entry.get("end") or "",
            "assetIds": final_camp.get("assetIds") or prev_entry.get("assetIds") or [],
            "participants": final_camp.get("participants") or prev_entry.get("participants") or [],
            "notify": final_camp.get("notify") or prev_entry.get("notify") or "Email",
            "updatedAt": now_iso,
        }
        ordered_bw = {cid: board_entry}
        for k, v in merged_bw.items():
            if k != cid:
                ordered_bw[k] = v

        next_app = {
            **cur_app,
            "boardWorkflow": ordered_bw,
            "brandCreativesMap": cr_map,
            "iboxFeeds": ib_map,
        }
        if _is_real_creative_url(final_url):
            next_app["brandCreativeUrl"] = final_url

        write_tasks = [
            (f"taaraa_os/campaigns/{cid}/campaign.json", final_camp),
            ("json_db/campaigns.json", camps),
            ("json_db/workspace.json", ws),
            ("records/workspace.json", ws),
            ("json_db/board_workflow.json", ordered_bw),
            ("json_db/app_state.json", next_app),
            ("records/app_state.json", next_app),
        ]
        if cr_map:
            write_tasks.append(("json_db/brand_creatives.json", cr_map))
        _parallel_write_json(write_tasks)

        try:
            append_workflow_event({
                "eventType": "CAMPAIGN_SAVED_SUPABASE",
                "campaignId": cid,
                "jobCode": resolved_jc,
                "brand": brand_nm,
                "details": {
                    "campaignName": camp_nm,
                    "status": final_camp.get("status") or "Pending",
                    "creativeUrl": final_url,
                    "storageKey": f"taaraa_os/campaigns/{cid}/campaign.json",
                },
            })
        except Exception:
            pass

        return {
            "success": True,
            "persisted": True,
            "campaign": final_camp,
            "boardWorkflowEntry": board_entry,
            "creativeUrl": final_url,
            "creativeIsSupabase": final_is_sb,
            "storageKey": f"taaraa_os/campaigns/{cid}/campaign.json",
            "totalCampaigns": len(camps),
            "boardWorkflowCount": len(ordered_bw),
        }


def load_pipelines(force_refresh: bool = False) -> dict:
    rec_p = read_json_record("pipelines.json", default={}, force_refresh=force_refresh)
    jdb_p = read_bucket_json("json_db/pipelines.json", default={}, force_refresh=force_refresh)
    out = {}
    if isinstance(jdb_p, dict):
        out.update(jdb_p)
    if isinstance(rec_p, dict):
        out.update(rec_p)
    return out


def save_pipeline_doc(campaign_id: str, doc_to_save: dict) -> dict:
    with _LOCK:
        pipelines = load_pipelines(force_refresh=True)
        pipelines[campaign_id] = doc_to_save
        write_json_record("pipelines.json", pipelines)
        write_bucket_json("json_db/pipelines.json", pipelines)
    return doc_to_save


def load_stakeholder(role: str, force_refresh: bool = False) -> dict:
    safe_role = normalize_role(role)
    if not safe_role:
        return {}
    rec_doc = read_json_record(f"stakeholders/{safe_role}.json", default={}, force_refresh=force_refresh)
    jdb_jobs = read_bucket_json(f"json_db/stakeholders/{safe_role}/jobs.json", default={}, force_refresh=force_refresh)
    jdb_prof = read_bucket_json(f"json_db/stakeholders/{safe_role}/profile.json", default={}, force_refresh=force_refresh)

    out = rec_doc if isinstance(rec_doc, dict) else {}
    if isinstance(jdb_prof, dict) and jdb_prof and not out.get("profile"):
        out["profile"] = jdb_prof
    rec_jobs = out.get("jobs") if isinstance(out.get("jobs"), dict) else {}
    if isinstance(jdb_jobs, dict) and jdb_jobs:
        if not rec_jobs:
            out["jobs"] = jdb_jobs
        else:
            # Merge completedJobs and proof maps cleanly so Board completions appear in Main Site too
            comp_list = list(rec_jobs.get("completedJobs") or [])
            seen_comp = {str(c.get("id")) for c in comp_list if isinstance(c, dict) and c.get("id")}
            for c in (jdb_jobs.get("completedJobs") or []):
                if isinstance(c, dict) and c.get("id") and str(c["id"]) not in seen_comp:
                    comp_list.append(c)
                    seen_comp.add(str(c["id"]))
            out["jobs"] = {
                **jdb_jobs,
                **rec_jobs,
                "completedJobs": comp_list[:35],
                "acceptedAgencyJobIds": {**(jdb_jobs.get("acceptedAgencyJobIds") or {}), **(rec_jobs.get("acceptedAgencyJobIds") or {})},
                "completedAgencyJobIds": {**(jdb_jobs.get("completedAgencyJobIds") or {}), **(rec_jobs.get("completedAgencyJobIds") or {})},
                "jobCompletionProofs": {**(jdb_jobs.get("jobCompletionProofs") or {}), **(rec_jobs.get("jobCompletionProofs") or {})},
                "jobInstallerProofs": {**(jdb_jobs.get("jobInstallerProofs") or {}), **(rec_jobs.get("jobInstallerProofs") or {})},
                "indCompletionProofs": {**(jdb_jobs.get("indCompletionProofs") or {}), **(rec_jobs.get("indCompletionProofs") or {})},
                "indInstallerProofs": {**(jdb_jobs.get("indInstallerProofs") or {}), **(rec_jobs.get("indInstallerProofs") or {})},
                "customBillboardPhotos": {**(jdb_jobs.get("customBillboardPhotos") or {}), **(rec_jobs.get("customBillboardPhotos") or {})},
                "customBillboardSpecs": {**(jdb_jobs.get("customBillboardSpecs") or {}), **(rec_jobs.get("customBillboardSpecs") or {})},
                "readNotifIds": list(dict.fromkeys(list(jdb_jobs.get("readNotifIds") or []) + list(rec_jobs.get("readNotifIds") or []))),
                "walletTransactions": (rec_jobs.get("walletTransactions") or jdb_jobs.get("walletTransactions") or [])[:100],
                "issueReports": (rec_jobs.get("issueReports") or jdb_jobs.get("issueReports") or [])[:100],
            }
    if out:
        out.setdefault("role", safe_role)
    return out


def save_stakeholder(role: str, body: dict) -> dict:
    safe_role = normalize_role(role)
    if not safe_role:
        raise ValueError("Invalid stakeholder role")
    with _LOCK:
        cur = load_stakeholder(safe_role, force_refresh=True)
        if "profile" in body and isinstance(body["profile"], dict):
            existing_prof = cur.get("profile") if isinstance(cur.get("profile"), dict) else {}
            cur["profile"] = {**existing_prof, **{k: v for k, v in body["profile"].items() if k != "_id"}}
            write_bucket_json(f"json_db/stakeholders/{safe_role}/profile.json", cur["profile"])
        if "jobs" in body and isinstance(body["jobs"], dict):
            jobs_in = body["jobs"]
            existing_jobs = cur.get("jobs") if isinstance(cur.get("jobs"), dict) else {}
            merged_jobs = dict(existing_jobs)
            merged_jobs["role"] = safe_role
            if "completedJobs" in jobs_in and isinstance(jobs_in["completedJobs"], list):
                merged_jobs["completedJobs"] = jobs_in["completedJobs"][:35]
            elif "completedJobs" not in merged_jobs:
                merged_jobs["completedJobs"] = []
            for dict_key in (
                "completedAgencyJobIds",
                "acceptedAgencyJobIds",
                "customBillboardPhotos",
                "customBillboardSpecs",
                "jobCompletionProofs",
                "jobInstallerProofs",
                "indCompletionProofs",
                "indInstallerProofs",
                "proofRunnerState",
            ):
                if dict_key in jobs_in and isinstance(jobs_in[dict_key], dict):
                    merged_jobs[dict_key] = jobs_in[dict_key]
                else:
                    merged_jobs.setdefault(dict_key, {})
            if "individualJobs" in jobs_in and isinstance(jobs_in["individualJobs"], list):
                merged_jobs["individualJobs"] = jobs_in["individualJobs"]
            else:
                merged_jobs.setdefault("individualJobs", [])
            if "readNotifIds" in jobs_in and isinstance(jobs_in["readNotifIds"], list):
                merged_jobs["readNotifIds"] = jobs_in["readNotifIds"][-200:]
            else:
                merged_jobs.setdefault("readNotifIds", [])
            if "availableForVisits" in jobs_in:
                merged_jobs["availableForVisits"] = bool(jobs_in["availableForVisits"])
            if "walletTransactions" in jobs_in and isinstance(jobs_in["walletTransactions"], list):
                merged_jobs["walletTransactions"] = jobs_in["walletTransactions"][:100]
            else:
                merged_jobs.setdefault("walletTransactions", [])
            if "issueReports" in jobs_in and isinstance(jobs_in["issueReports"], list):
                merged_jobs["issueReports"] = jobs_in["issueReports"][:100]
            else:
                merged_jobs.setdefault("issueReports", [])
            cur["jobs"] = merged_jobs
            write_bucket_json(f"json_db/stakeholders/{safe_role}/jobs.json", cur["jobs"])
        cur["role"] = safe_role
        cur["updatedAt"] = datetime.now(timezone.utc).isoformat()
        write_json_record(f"stakeholders/{safe_role}.json", cur)
        prof_for_pg = cur.get("profile") if isinstance(cur.get("profile"), dict) else {}
        _mirror_to_postgres("taaraa_stakeholders", {
            "role": safe_role,
            "business_name": prof_for_pg.get("businessName") or "",
            "nizam_id": prof_for_pg.get("nizamId") or "",
            "wallet_balance": float(prof_for_pg.get("walletBalance") or 0),
            "profile_json": prof_for_pg,
            "jobs_json": cur.get("jobs") or {},
            "updated_at": cur["updatedAt"],
        }, on_conflict="role")
        return cur


def load_board_signals(force_refresh: bool = False) -> dict:
    rec_sig = read_json_record("board_signals.json", default={}, force_refresh=force_refresh)
    jdb_sig = read_bucket_json("json_db/board_signals.json", default={}, force_refresh=force_refresh)
    rs = rec_sig if isinstance(rec_sig, dict) else {}
    js = jdb_sig if isinstance(jdb_sig, dict) else {}

    by_role = {}
    if isinstance(rs.get("byRole"), dict):
        by_role.update(rs["byRole"])
    if isinstance(js.get("byRole"), dict):
        by_role.update(js["byRole"])

    for r in VALID_ROLES:
        if r not in by_role:
            role_sig = read_bucket_json(f"json_db/stakeholders/{r}/signal.json", default=None, force_refresh=force_refresh)
            if isinstance(role_sig, dict) and (role_sig.get("space1Image") or role_sig.get("image")):
                by_role[r] = role_sig

    all_doc = rs.get("all") if isinstance(rs.get("all"), dict) and rs.get("all") else {}
    if not all_doc and by_role:
        all_doc = {
            "boardId": js.get("boardId") or "ST-BOARD-CH01",
            "lastUpdated": js.get("lastUpdated") or rs.get("updatedAt"),
            "byRole": by_role,
        }
    return {
        "all": all_doc,
        "byRole": by_role,
        "updatedAt": js.get("lastUpdated") or rs.get("updatedAt"),
    }


def save_board_signals(role: str | None, payload: dict | None, all_signals: dict | None) -> dict:
    with _LOCK:
        cur = load_board_signals(force_refresh=True)
        by_role = dict(cur.get("byRole") or {})
        updated_roles = set()
        if role and role != "all" and isinstance(payload, dict):
            by_role[role] = payload
            updated_roles.add(role)
        if isinstance(all_signals, dict):
            cur["all"] = all_signals
            if isinstance(all_signals.get("byRole"), dict):
                for rk in VALID_ROLES:
                    rp = all_signals["byRole"].get(rk)
                    if isinstance(rp, dict):
                        by_role[rk] = rp
                        updated_roles.add(rk)
        now_iso = datetime.now(timezone.utc).isoformat()
        rec_doc = {"all": cur.get("all") or {}, "byRole": by_role, "updatedAt": now_iso}
        jdb_doc = {
            "boardId": (cur.get("all") or {}).get("boardId") or "ST-BOARD-CH01",
            "lastUpdated": now_iso,
            "byRole": by_role,
        }
        write_json_record("board_signals.json", rec_doc)
        write_bucket_json("json_db/board_signals.json", jdb_doc)
        for rk in updated_roles:
            norm_rk = normalize_role(rk)
            if norm_rk and isinstance(by_role.get(rk), dict):
                write_bucket_json(f"json_db/stakeholders/{norm_rk}/signal.json", by_role[rk])
        return rec_doc


def load_app_state(force_refresh: bool = False) -> dict:
    rec_app = read_json_record("app_state.json", default={}, force_refresh=force_refresh)
    jdb_app = read_bucket_json("json_db/app_state.json", default={}, force_refresh=force_refresh)
    jdb_bw = read_bucket_json("json_db/board_workflow.json", default={}, force_refresh=force_refresh)
    jdb_creatives = read_bucket_json("json_db/brand_creatives.json", default={}, force_refresh=force_refresh)

    merged: dict = {}
    if isinstance(jdb_app, dict):
        merged.update(jdb_app)
    if isinstance(rec_app, dict):
        merged.update(rec_app)

    bw = merge_board_workflow_maps(
        jdb_bw if isinstance(jdb_bw, dict) else {},
        (jdb_app.get("boardWorkflow") if isinstance(jdb_app, dict) else {}),
    )
    if isinstance(rec_app, dict) and isinstance(rec_app.get("boardWorkflow"), dict):
        bw = merge_board_workflow_maps(bw, rec_app["boardWorkflow"])
    if bw:
        merged["boardWorkflow"] = bw

    if isinstance(jdb_creatives, dict) and jdb_creatives:
        cur_creatives = merged.get("brandCreativesMap") if isinstance(merged.get("brandCreativesMap"), dict) else {}
        merged["brandCreativesMap"] = {**jdb_creatives, **cur_creatives}

    return merged


def update_app_state_kv(items: dict) -> dict:
    with _LOCK:
        cur = load_app_state(force_refresh=True)
        for k, v in (items or {}).items():
            if not k:
                continue
            sk = str(k)
            if sk == "boardWorkflow" and isinstance(v, dict):
                merged_bw = merge_board_workflow_maps(cur.get("boardWorkflow"), v)
                cur["boardWorkflow"] = merged_bw
                write_bucket_json("json_db/board_workflow.json", merged_bw)
            elif sk == "brandCreativesMap" and isinstance(v, dict):
                merged_creatives = {**(cur.get("brandCreativesMap") if isinstance(cur.get("brandCreativesMap"), dict) else {}), **v}
                cur["brandCreativesMap"] = merged_creatives
                write_bucket_json("json_db/brand_creatives.json", merged_creatives)
            else:
                cur[sk] = v
        write_json_record("app_state.json", cur)
        write_bucket_json("json_db/app_state.json", cur)
        if isinstance((items or {}).get("boardWorkflow"), dict):
            for bw_cid, bw_entry in items["boardWorkflow"].items():
                if not isinstance(bw_entry, dict):
                    continue
                st_map = bw_entry.get("steps") if isinstance(bw_entry.get("steps"), dict) else {}
                pr_done = str((st_map.get("proof-runner") or {}).get("status") or "").lower() == "completed"
                ins_done = str((st_map.get("installer") or {}).get("status") or "").lower() == "completed"
                if pr_done or ins_done:
                    try:
                        sync_completed_campaign_to_ibox(bw_cid, cur.get("boardWorkflow", {}).get(bw_cid), day=1)
                    except Exception:
                        pass
        return cur


def save_campaign_creative_record(
    campaign_id: str,
    image_url: str,
    file_name: str,
    object_key: str = "",
    brand_name: str = "",
    campaign_name: str = "",
    job_code: str = "",
    is_supabase: bool = True,
    file_size: str = "",
) -> dict:
    """Atomically save a campaign's uploaded creative across Workspace, Campaigns, Board Workflow, Brand Creatives & Pipelines."""
    cid = (campaign_id or "").strip()
    if not cid:
        raise ValueError("campaign_id is required")
    now_iso = datetime.now(timezone.utc).isoformat()
    safe_file = (file_name or "Ad Creative").strip() or "Ad Creative"
    is_sb = bool(is_supabase or is_supabase_url(image_url))

    with _LOCK:
        # 1. Update Workspace & Campaigns
        ws = load_workspace(force_refresh=True)
        camps = list(ws.get("campaigns") or [])
        matched = None
        for idx, c in enumerate(camps):
            if isinstance(c, dict) and str(c.get("id")) == cid:
                matched = {**c}
                camps[idx] = matched
                break

        resolved_brand = (brand_name or (matched.get("brand") if matched else "") or "").strip()
        resolved_cname = (campaign_name or (matched.get("name") if matched else "") or cid).strip()
        resolved_jc = (
            job_code
            or (matched.get("jobCode") if matched else "")
            or (f"JOB-{cid[4:]}" if cid.startswith("CMP-") else f"JOB-{cid}")
        ).strip()

        creative_patch = {
            "creative": safe_file,
            "creativeUrl": image_url,
            "creativeObjectKey": object_key or "",
            "creativeUploadedAt": now_iso,
            "creativeIsSupabase": is_sb,
        }
        if matched is not None:
            matched.update(creative_patch)
            if resolved_brand and not matched.get("brand"):
                matched["brand"] = resolved_brand
            if resolved_cname and not matched.get("name"):
                matched["name"] = resolved_cname
            if resolved_jc and not matched.get("jobCode"):
                matched["jobCode"] = resolved_jc
        elif campaign_name or brand_name:
            ag = ws.get("agency") if isinstance(ws.get("agency"), dict) else {}
            matched = {
                "id": cid,
                "jobCode": resolved_jc,
                "name": resolved_cname,
                "brand": resolved_brand,
                "location": "Chennai",
                "channel": "Billboard",
                "agencyName": ag.get("name") or "Kraft Media Solutions",
                "agencyCode": ag.get("code") or "AGY-4827-1936",
                "status": "Pending",
                "paid": False,
                "createdAt": now_iso,
                **creative_patch,
            }
            camps.insert(0, matched)

        ws["campaigns"] = camps
        ws["lastUpdated"] = now_iso
        write_json_record("workspace.json", ws)
        write_bucket_json("json_db/workspace.json", ws)
        write_bucket_json("json_db/campaigns.json", camps)

        # 2. Update Brand Creatives Map
        jdb_cr = read_bucket_json("json_db/brand_creatives.json", default={}, force_refresh=True)
        cr_map = dict(jdb_cr) if isinstance(jdb_cr, dict) else {}
        brand_creative_entry = {
            "campaignId": cid,
            "jobCode": resolved_jc,
            "brandName": resolved_brand,
            "campaignName": resolved_cname,
            "fileName": safe_file,
            "imageUrl": image_url,
            "supabaseUrl": image_url if is_sb else "",
            "objectKey": object_key or "",
            "isSupabase": is_sb,
            "uploadedAt": now_iso,
        }
        cr_map[f"id:{cid}"] = brand_creative_entry
        norm_b = re.sub(r"\s+", " ", resolved_brand.lower()).strip()
        if norm_b:
            cr_map[f"brand:{norm_b}"] = brand_creative_entry
        norm_c = re.sub(r"\s+", " ", resolved_cname.lower()).strip()
        if norm_c:
            cr_map[f"campaign:{norm_c}"] = brand_creative_entry
        write_bucket_json("json_db/brand_creatives.json", cr_map)

        # 3. Update Board Workflow (json_db/board_workflow.json + app_state mirror)
        cur_jbw = read_bucket_json("json_db/board_workflow.json", default={}, force_refresh=True)
        cur_app = load_app_state(force_refresh=True)
        bw_map = merge_board_workflow_maps(
            cur_jbw if isinstance(cur_jbw, dict) else {},
            cur_app.get("boardWorkflow") if isinstance(cur_app.get("boardWorkflow"), dict) else {},
        )
        bw_map = ensure_workflow_entries_for_campaigns(bw_map, camps, ws.get("agency"), brand_creatives_map=cr_map)
        prev_bw = bw_map.get(cid) if isinstance(bw_map.get(cid), dict) else {}
        ag = ws.get("agency") if isinstance(ws.get("agency"), dict) else {}
        board_entry = {
            **prev_bw,
            "campaignId": cid,
            "jobCode": resolved_jc,
            "campaignName": resolved_cname,
            "brandName": resolved_brand or prev_bw.get("brandName") or "",
            "location": prev_bw.get("location") or (matched.get("location") if matched else "") or "Chennai",
            "agencyName": prev_bw.get("agencyName") or ag.get("name") or "Kraft Media Solutions",
            "agencyCode": prev_bw.get("agencyCode") or ag.get("code") or "AGY-4827-1936",
            "creative": safe_file,
            "creativeName": safe_file,
            "creativeUrl": image_url,
            "brandCreativeUrl": image_url,
            "creativeObjectKey": object_key or "",
            "creativeUploadedAt": now_iso,
            "creativeIsSupabase": is_sb,
            "steps": prev_bw.get("steps") or _build_empty_board_steps(),
            "createdAt": prev_bw.get("createdAt") or now_iso,
            "updatedAt": now_iso,
        }
        bw_map[cid] = board_entry
        write_bucket_json("json_db/board_workflow.json", bw_map)

        merged_app = {
            **(cur_app if isinstance(cur_app, dict) else {}),
            "boardWorkflow": bw_map,
            "brandCreativesMap": {
                **(cur_app.get("brandCreativesMap") if isinstance(cur_app, dict) and isinstance(cur_app.get("brandCreativesMap"), dict) else {}),
                **cr_map,
            },
            "brandCreativeUrl": image_url,
        }
        write_json_record("app_state.json", merged_app)
        write_bucket_json("json_db/app_state.json", merged_app)

        # 4. Update Pipeline for this campaignId
        pipelines = load_pipelines(force_refresh=True)
        prev_pipe = pipelines.get(cid) if isinstance(pipelines.get(cid), dict) else {}
        prev_cr = prev_pipe.get("creative") if isinstance(prev_pipe.get("creative"), dict) else {}
        next_pipe = {
            **prev_pipe,
            "campaignId": cid,
            "jobCode": resolved_jc,
            "brand": resolved_brand or prev_pipe.get("brand") or "",
            "campaignName": resolved_cname,
            "creative": {
                **prev_cr,
                "fileName": safe_file,
                "imageUrl": image_url,
                "supabaseUrl": image_url if is_sb else prev_cr.get("supabaseUrl", ""),
                "objectKey": object_key or "",
                "isSupabase": is_sb,
                "uploadedAt": now_iso,
                "boardId": prev_cr.get("boardId") or "ST-BOARD-CH01",
                **({"fileSize": file_size} if file_size else {}),
            },
            "lastUpdated": now_iso,
        }
        pipelines[cid] = next_pipe
        write_json_record("pipelines.json", pipelines)
        write_bucket_json("json_db/pipelines.json", pipelines)

        # 5. Append Workflow Event
        try:
            append_workflow_event({
                "eventType": "BRAND_CREATIVE_UPLOADED",
                "campaignId": cid,
                "jobCode": resolved_jc,
                "brand": resolved_brand,
                "details": {
                    "campaignName": resolved_cname,
                    "fileName": safe_file,
                    "imageUrl": image_url,
                    "objectKey": object_key or "",
                    "isSupabase": is_sb,
                },
            })
        except Exception:
            pass

        return {
            "campaignId": cid,
            "jobCode": resolved_jc,
            "fileName": safe_file,
            "imageUrl": image_url,
            "objectKey": object_key or "",
            "isSupabase": is_sb,
            "uploadedAt": now_iso,
            "boardWorkflowEntry": board_entry,
            "brandCreativeEntry": brand_creative_entry,
        }


def resolve_campaign_creative_url(
    campaign_id: str = "",
    brand_name: str = "",
    campaign_name: str = "",
) -> str:
    """Resolve the uploaded brand/campaign creative URL from Workspace, Brand Creatives, Board Workflow, Bucket & Pipelines."""
    cid = (campaign_id or "").strip()
    nb = re.sub(r"\s+", " ", (brand_name or "").strip().lower())
    nc = re.sub(r"\s+", " ", (campaign_name or "").strip().lower())
    candidates: list[str] = []

    try:
        ws = load_workspace(force_refresh=False)
        camps = ws.get("campaigns") or []
    except Exception:
        camps = []

    try:
        cr_map = read_bucket_json("json_db/brand_creatives.json", default={}, force_refresh=False)
        if not isinstance(cr_map, dict):
            cr_map = {}
    except Exception:
        cr_map = {}

    try:
        bw_map = read_bucket_json("json_db/board_workflow.json", default={}, force_refresh=False)
        if not isinstance(bw_map, dict):
            bw_map = {}
    except Exception:
        bw_map = {}

    # 1. Exact campaignId match in workspace.campaigns (from Create Campaign or Brand Review)
    if cid:
        for c in camps:
            if isinstance(c, dict) and str(c.get("id")) == cid and _is_real_creative_url(c.get("creativeUrl")):
                candidates.append(c["creativeUrl"])
        # 2. json_db/brand_creatives.json['id:<cid>']
        ce = cr_map.get(f"id:{cid}")
        if isinstance(ce, dict):
            candidates.extend([ce.get("supabaseUrl"), ce.get("imageUrl")])
        # 3. json_db/board_workflow.json[cid]
        be = bw_map.get(cid)
        if isinstance(be, dict):
            candidates.extend([be.get("creativeUrl"), be.get("brandCreativeUrl")])
        # 4. compact_bucket_index()['byCampaignCreative'][cid]
        try:
            bidx = compact_bucket_index(force_refresh=False)
            bc_url = (bidx.get("byCampaignCreative") or {}).get(cid)
            if _is_real_creative_url(bc_url):
                candidates.append(bc_url)
        except Exception:
            pass

    win = _pick_winning_creative_url(*candidates)
    if win:
        return win

    # 5. Matching brand_name or campaign_name in workspace.campaigns & brand_creatives.json
    fallback_candidates: list[str] = []
    if nb or nc:
        for c in camps:
            if not isinstance(c, dict) or not _is_real_creative_url(c.get("creativeUrl")):
                continue
            cb = re.sub(r"\s+", " ", str(c.get("brand") or "").strip().lower())
            cn = re.sub(r"\s+", " ", str(c.get("name") or "").strip().lower())
            if (nb and cb == nb) or (nc and cn == nc):
                fallback_candidates.append(c["creativeUrl"])
        if nb and isinstance(cr_map.get(f"brand:{nb}"), dict):
            fallback_candidates.extend([cr_map[f"brand:{nb}"].get("supabaseUrl"), cr_map[f"brand:{nb}"].get("imageUrl")])
        if nc and isinstance(cr_map.get(f"campaign:{nc}"), dict):
            fallback_candidates.extend([cr_map[f"campaign:{nc}"].get("supabaseUrl"), cr_map[f"campaign:{nc}"].get("imageUrl")])

    win_fb = _pick_winning_creative_url(*fallback_candidates)
    if win_fb:
        return win_fb

    # 6. load_pipelines()[cid]['creative']['imageUrl']
    if cid:
        try:
            pipes = load_pipelines(force_refresh=False)
            p_cr = (pipes.get(cid) or {}).get("creative") or {}
            p_url = _pick_winning_creative_url(p_cr.get("supabaseUrl"), p_cr.get("imageUrl"))
            if p_url:
                return p_url
        except Exception:
            pass

    return ""


def _recompute_ibox_summary(feed: dict) -> dict:
    out = copy.deepcopy(feed) if isinstance(feed, dict) else {}
    days_raw = out.get("days") if isinstance(out.get("days"), dict) else {}
    norm_days = {}
    for dk, dv in days_raw.items():
        if not isinstance(dv, dict):
            continue
        try:
            d_num = int(dv.get("day") or dk)
        except Exception:
            continue
        d_str = str(d_num)
        slots = dict(dv.get("slots") if isinstance(dv.get("slots"), dict) else {})
        d_clean = {
            "day": d_num,
            "iboxMorning": dv.get("iboxMorning") or slots.get("1") or "",
            "iboxEvening": dv.get("iboxEvening") or slots.get("2") or "",
            "proofRunnerMorning": dv.get("proofRunnerMorning") or slots.get("3") or "",
            "proofRunnerEvening": dv.get("proofRunnerEvening") or slots.get("4") or "",
            "slots": {
                "1": slots.get("1") or dv.get("iboxMorning") or "",
                "2": slots.get("2") or dv.get("iboxEvening") or "",
                "3": slots.get("3") or dv.get("proofRunnerMorning") or "",
                "4": slots.get("4") or dv.get("proofRunnerEvening") or "",
            },
            "updatedAt": dv.get("updatedAt") or out.get("updatedAt") or "",
        }
        norm_days[d_str] = d_clean

    out["days"] = norm_days
    out["totalDaysWithProofs"] = len(norm_days)
    if "1" in norm_days:
        out["day01"] = norm_days["1"]
    if norm_days:
        latest_num = max(int(k) for k in norm_days.keys())
        latest_day = norm_days[str(latest_num)]
        day1_or_latest = norm_days.get("1") or latest_day
        out["latestDay"] = latest_num
        out["latest"] = latest_day
        for sk in ("iboxMorning", "iboxEvening", "proofRunnerMorning", "proofRunnerEvening"):
            out[sk] = latest_day.get(sk) or day1_or_latest.get(sk) or out.get(sk) or ""
    else:
        out["latestDay"] = 0
        out["latest"] = {}
    return out


def load_ibox_feeds(force_refresh: bool = False) -> dict:
    rec_ib = read_json_record("ibox_feeds.json", default={}, force_refresh=force_refresh)
    jdb_ib = read_bucket_json("json_db/ibox_feeds.json", default={}, force_refresh=force_refresh)
    feeds: dict = {}
    for src in (rec_ib, jdb_ib):
        if not isinstance(src, dict):
            continue
        for cid, entry in src.items():
            if not cid or not isinstance(entry, dict):
                continue
            prev = feeds.get(cid) if isinstance(feeds.get(cid), dict) else {}
            prev_days = prev.get("days") if isinstance(prev.get("days"), dict) else {}
            in_days = entry.get("days") if isinstance(entry.get("days"), dict) else {}
            merged_days = copy.deepcopy(prev_days)
            for dk, dv in in_days.items():
                if not isinstance(dv, dict):
                    continue
                pd = merged_days.get(dk) if isinstance(merged_days.get(dk), dict) else {}
                ps = pd.get("slots") if isinstance(pd.get("slots"), dict) else {}
                ins = dv.get("slots") if isinstance(dv.get("slots"), dict) else {}
                merged_days[dk] = {
                    **pd,
                    **dv,
                    "slots": {**ps, **ins},
                }
            feeds[cid] = _recompute_ibox_summary({**prev, **entry, "campaignId": cid, "days": merged_days})

    # Backfill missing campaign dailyProofs from pipelines if not yet in ibox_feeds.json
    try:
        pipelines = load_pipelines(force_refresh=False)
        for cid, pipe in (pipelines or {}).items():
            if not cid or not isinstance(pipe, dict):
                continue
            dp = pipe.get("dailyProofs")
            if not isinstance(dp, dict):
                continue
            cur_entry = feeds.get(cid) if isinstance(feeds.get(cid), dict) else {"campaignId": cid, "days": {}}
            cur_days = dict(cur_entry.get("days") or {})
            added = False
            for dp_key, dp_val in dp.items():
                if not isinstance(dp_val, dict):
                    continue
                d_str = ""
                if dp_key == f"camp:{cid}":
                    d_str = "1"
                elif dp_key.startswith(f"camp:{cid}:d"):
                    d_str = dp_key.split(":d", 1)[1]
                elif str(dp_key).isdigit() and cid == "CMP-004":
                    d_str = str(int(dp_key))
                if not d_str or not d_str.isdigit():
                    continue
                existing_day = cur_days.get(d_str) or {"day": int(d_str), "slots": {}}
                slots = dict(existing_day.get("slots") or {})
                for sn, sk in DAILY_SLOT_KEYS.items():
                    u = dp_val.get(sk)
                    if _is_real_creative_url(u) and not existing_day.get(sk):
                        existing_day[sk] = u
                        slots[str(sn)] = u
                        added = True
                if added:
                    existing_day["slots"] = slots
                    existing_day["updatedAt"] = dp_val.get("updatedAt") or existing_day.get("updatedAt") or ""
                    cur_days[d_str] = existing_day
            if added or (cid in feeds):
                cur_entry.setdefault("jobCode", pipe.get("jobCode") or f"JOB-{cid}")
                cur_entry.setdefault("brandName", pipe.get("brand") or "")
                cur_entry.setdefault("campaignName", pipe.get("campaignName") or cid)
                cur_entry["days"] = cur_days
                feeds[cid] = _recompute_ibox_summary(cur_entry)
    except Exception:
        pass
    return feeds


def save_campaign_daily_proof(
    campaign_id: str,
    day: int,
    slot_key: str,
    image_url: str,
    slot: int | None = None,
    object_key: str = "",
    job_code: str = "",
    brand_name: str = "",
    campaign_name: str = "",
    asset_code: str = "",
    location: str = "",
    is_supabase: bool = True,
) -> dict:
    """Persist day-by-day 4-angle campaign verification image across Supabase iBox, Board Workflow, Pipelines & Workspace."""
    cid = (campaign_id or "").strip() or "CMP-004"
    try:
        day_num = max(1, int(day or 1))
    except Exception:
        day_num = 1
    day_str = str(day_num)
    slot_num, resolved_slot_key = _normalize_daily_slot(slot=slot, slot_key=slot_key)
    now_iso = datetime.now(timezone.utc).isoformat()
    is_sb = bool(is_supabase or is_supabase_url(image_url))

    with _LOCK:
        # 1. Load workspace for campaign metadata
        ws = load_workspace(force_refresh=True)
        camps = list(ws.get("campaigns") or [])
        matched = None
        for c in camps:
            if isinstance(c, dict) and str(c.get("id")) == cid:
                matched = c
                break

        resolved_brand = (brand_name or (matched.get("brand") if matched else "") or "").strip()
        resolved_cname = (campaign_name or (matched.get("name") if matched else "") or cid).strip()
        resolved_jc = (
            job_code
            or (matched.get("jobCode") if matched else "")
            or (f"JOB-{cid[4:]}" if cid.startswith("CMP-") else f"JOB-{cid}")
        ).strip()
        resolved_asset = (
            asset_code
            or ((matched.get("assetIds") or [None])[0] if matched else None)
            or "CH17-02-001"
        )
        resolved_loc = (location or (matched.get("location") if matched else "") or "Chennai").strip()

        # 2. Update dedicated iBox Feeds (json_db/ibox_feeds.json & records/ibox_feeds.json)
        feeds = load_ibox_feeds(force_refresh=True)
        prev_feed = feeds.get(cid) if isinstance(feeds.get(cid), dict) else {}
        days_map = copy.deepcopy(prev_feed.get("days") if isinstance(prev_feed.get("days"), dict) else {})
        prev_day = days_map.get(day_str) if isinstance(days_map.get(day_str), dict) else {"day": day_num, "slots": {}}
        day_slots = dict(prev_day.get("slots") if isinstance(prev_day.get("slots"), dict) else {})
        day_slots[str(slot_num)] = image_url
        updated_day = {
            **prev_day,
            "day": day_num,
            resolved_slot_key: image_url,
            "slots": day_slots,
            "isSupabase": is_sb,
            "updatedAt": now_iso,
        }
        if object_key:
            obj_keys = dict(prev_day.get("objectKeys") if isinstance(prev_day.get("objectKeys"), dict) else {})
            obj_keys[resolved_slot_key] = object_key
            updated_day["objectKeys"] = obj_keys
        days_map[day_str] = updated_day

        ibox_entry = _recompute_ibox_summary({
            **prev_feed,
            "campaignId": cid,
            "jobCode": resolved_jc,
            "brandName": resolved_brand,
            "campaignName": resolved_cname,
            "assetCode": resolved_asset,
            "location": resolved_loc,
            "days": days_map,
            "updatedAt": now_iso,
        })
        feeds[cid] = ibox_entry
        write_json_record("ibox_feeds.json", feeds)
        write_bucket_json("json_db/ibox_feeds.json", feeds)

        # 3. Update Pipelines (records/pipelines.json & json_db/pipelines.json)
        pipelines = load_pipelines(force_refresh=True)
        prev_pipe = pipelines.get(cid) if isinstance(pipelines.get(cid), dict) else {}
        prev_dp = copy.deepcopy(prev_pipe.get("dailyProofs") if isinstance(prev_pipe.get("dailyProofs"), dict) else {})
        per_day_key = f"camp:{cid}:d{day_num}"
        day_pipe_obj = {
            **(prev_dp.get(per_day_key) if isinstance(prev_dp.get(per_day_key), dict) else {}),
            resolved_slot_key: image_url,
            "updatedAt": now_iso,
        }
        prev_dp[per_day_key] = day_pipe_obj
        prev_dp[day_str] = day_pipe_obj
        master_key = f"camp:{cid}"
        if day_num == 1 or not isinstance(prev_dp.get(master_key), dict):
            prev_dp[master_key] = {
                **(prev_dp.get(master_key) if isinstance(prev_dp.get(master_key), dict) else {}),
                resolved_slot_key: image_url,
                "updatedAt": now_iso,
            }
        prev_stages = copy.deepcopy(prev_pipe.get("stages") if isinstance(prev_pipe.get("stages"), dict) else {})
        if resolved_slot_key == "iboxMorning":
            comp_st = dict(prev_stages.get("completed") if isinstance(prev_stages.get("completed"), dict) else {})
            comp_st["reached"] = True
            comp_st["finalBillboardPhoto"] = image_url
            comp_st["note"] = f"Completed proof saved from Day {day_num:02d} Morning Daylight View"
            prev_stages["completed"] = comp_st

        pipelines[cid] = {
            **prev_pipe,
            "campaignId": cid,
            "jobCode": resolved_jc,
            "brand": resolved_brand or prev_pipe.get("brand") or "",
            "campaignName": resolved_cname,
            "dailyProofs": prev_dp,
            "stages": prev_stages,
            "lastUpdated": now_iso,
        }
        write_json_record("pipelines.json", pipelines)
        write_bucket_json("json_db/pipelines.json", pipelines)

        # 4. Update Board Workflow & App State (json_db/board_workflow.json & app_state.json)
        cur_jbw = read_bucket_json("json_db/board_workflow.json", default={}, force_refresh=True)
        cur_app = load_app_state(force_refresh=True)
        jdb_cr = read_bucket_json("json_db/brand_creatives.json", default={}, force_refresh=True)
        bw_map = merge_board_workflow_maps(
            cur_jbw if isinstance(cur_jbw, dict) else {},
            cur_app.get("boardWorkflow") if isinstance(cur_app.get("boardWorkflow"), dict) else {},
        )
        bw_map = ensure_workflow_entries_for_campaigns(
            bw_map,
            camps,
            ws.get("agency"),
            brand_creatives_map=jdb_cr if isinstance(jdb_cr, dict) else {},
            ibox_feeds_map=feeds,
        )
        prev_bw = bw_map.get(cid) if isinstance(bw_map.get(cid), dict) else {}
        ag = ws.get("agency") if isinstance(ws.get("agency"), dict) else {}
        board_entry = {
            **prev_bw,
            "campaignId": cid,
            "jobCode": resolved_jc,
            "campaignName": resolved_cname,
            "brandName": resolved_brand or prev_bw.get("brandName") or "",
            "location": resolved_loc,
            "agencyName": prev_bw.get("agencyName") or ag.get("name") or "Kraft Media Solutions",
            "agencyCode": prev_bw.get("agencyCode") or ag.get("code") or "AGY-4827-1936",
            "steps": prev_bw.get("steps") or _build_empty_board_steps(),
            "ibox": ibox_entry,
            "dailyProofs": days_map,
            "createdAt": prev_bw.get("createdAt") or now_iso,
            "updatedAt": now_iso,
        }
        bw_map[cid] = board_entry
        write_bucket_json("json_db/board_workflow.json", bw_map)

        merged_app = {
            **(cur_app if isinstance(cur_app, dict) else {}),
            "boardWorkflow": bw_map,
            "iboxFeeds": feeds,
        }
        write_json_record("app_state.json", merged_app)
        write_bucket_json("json_db/app_state.json", merged_app)

        # 5. Mirror compact iBox status onto matching campaign in Workspace / Campaigns
        if matched is not None:
            compact_ibox = {
                "latestDay": ibox_entry.get("latestDay", day_num),
                "totalDaysWithProofs": ibox_entry.get("totalDaysWithProofs", 1),
                "iboxMorning": ibox_entry.get("iboxMorning", ""),
                "iboxEvening": ibox_entry.get("iboxEvening", ""),
                "proofRunnerMorning": ibox_entry.get("proofRunnerMorning", ""),
                "proofRunnerEvening": ibox_entry.get("proofRunnerEvening", ""),
                "updatedAt": now_iso,
            }
            for idx, c in enumerate(camps):
                if isinstance(c, dict) and str(c.get("id")) == cid:
                    camps[idx] = {**c, "ibox": compact_ibox}
                    break
            ws["campaigns"] = camps
            ws["lastUpdated"] = now_iso
            write_json_record("workspace.json", ws)
            write_bucket_json("json_db/workspace.json", ws)
            write_bucket_json("json_db/campaigns.json", camps)

        # 6. Append Workflow Event
        try:
            append_workflow_event({
                "eventType": "DAILY_IBOX_PROOF_SAVED",
                "campaignId": cid,
                "jobCode": resolved_jc,
                "brand": resolved_brand,
                "details": {
                    "campaignName": resolved_cname,
                    "day": day_num,
                    "slot": slot_num,
                    "slotKey": resolved_slot_key,
                    "imageUrl": image_url,
                    "objectKey": object_key or "",
                    "isSupabase": is_sb,
                },
            })
        except Exception:
            pass

        return {
            "campaignId": cid,
            "jobCode": resolved_jc,
            "day": day_num,
            "slot": slot_num,
            "slotKey": resolved_slot_key,
            "imageUrl": image_url,
            "objectKey": object_key or "",
            "isSupabase": is_sb,
            "updatedAt": now_iso,
            "ibox": ibox_entry,
            "boardWorkflowEntry": board_entry,
        }


def _derive_ibox_slots_from_board_entry(entry: dict) -> dict:
    """Derive the 4 iBox Completed-module daily proof slots from completed workflow steps."""
    if not isinstance(entry, dict):
        return {}
    steps = entry.get("steps") if isinstance(entry.get("steps"), dict) else {}

    def _step_img(role_key: str, field: str) -> str:
        st = steps.get(role_key) if isinstance(steps.get(role_key), dict) else {}
        u = st.get(field) or ""
        return u.strip() if _is_real_creative_url(u) else ""

    ins_s2 = _step_img("installer", "space2Image")
    ins_s1 = _step_img("installer", "space1Image")
    pr_s1 = _step_img("proof-runner", "space1Image")
    pr_s2 = _step_img("proof-runner", "space2Image")
    prn_s1 = _step_img("printer", "space1Image")
    fab_s1 = _step_img("fabricator", "space1Image")
    log_s2 = _step_img("logistics", "space2Image")
    creative = entry.get("creativeUrl") or entry.get("brandCreativeUrl") or ""
    if not _is_real_creative_url(creative):
        creative = ""

    ins_done = str((steps.get("installer") or {}).get("status") or "").lower() == "completed"
    pr_done = str((steps.get("proof-runner") or {}).get("status") or "").lower() == "completed"
    if not (ins_done or pr_done or pr_s1 or pr_s2 or ins_s2):
        return {}

    slots = {}
    slot1 = ins_s2 or pr_s2 or ins_s1 or creative
    slot2 = ins_s1 or log_s2 or prn_s1 or pr_s2 or fab_s1 or slot1
    slot3 = pr_s1 or (pr_s2 if pr_done else "") or (ins_s2 if pr_done else "")
    slot4 = pr_s2 or (pr_s1 if pr_done else "") or (ins_s1 if pr_done else "")

    if slot1 and (ins_done or pr_done):
        slots["iboxMorning"] = slot1
    if slot2 and (ins_done or pr_done):
        slots["iboxEvening"] = slot2
    if slot3 and pr_done:
        slots["proofRunnerMorning"] = slot3
    if slot4 and pr_done:
        slots["proofRunnerEvening"] = slot4
    return slots


def _apply_ibox_slots_to_state(
    cid: str,
    entry: dict,
    slots_to_write: dict,
    day: int,
    feeds: dict,
    pipelines: dict,
    bw_map: dict,
    camps: list,
    agency: dict,
    now_iso: str,
) -> dict:
    """In-memory batch update of all 5 Supabase collections for one campaign's 4 iBox slots."""
    day_str = str(max(1, int(day or 1)))
    day_num = int(day_str)
    matched = next((c for c in camps if isinstance(c, dict) and str(c.get("id")) == cid), None)
    resolved_brand = (entry.get("brandName") or (matched.get("brand") if matched else "") or "").strip()
    resolved_cname = (entry.get("campaignName") or (matched.get("name") if matched else "") or cid).strip()
    resolved_jc = (
        entry.get("jobCode")
        or (matched.get("jobCode") if matched else "")
        or (f"JOB-{cid[4:]}" if cid.startswith("CMP-") else f"JOB-{cid}")
    ).strip()
    resolved_asset = (
        entry.get("assetCode")
        or ((matched.get("assetIds") or [None])[0] if matched else None)
        or "CH17-02-001"
    )
    resolved_loc = (entry.get("location") or (matched.get("location") if matched else "") or "Chennai").strip()

    # 1. ibox_feeds
    prev_feed = feeds.get(cid) if isinstance(feeds.get(cid), dict) else {}
    days_map = copy.deepcopy(prev_feed.get("days") if isinstance(prev_feed.get("days"), dict) else {})
    prev_day = days_map.get(day_str) if isinstance(days_map.get(day_str), dict) else {"day": day_num, "slots": {}}
    day_slots = dict(prev_day.get("slots") if isinstance(prev_day.get("slots"), dict) else {})
    updated_day = {**prev_day, "day": day_num, "isSupabase": True, "updatedAt": now_iso}
    for sk, img_u in slots_to_write.items():
        sn = DAILY_SLOT_NUMS[sk]
        updated_day[sk] = img_u
        day_slots[str(sn)] = img_u
    updated_day["slots"] = day_slots
    days_map[day_str] = updated_day

    ibox_entry = _recompute_ibox_summary({
        **prev_feed,
        "campaignId": cid,
        "jobCode": resolved_jc,
        "brandName": resolved_brand,
        "campaignName": resolved_cname,
        "assetCode": resolved_asset,
        "location": resolved_loc,
        "days": days_map,
        "updatedAt": now_iso,
    })
    feeds[cid] = ibox_entry

    # 2. pipelines
    prev_pipe = pipelines.get(cid) if isinstance(pipelines.get(cid), dict) else {}
    prev_dp = copy.deepcopy(prev_pipe.get("dailyProofs") if isinstance(prev_pipe.get("dailyProofs"), dict) else {})
    per_day_key = f"camp:{cid}:d{day_num}"
    day_pipe_obj = {
        **(prev_dp.get(per_day_key) if isinstance(prev_dp.get(per_day_key), dict) else {}),
        **slots_to_write,
        "updatedAt": now_iso,
    }
    prev_dp[per_day_key] = day_pipe_obj
    prev_dp[day_str] = day_pipe_obj
    master_key = f"camp:{cid}"
    prev_dp[master_key] = {
        **(prev_dp.get(master_key) if isinstance(prev_dp.get(master_key), dict) else {}),
        **slots_to_write,
        "updatedAt": now_iso,
    }
    prev_stages = copy.deepcopy(prev_pipe.get("stages") if isinstance(prev_pipe.get("stages"), dict) else {})
    if ibox_entry.get("iboxMorning"):
        comp_st = dict(prev_stages.get("completed") if isinstance(prev_stages.get("completed"), dict) else {})
        comp_st["reached"] = True
        comp_st["finalBillboardPhoto"] = ibox_entry["iboxMorning"]
        comp_st["note"] = f"Completed proof synced from Day {day_num:02d} Morning Daylight View"
        prev_stages["completed"] = comp_st
    pipelines[cid] = {
        **prev_pipe,
        "campaignId": cid,
        "jobCode": resolved_jc,
        "brand": resolved_brand or prev_pipe.get("brand") or "",
        "campaignName": resolved_cname,
        "dailyProofs": prev_dp,
        "stages": prev_stages,
        "lastUpdated": now_iso,
    }

    # 3. board_workflow
    done_count, pct, active_role, camp_status = _compute_workflow_progress(entry)
    prev_bw = bw_map.get(cid) if isinstance(bw_map.get(cid), dict) else entry
    bw_map[cid] = {
        **prev_bw,
        "campaignId": cid,
        "jobCode": resolved_jc,
        "campaignName": resolved_cname,
        "brandName": resolved_brand or prev_bw.get("brandName") or "",
        "location": resolved_loc,
        "agencyName": prev_bw.get("agencyName") or (agency or {}).get("name") or "Kraft Media Solutions",
        "agencyCode": prev_bw.get("agencyCode") or (agency or {}).get("code") or "AGY-4827-1936",
        "steps": prev_bw.get("steps") or _build_empty_board_steps(),
        "completedStepsCount": done_count,
        "progress": pct,
        "activeRole": active_role,
        "campaignStatus": camp_status,
        "ibox": ibox_entry,
        "dailyProofs": days_map,
        "createdAt": prev_bw.get("createdAt") or now_iso,
        "updatedAt": now_iso,
    }

    # 4. workspace / campaigns compact ibox mirror
    if matched is not None:
        compact_ibox = {
            "latestDay": ibox_entry.get("latestDay", day_num),
            "totalDaysWithProofs": ibox_entry.get("totalDaysWithProofs", 1),
            "iboxMorning": ibox_entry.get("iboxMorning", ""),
            "iboxEvening": ibox_entry.get("iboxEvening", ""),
            "proofRunnerMorning": ibox_entry.get("proofRunnerMorning", ""),
            "proofRunnerEvening": ibox_entry.get("proofRunnerEvening", ""),
            "updatedAt": now_iso,
        }
        for idx, c in enumerate(camps):
            if isinstance(c, dict) and str(c.get("id")) == cid:
                camps[idx] = {
                    **c,
                    "ibox": compact_ibox,
                    "progress": max(int(c.get("progress") or 0), pct),
                    "status": camp_status if pct >= 100 else (c.get("status") or camp_status),
                }
                break
    return ibox_entry


def sync_completed_campaign_to_ibox(campaign_id: str, board_entry: dict | None = None, day: int = 1) -> dict | None:
    """Atomically populate all 4 iBox Completed-module slots in one parallel batch write."""
    cid = (campaign_id or "").strip()
    if not cid:
        return None
    with _LOCK:
        ws = load_workspace(force_refresh=True)
        cur_app = load_app_state(force_refresh=True)
        feeds = load_ibox_feeds(force_refresh=True)
        pipelines = load_pipelines(force_refresh=True)
        bw_map = dict(cur_app.get("boardWorkflow") or {})
        entry = dict(board_entry if isinstance(board_entry, dict) else (bw_map.get(cid) or {}))
        if not entry:
            return None

        derived = _derive_ibox_slots_from_board_entry(entry)
        if not derived:
            return None

        existing_feed = feeds.get(cid) if isinstance(feeds.get(cid), dict) else {}
        existing_day = (existing_feed.get("days") or {}).get(str(day)) if isinstance(existing_feed.get("days"), dict) else {}
        if not isinstance(existing_day, dict):
            existing_day = {}

        slots_to_write = {}
        for sk in ("iboxMorning", "iboxEvening", "proofRunnerMorning", "proofRunnerEvening"):
            new_u = derived.get(sk)
            cur_u = existing_day.get(sk) or existing_feed.get(sk) or ""
            if new_u and not _is_real_creative_url(cur_u):
                slots_to_write[sk] = new_u
        if not slots_to_write:
            return existing_feed

        now_iso = datetime.now(timezone.utc).isoformat()
        camps = list(ws.get("campaigns") or [])
        ibox_entry = _apply_ibox_slots_to_state(
            cid, entry, slots_to_write, day, feeds, pipelines, bw_map, camps, ws.get("agency") or {}, now_iso
        )
        ws["campaigns"] = camps
        ws["lastUpdated"] = now_iso
        cur_app["boardWorkflow"] = bw_map
        cur_app["iboxFeeds"] = feeds
        _parallel_write_json([
            ("records/ibox_feeds.json", feeds),
            ("json_db/ibox_feeds.json", feeds),
            ("records/pipelines.json", pipelines),
            ("json_db/pipelines.json", pipelines),
            ("json_db/board_workflow.json", bw_map),
            ("records/app_state.json", cur_app),
            ("json_db/app_state.json", cur_app),
            ("records/workspace.json", ws),
            ("json_db/workspace.json", ws),
            ("json_db/campaigns.json", camps),
        ])
        return ibox_entry


def backfill_all_completed_ibox_feeds() -> dict:
    """Batch-sync every completed campaign's verified stakeholder proofs into the iBox Completed module in one fast pass."""
    with _LOCK:
        ws = load_workspace(force_refresh=True)
        cur_app = load_app_state(force_refresh=True)
        feeds = load_ibox_feeds(force_refresh=True)
        pipelines = load_pipelines(force_refresh=True)
        bw_map = dict(cur_app.get("boardWorkflow") or {})
        camps = list(ws.get("campaigns") or [])
        now_iso = datetime.now(timezone.utc).isoformat()
        synced_ids = []

        for cid, entry in list(bw_map.items()):
            if not isinstance(entry, dict):
                continue
            derived = _derive_ibox_slots_from_board_entry(entry)
            if not derived:
                continue
            existing_feed = feeds.get(cid) if isinstance(feeds.get(cid), dict) else {}
            existing_day = (existing_feed.get("days") or {}).get("1") if isinstance(existing_feed.get("days"), dict) else {}
            if not isinstance(existing_day, dict):
                existing_day = {}
            slots_to_write = {}
            for sk in ("iboxMorning", "iboxEvening", "proofRunnerMorning", "proofRunnerEvening"):
                new_u = derived.get(sk)
                cur_u = existing_day.get(sk) or existing_feed.get(sk) or ""
                if new_u and not _is_real_creative_url(cur_u):
                    slots_to_write[sk] = new_u
            if not slots_to_write:
                continue
            _apply_ibox_slots_to_state(
                cid, entry, slots_to_write, 1, feeds, pipelines, bw_map, camps, ws.get("agency") or {}, now_iso
            )
            synced_ids.append(cid)

        if synced_ids:
            ws["campaigns"] = camps
            ws["lastUpdated"] = now_iso
            cur_app["boardWorkflow"] = bw_map
            cur_app["iboxFeeds"] = feeds
            _parallel_write_json([
                ("records/ibox_feeds.json", feeds),
                ("json_db/ibox_feeds.json", feeds),
                ("records/pipelines.json", pipelines),
                ("json_db/pipelines.json", pipelines),
                ("json_db/board_workflow.json", bw_map),
                ("records/app_state.json", cur_app),
                ("json_db/app_state.json", cur_app),
                ("records/workspace.json", ws),
                ("json_db/workspace.json", ws),
                ("json_db/campaigns.json", camps),
            ])
        return {"syncedCount": len(synced_ids), "campaignIds": synced_ids}


def load_proofs(force_refresh: bool = False) -> list:
    rec_rows = read_json_record("stakeholder_proofs.json", default=[], force_refresh=force_refresh)
    jdb_rows = read_bucket_json("json_db/stakeholder_proofs.json", default=[], force_refresh=force_refresh)
    combined = []
    seen = set()
    for p in (list(rec_rows or []) + list(jdb_rows or [])):
        if not isinstance(p, dict):
            continue
        sig = (str(p.get("role") or ""), str(p.get("slot") or ""), str(p.get("jobCode") or ""), str(p.get("imageUrl") or ""))
        if sig in seen:
            continue
        seen.add(sig)
        combined.append(p)
    combined.sort(key=lambda p: str(p.get("createdAt") or ""), reverse=True)
    return combined[:500]


def append_proof(doc: dict) -> str:
    with _LOCK:
        jdb_proofs = read_bucket_json("json_db/stakeholder_proofs.json", default=[], force_refresh=True)
        if not isinstance(jdb_proofs, list):
            jdb_proofs = []
        rec_proofs = read_json_record("stakeholder_proofs.json", default=[], force_refresh=True)
        if not isinstance(rec_proofs, list):
            rec_proofs = []

        new_id = f"prf_{int(time.time() * 1000)}_{len(jdb_proofs) + 1}"
        item = {k: v for k, v in (doc or {}).items() if k != "_id"}
        item["id"] = new_id
        img_url = item.get("imageUrl") or ""
        is_sb = bool(item.get("isSupabase") or item.get("isR2") or is_supabase_url(img_url))
        item["isSupabase"] = is_sb
        item["isR2"] = is_sb
        if is_sb and img_url:
            item["supabaseUrl"] = img_url
            item["r2Url"] = img_url
        item["createdAt"] = datetime.now(timezone.utc).isoformat()

        jdb_proofs.insert(0, item)
        rec_proofs.insert(0, item)
        write_bucket_json("json_db/stakeholder_proofs.json", jdb_proofs[:500])
        write_json_record("stakeholder_proofs.json", rec_proofs[:500])
        _mirror_to_postgres("taaraa_proofs", {
            "id": new_id,
            "role": normalize_role(item.get("role") or "") or str(item.get("role") or ""),
            "slot": int(item.get("slot") or 1),
            "campaign_id": str(item.get("campaignId") or ""),
            "job_code": str(item.get("jobCode") or ""),
            "image_url": str(item.get("imageUrl") or ""),
            "is_supabase": bool(item.get("isSupabase")),
            "note": str(item.get("note") or ""),
            "created_at": item["createdAt"],
        }, on_conflict="id")

        norm_role = normalize_role(item.get("role") or "")
        if norm_role:
            role_proofs = read_bucket_json(f"json_db/stakeholders/{norm_role}/proofs.json", default=[], force_refresh=True)
            if not isinstance(role_proofs, list):
                role_proofs = []
            role_proofs.insert(0, item)
            write_bucket_json(f"json_db/stakeholders/{norm_role}/proofs.json", role_proofs[:200])
        return new_id


def build_proof_indexes(proofs: list) -> tuple[dict, dict]:
    supabase_proofs: dict = {}
    board_proofs: dict = {}
    sorted_rows = sorted(
        [p for p in (proofs or []) if isinstance(p, dict) and p.get("imageUrl")],
        key=lambda p: (bool(p.get("isSupabase") or is_supabase_url(p.get("imageUrl"))), p.get("createdAt") or ""),
        reverse=True,
    )
    for p in sorted_rows[:250]:
        raw_role = p.get("role") or ""
        norm_role = normalize_role(raw_role) or raw_role.strip().lower()
        slot_val = p.get("slot")
        if not norm_role or slot_val not in (1, 2, "1", "2"):
            continue
        slot_k = str(slot_val)
        pr_job_code = p.get("jobCode") or ""
        pr_url = p.get("imageUrl") or ""

        if bool(p.get("isSupabase") or is_supabase_url(pr_url)):
            sb_bucket = supabase_proofs.setdefault(norm_role, {"byJobCode": {}, "latest": {}})
            if slot_k not in sb_bucket["latest"]:
                sb_bucket["latest"][slot_k] = pr_url
            if pr_job_code:
                jc_sb = sb_bucket["byJobCode"].setdefault(pr_job_code, {})
                if slot_k not in jc_sb:
                    jc_sb[slot_k] = pr_url

        bp_bucket = board_proofs.setdefault(norm_role, {"byJobCode": {}, "byCampaignId": {}, "latest": {}})
        if slot_k not in bp_bucket["latest"]:
            bp_bucket["latest"][slot_k] = pr_url
        if pr_job_code:
            jc_bp = bp_bucket["byJobCode"].setdefault(pr_job_code, {})
            if slot_k not in jc_bp:
                jc_bp[slot_k] = pr_url
        cid = p.get("campaignId") or ""
        if not cid:
            m_url = re.search(r"/(CMP-[A-Za-z0-9_-]+)", pr_url)
            if m_url:
                cid = m_url.group(1)
            elif pr_job_code:
                if str(pr_job_code).upper().startswith("CMP-"):
                    cid = pr_job_code
                else:
                    m_jc = re.match(r"^JOB-(?:(?:PRN|FAB|LOG|INS|PRF)-)?(\d+)$", str(pr_job_code).strip(), re.IGNORECASE)
                    if m_jc:
                        cid = f"CMP-{m_jc.group(1)}"
        if cid:
            c_map = bp_bucket["byCampaignId"].setdefault(cid, {})
            if slot_k not in c_map:
                c_map[slot_k] = pr_url

    return supabase_proofs, board_proofs


def load_workflow_events(force_refresh: bool = False) -> list:
    rec_rows = read_json_record("workflow_events.json", default=[], force_refresh=force_refresh)
    jdb_rows = read_bucket_json("json_db/workflow_events.json", default=[], force_refresh=force_refresh)
    rows = list(rec_rows or [])
    seen_ids = {str(e.get("id")) for e in rows if isinstance(e, dict) and e.get("id")}
    for e in (jdb_rows or []):
        if isinstance(e, dict) and str(e.get("id") or "") not in seen_ids:
            rows.append(e)
    rows.sort(key=lambda e: str(e.get("createdAt") or ""), reverse=True)
    return rows[:500]


def append_workflow_event(doc: dict) -> str:
    with _LOCK:
        events = load_workflow_events(force_refresh=True)
        new_id = f"evt_{int(time.time() * 1000)}_{len(events) + 1}"
        item = {
            "id": new_id,
            "eventType": (doc or {}).get("eventType") or (doc or {}).get("type"),
            "role": (doc or {}).get("role"),
            "campaignId": (doc or {}).get("campaignId"),
            "jobCode": (doc or {}).get("jobCode"),
            "brand": (doc or {}).get("brand"),
            "details": (doc or {}).get("details") if isinstance((doc or {}).get("details"), dict) else (doc or {}),
            "createdAt": datetime.now(timezone.utc).isoformat(),
        }
        events.insert(0, item)
        trimmed = events[:500]
        write_json_record("workflow_events.json", trimmed)
        write_bucket_json("json_db/workflow_events.json", trimmed)
        _mirror_to_postgres("taaraa_workflow_events", {
            "id": new_id,
            "event_type": str(item.get("eventType") or "EVENT"),
            "role": item.get("role"),
            "campaign_id": item.get("campaignId"),
            "job_code": item.get("jobCode"),
            "brand": item.get("brand"),
            "details_json": item.get("details") or {},
            "created_at": item["createdAt"],
        }, on_conflict="id")
        return new_id


def sync_all_state(payload: dict | None = None) -> dict:
    """Persist & merge all Main Site state collections into both json_db/ and records/."""
    body = payload if isinstance(payload, dict) else {}
    counts: dict = {}
    with _LOCK:
        if isinstance(body.get("workspace"), dict) and body["workspace"]:
            ws, ws_counts = save_workspace_payload(body["workspace"])
            counts["workspace"] = ws_counts
        else:
            ws = load_workspace(force_refresh=True)
            ws, ws_counts = save_workspace_payload(ws)
            counts["workspace"] = ws_counts

        if isinstance(body.get("pipeline"), dict) and body["pipeline"].get("campaignId"):
            save_pipeline_doc(body["pipeline"]["campaignId"], body["pipeline"])
            counts["pipeline"] = body["pipeline"]["campaignId"]

        app_updates = body.get("appState") if isinstance(body.get("appState"), dict) else {}
        if isinstance(body.get("boardWorkflow"), dict):
            app_updates["boardWorkflow"] = body["boardWorkflow"]
        if isinstance(body.get("brandCreativesMap"), dict):
            app_updates["brandCreativesMap"] = body["brandCreativesMap"]
        if app_updates:
            updated_app = update_app_state_kv(app_updates)
            counts["appStateKeys"] = len(updated_app)

        if isinstance(body.get("boardSignals"), dict):
            bs = body["boardSignals"]
            save_board_signals(bs.get("role") or "all", bs.get("payload"), bs.get("allSignals") or bs.get("all"))
            counts["boardSignals"] = True

        st_in = body.get("stakeholders") if isinstance(body.get("stakeholders"), dict) else {}
        saved_roles = []
        for r, sdata in st_in.items():
            norm_r = normalize_role(r)
            if norm_r and isinstance(sdata, dict):
                save_stakeholder(norm_r, sdata)
                saved_roles.append(norm_r)
        if saved_roles:
            counts["stakeholders"] = saved_roles

        final_app = load_app_state(force_refresh=True)
        bw_count = len(final_app.get("boardWorkflow") or {})
        return {"counts": counts, "boardWorkflowCount": bw_count, "campaignsCount": len(ws.get("campaigns") or [])}


_LEGACY_SB_HOSTS = (
    "https://zqrlvfklzzwxcvntjzls.supabase.co",
    "https://fynpwypxwvehkglfjlll.supabase.co",
)
_SEED_CAMPAIGN_IDS = {"CMP-001", "CMP-002", "CMP-003", "CMP-004"}
_SYNTHETIC_CAMP_RE = re.compile(r"^CMP-(?:VERIFY|LOG|PRI|INS|FAB|PRO)-", re.IGNORECASE)


def _rewrite_legacy_sb_url(val):
    if not isinstance(val, str) or not val:
        return val
    out = val
    for old_host in _LEGACY_SB_HOSTS:
        if old_host in out:
            out = out.replace(old_host, SUPABASE_URL)
    return out


def _is_real_generated_campaign(c: dict) -> bool:
    if not isinstance(c, dict):
        return False
    cid = str(c.get("id") or "").strip()
    if not cid:
        return False
    if cid in _SEED_CAMPAIGN_IDS:
        return False
    if _SYNTHETIC_CAMP_RE.match(cid):
        return False
    brand = str(c.get("brand") or c.get("brandName") or "").strip()
    name = str(c.get("name") or c.get("campaignName") or "").strip()
    if brand.upper() == "VERIFY_BRAND":
        return False
    if not name or (name == cid and not brand):
        return False
    return True


def build_supabase_data_models(ws: dict, app_state: dict | None = None, ibox_feeds: dict | None = None) -> dict:
    """Resolve and join all real Supabase data models (Agency, Brands, Assets, Partners, Orders, Campaigns)."""
    ws_dict = ws if isinstance(ws, dict) else {}
    app_dict = app_state if isinstance(app_state, dict) else {}
    ibox_dict = ibox_feeds if isinstance(ibox_feeds, dict) else {}
    bw_map = app_dict.get("boardWorkflow") if isinstance(app_dict.get("boardWorkflow"), dict) else {}
    cr_map = app_dict.get("brandCreativesMap") if isinstance(app_dict.get("brandCreativesMap"), dict) else {}

    agency_model = copy.deepcopy(ws_dict.get("agency") if isinstance(ws_dict.get("agency"), dict) else {})

    assets_list = []
    assets_by_id = {}
    for a in (ws_dict.get("assets") or []):
        if not isinstance(a, dict) or not a.get("id"):
            continue
        item = copy.deepcopy(a)
        if item.get("image"):
            item["image"] = _rewrite_legacy_sb_url(item["image"])
        assets_list.append(item)
        assets_by_id[str(item["id"])] = item
        if item.get("code"):
            assets_by_id[str(item["code"])] = item

    brands_list = []
    brands_by_name = {}
    for b in (ws_dict.get("brands") or []):
        if not isinstance(b, dict) or not (b.get("name") or b.get("id")):
            continue
        item = copy.deepcopy(b)
        brands_list.append(item)
        if item.get("name"):
            brands_by_name[str(item["name"]).strip().lower()] = item

    partners_list = []
    partners_by_id = {}
    for p in (ws_dict.get("partners") or []):
        if not isinstance(p, dict) or not p.get("id"):
            continue
        item = copy.deepcopy(p)
        partners_list.append(item)
        partners_by_id[str(item["id"])] = item

    orders_list = [copy.deepcopy(o) for o in (ws_dict.get("orders") or []) if isinstance(o, dict)]

    raw_campaigns = [c for c in (ws_dict.get("campaigns") or []) if isinstance(c, dict) and c.get("id")]
    real_campaigns = [c for c in raw_campaigns if _is_real_generated_campaign(c)]
    selected_campaigns = real_campaigns if real_campaigns else [
        c for c in raw_campaigns if not _SYNTHETIC_CAMP_RE.match(str(c.get("id") or ""))
    ]

    enriched_campaigns = []
    for c in selected_campaigns:
        item = copy.deepcopy(c)
        cid = str(item["id"])
        bw_entry = bw_map.get(cid) if isinstance(bw_map.get(cid), dict) else {}
        cr_entry = cr_map.get(cid) if isinstance(cr_map.get(cid), dict) else {}

        # Rewrite any legacy Supabase URLs
        if item.get("creativeUrl"):
            item["creativeUrl"] = _rewrite_legacy_sb_url(item["creativeUrl"])
        elif bw_entry.get("creativeUrl") or bw_entry.get("brandCreativeUrl") or cr_entry.get("imageUrl"):
            item["creativeUrl"] = _rewrite_legacy_sb_url(
                bw_entry.get("creativeUrl") or bw_entry.get("brandCreativeUrl") or cr_entry.get("imageUrl")
            )

        # Join Asset data models
        matched_assets = []
        for aid in (item.get("assetIds") or []):
            am = assets_by_id.get(str(aid))
            if am:
                matched_assets.append(am)
        primary_asset = matched_assets[0] if matched_assets else (assets_list[0] if assets_list else None)
        if primary_asset:
            item["assetModel"] = primary_asset
            item.setdefault("assetCode", primary_asset.get("code") or primary_asset.get("id") or "")
            item.setdefault("assetName", primary_asset.get("name") or "")
            item.setdefault("assetArea", primary_asset.get("area") or "")
            item.setdefault("assetType", primary_asset.get("type") or item.get("channel") or "Billboard")
        item["assetModels"] = matched_assets

        # Join Brand data model
        b_key = str(item.get("brand") or bw_entry.get("brandName") or "").strip().lower()
        b_model = brands_by_name.get(b_key)
        if b_model:
            item["brandModel"] = b_model

        # Join Partner data models
        matched_partners = [partners_by_id[str(pid)] for pid in (item.get("participants") or []) if str(pid) in partners_by_id]
        item["partnerModels"] = matched_partners

        # Join Agency data model
        item["agencyModel"] = {
            **agency_model,
            **({"name": item["agencyName"]} if item.get("agencyName") else {}),
            **({"code": item["agencyCode"]} if item.get("agencyCode") else {}),
        }

        # Join Workflow & iBox data models
        if bw_entry:
            item["workflowModel"] = {
                "steps": bw_entry.get("steps") or {},
                "updatedAt": bw_entry.get("updatedAt") or "",
            }
        ibox_entry = ibox_dict.get(cid) or item.get("ibox")
        if isinstance(ibox_entry, dict):
            item["iboxModel"] = ibox_entry

        enriched_campaigns.append(item)

    enriched_campaigns.sort(
        key=lambda x: str(
            x.get("pushedToStakeholdersAt")
            or x.get("updatedAt")
            or x.get("createdAt")
            or x.get("start")
            or ""
        ),
        reverse=True,
    )

    return {
        "agency": agency_model,
        "brands": brands_list,
        "partners": partners_list,
        "assets": assets_list,
        "orders": orders_list,
        "campaigns": enriched_campaigns,
        "counts": {
            "campaigns": len(enriched_campaigns),
            "assets": len(assets_list),
            "brands": len(brands_list),
            "partners": len(partners_list),
            "orders": len(orders_list),
        },
    }


def load_full_db_state(campaign_id: str = "CMP-004") -> dict:
    try:
        with ThreadPoolExecutor(max_workers=5) as ex:
            f_ws = ex.submit(load_workspace, False)
            f_pipes = ex.submit(load_pipelines, False)
            f_app = ex.submit(load_app_state, False)
            f_sigs = ex.submit(load_board_signals, False)
            f_proofs = ex.submit(load_proofs, False)
            f_ibox = ex.submit(load_ibox_feeds, False)
            f_wtx = ex.submit(load_wallet_transactions, False)
            f_iss = ex.submit(load_issue_reports, False)
            f_roles = {r: ex.submit(load_stakeholder, r, False) for r in VALID_ROLES}

            ws = f_ws.result() or {}
            pipelines = f_pipes.result() or {}
            app_state = f_app.result() or {}
            board_sigs = f_sigs.result() or {}
            proofs = f_proofs.result() or {}
            ibox_feeds = f_ibox.result() or {}
            wallet_txs = f_wtx.result() or {}
            issue_reports = f_iss.result() or {}

            st_profiles = {}
            st_jobs = {}
            for r, fut in f_roles.items():
                try:
                    sdoc = fut.result() or {}
                    if isinstance(sdoc.get("profile"), dict) and sdoc["profile"]:
                        st_profiles[r] = sdoc["profile"]
                    if isinstance(sdoc.get("jobs"), dict) and sdoc["jobs"]:
                        st_jobs[r] = sdoc["jobs"]
                except Exception:
                    pass

        if "cart" in app_state and isinstance(app_state.get("cart"), dict):
            ws.setdefault("cart", app_state["cart"])

        data_models = build_supabase_data_models(ws, app_state=app_state, ibox_feeds=ibox_feeds)
        ws["campaigns"] = data_models["campaigns"]
        ws["assets"] = data_models["assets"]
        ws["brands"] = data_models["brands"]
        ws["partners"] = data_models["partners"]
        ws["orders"] = data_models["orders"]

        has_workspace = bool(
            ws.get("agency")
            or ws.get("brands")
            or ws.get("campaigns")
            or ws.get("partners")
            or ws.get("assets")
            or ws.get("orders")
        )
        supabase_proofs, board_proofs = build_proof_indexes(proofs)

        return {
            "success": True,
            "hasWorkspace": has_workspace,
            "workspace": ws if has_workspace else {},
            "dataModels": data_models,
            "pipeline": pipelines.get(campaign_id),
            "stakeholderProfiles": st_profiles,
            "stakeholderJobs": st_jobs,
            "boardSignals": {
                "all": board_sigs.get("all") or {},
                "byRole": board_sigs.get("byRole") or {},
            },
            "supabaseProofs": supabase_proofs,
            "boardProofs": board_proofs,
            "iboxFeeds": ibox_feeds,
            "walletTransactions": wallet_txs[:100],
            "issueReports": issue_reports[:100],
            "supabaseBucket": compact_bucket_index(force_refresh=False),
            "supabaseAuth": get_supabase_auth_state(),
            "appState": app_state,
        }
    except Exception as err:
        import traceback
        traceback.print_exc()
        return {
            "success": False,
            "error": str(err),
            "errorType": type(err).__name__,
            "campaignId": campaign_id,
        }


# ---------------------------------------------------------------------------
# Supabase-Backed Stakeholder Users, Wallet Ledger & Issue Reports
# ---------------------------------------------------------------------------

DEFAULT_DEMO_ACCOUNTS = (
    {"email": "pri@gmail.com", "password": "pri@123", "role": "printer", "label": "Printer", "target": "/portal/printer"},
    {"email": "inst@gmail.com", "password": "inst@123", "role": "installer", "label": "Installer", "target": "/portal/installer"},
    {"email": "log@gmail.com", "password": "log@123", "role": "logistics", "label": "Logistic", "target": "/portal/logistics"},
    {"email": "fab@gmail.com", "password": "fab@123", "role": "fabricator", "label": "Fabricator", "target": "/portal/fabricator"},
)


def _hash_password(password: str, salt: str | None = None) -> str:
    s = salt or secrets.token_hex(12)
    digest = hashlib.sha256(f"{s}:{password}".encode("utf-8")).hexdigest()
    return f"sha256${s}${digest}"


def _verify_password(password: str, stored: str | None) -> bool:
    if not stored:
        return False
    if stored.startswith("sha256$"):
        parts = stored.split("$", 2)
        if len(parts) != 3:
            return False
        _, salt, expected = parts
        actual = hashlib.sha256(f"{salt}:{password}".encode("utf-8")).hexdigest()
        return hmac.compare_digest(actual, expected)
    return hmac.compare_digest(str(stored), str(password))


def _sanitize_user_record(u: dict) -> dict:
    return {k: v for k, v in (u or {}).items() if k not in ("password", "passwordHash", "_id")}


def load_stakeholder_users(force_refresh: bool = False) -> list:
    rec_rows = read_json_record("stakeholder_users.json", default=[], force_refresh=force_refresh)
    jdb_rows = read_bucket_json("json_db/stakeholder_users.json", default=[], force_refresh=force_refresh)
    by_email: dict[str, dict] = {}
    for row in (list(jdb_rows or []) + list(rec_rows or [])):
        if isinstance(row, dict) and row.get("email"):
            em = str(row["email"]).strip().lower()
            by_email[em] = row
    return list(by_email.values())


def register_stakeholder_user(email: str, password: str, role: str, label: str, profile_obj: dict) -> tuple[dict, bool, str | None]:
    em = (email or "").strip().lower()
    safe_role = normalize_role(role) or "printer"
    now_iso = datetime.now(timezone.utc).isoformat()
    user_record = {
        "email": em,
        "passwordHash": _hash_password(password),
        "role": safe_role,
        "label": label or safe_role.title(),
        "target": f"/portal/{safe_role}",
        "businessName": (profile_obj or {}).get("businessName") or "",
        "nizamId": (profile_obj or {}).get("nizamId") or "",
        "mobile": (profile_obj or {}).get("mobile") or "",
        "address": (profile_obj or {}).get("address") or "",
        "pincode": (profile_obj or {}).get("pincode") or "",
        "createdAt": now_iso,
        "updatedAt": now_iso,
    }
    persisted = False
    err_msg = None
    try:
        with _LOCK:
            existing = load_stakeholder_users(force_refresh=True)
            filtered = [u for u in existing if str(u.get("email") or "").strip().lower() != em]
            filtered.insert(0, user_record)
            write_json_record("stakeholder_users.json", filtered[:500])
            write_bucket_json("json_db/stakeholder_users.json", filtered[:500])
            _mirror_to_postgres("taaraa_stakeholder_users", {
                "email": em,
                "password_hash": user_record["passwordHash"],
                "role": safe_role,
                "label": user_record["label"],
                "business_name": user_record["businessName"],
                "nizam_id": user_record["nizamId"],
                "mobile": user_record["mobile"],
                "address": user_record["address"],
                "pincode": user_record["pincode"],
                "created_at": now_iso,
                "updated_at": now_iso,
            }, on_conflict="email")
            if isinstance(profile_obj, dict) and profile_obj:
                save_stakeholder(safe_role, {"profile": profile_obj})
            append_workflow_event({
                "eventType": "STAKEHOLDER_REGISTERED",
                "role": safe_role,
                "details": {
                    "email": em,
                    "businessName": user_record["businessName"],
                    "nizamId": user_record["nizamId"],
                },
            })
            persisted = True
    except Exception as err:
        err_msg = str(err)
    return _sanitize_user_record(user_record), persisted, err_msg


def authenticate_stakeholder_user(email: str, password: str) -> dict | None:
    em = (email or "").strip().lower()
    if not em or not password:
        return None
    # Check Supabase-persisted accounts first
    try:
        for u in load_stakeholder_users(force_refresh=False):
            if str(u.get("email") or "").strip().lower() == em:
                if _verify_password(password, u.get("passwordHash") or u.get("password")):
                    return _sanitize_user_record(u)
    except Exception:
        pass
    # Fallback to built-in demo stakeholder accounts
    for acc in DEFAULT_DEMO_ACCOUNTS:
        if acc["email"] == em and hmac.compare_digest(acc["password"], password):
            return _sanitize_user_record(acc)
    return None


def load_wallet_transactions(force_refresh: bool = False) -> list:
    rec_rows = read_json_record("wallet_transactions.json", default=[], force_refresh=force_refresh)
    jdb_rows = read_bucket_json("json_db/wallet_transactions.json", default=[], force_refresh=force_refresh)
    seen = set()
    rows = []
    for item in (list(rec_rows or []) + list(jdb_rows or [])):
        if isinstance(item, dict):
            tid = str(item.get("id") or "")
            if tid and tid in seen:
                continue
            if tid:
                seen.add(tid)
            rows.append(item)
    rows.sort(key=lambda x: str(x.get("createdAt") or ""), reverse=True)
    return rows[:500]


def record_wallet_transaction(role: str, tx_type: str, amount: float, note: str = "", job_code: str = "", balance_after: float | None = None) -> dict:
    safe_role = normalize_role(role) or "printer"
    now_iso = datetime.now(timezone.utc).isoformat()
    tx = {
        "id": f"txn_{int(time.time() * 1000)}_{secrets.token_hex(3)}",
        "role": safe_role,
        "type": (tx_type or "credit").strip().lower(),
        "amount": round(float(amount or 0), 2),
        "balanceAfter": round(float(balance_after), 2) if balance_after is not None else None,
        "jobCode": job_code or "",
        "note": note or "",
        "status": "Completed",
        "createdAt": now_iso,
    }
    with _LOCK:
        rows = load_wallet_transactions(force_refresh=True)
        rows.insert(0, tx)
        trimmed = rows[:500]
        write_json_record("wallet_transactions.json", trimmed)
        write_bucket_json("json_db/wallet_transactions.json", trimmed)
        _mirror_to_postgres("taaraa_wallet_transactions", {
            "id": tx["id"],
            "role": safe_role,
            "tx_type": tx["type"],
            "amount": tx["amount"],
            "balance_after": tx["balanceAfter"],
            "job_code": tx["jobCode"],
            "note": tx["note"],
            "status": tx["status"],
            "created_at": now_iso,
        }, on_conflict="id")
        cur = load_stakeholder(safe_role, force_refresh=True)
        jobs = dict(cur.get("jobs") or {})
        role_txs = list(jobs.get("walletTransactions") or [])
        role_txs.insert(0, tx)
        patch = {"jobs": {"walletTransactions": role_txs[:100]}}
        if balance_after is not None:
            prof = dict(cur.get("profile") or {})
            prof["walletBalance"] = round(float(balance_after), 2)
            patch["profile"] = prof
        save_stakeholder(safe_role, patch)
        append_workflow_event({
            "eventType": "WALLET_WITHDRAWAL" if tx["type"] == "withdrawal" else "WALLET_CREDIT",
            "role": safe_role,
            "jobCode": job_code or None,
            "details": tx,
        })
    return tx


def load_issue_reports(force_refresh: bool = False) -> list:
    rec_rows = read_json_record("issue_reports.json", default=[], force_refresh=force_refresh)
    jdb_rows = read_bucket_json("json_db/issue_reports.json", default=[], force_refresh=force_refresh)
    seen = set()
    rows = []
    for item in (list(rec_rows or []) + list(jdb_rows or [])):
        if isinstance(item, dict):
            iid = str(item.get("id") or "")
            if iid and iid in seen:
                continue
            if iid:
                seen.add(iid)
            rows.append(item)
    rows.sort(key=lambda x: str(x.get("createdAt") or ""), reverse=True)
    return rows[:500]


def record_issue_report(role: str, doc: dict) -> dict:
    safe_role = normalize_role(role) or "proof-runner"
    now_iso = datetime.now(timezone.utc).isoformat()
    item = {
        "id": f"iss_{int(time.time() * 1000)}_{secrets.token_hex(3)}",
        "role": safe_role,
        "campaignId": (doc or {}).get("campaignId") or "",
        "jobCode": (doc or {}).get("jobCode") or "",
        "assetCode": (doc or {}).get("assetCode") or "",
        "issueType": (doc or {}).get("issueType") or "Site Issue",
        "description": (doc or {}).get("description") or "",
        "photoUrl": (doc or {}).get("photoUrl") or "",
        "payoutAmount": float((doc or {}).get("payoutAmount") or 0),
        "reportedBy": (doc or {}).get("reportedBy") or "",
        "status": "Reported",
        "createdAt": now_iso,
    }
    with _LOCK:
        rows = load_issue_reports(force_refresh=True)
        rows.insert(0, item)
        trimmed = rows[:500]
        write_json_record("issue_reports.json", trimmed)
        write_bucket_json("json_db/issue_reports.json", trimmed)
        _mirror_to_postgres("taaraa_issue_reports", {
            "id": item["id"],
            "role": safe_role,
            "campaign_id": item["campaignId"],
            "job_code": item["jobCode"],
            "asset_code": item["assetCode"],
            "issue_type": item["issueType"],
            "description": item["description"],
            "photo_url": item["photoUrl"],
            "payout_amount": item["payoutAmount"],
            "reported_by": item["reportedBy"],
            "status": item["status"],
            "created_at": now_iso,
        }, on_conflict="id")
        cur = load_stakeholder(safe_role, force_refresh=True)
        jobs = dict(cur.get("jobs") or {})
        role_issues = list(jobs.get("issueReports") or [])
        role_issues.insert(0, item)
        save_stakeholder(safe_role, {"jobs": {"issueReports": role_issues[:100]}})
        append_workflow_event({
            "eventType": "ISSUE_REPORTED",
            "role": safe_role,
            "campaignId": item["campaignId"] or None,
            "jobCode": item["jobCode"] or None,
            "details": item,
        })
    return item


def get_db_overview() -> dict:
    with ThreadPoolExecutor(max_workers=12) as ex:
        f_ws = ex.submit(load_workspace, False)
        f_pipes = ex.submit(load_pipelines, False)
        f_proofs = ex.submit(load_proofs, False)
        f_events = ex.submit(load_workflow_events, False)
        f_app = ex.submit(load_app_state, False)
        f_sigs = ex.submit(load_board_signals, False)
        f_ibox = ex.submit(load_ibox_feeds, False)
        f_users = ex.submit(load_stakeholder_users, False)
        f_wtx = ex.submit(load_wallet_transactions, False)
        f_iss = ex.submit(load_issue_reports, False)
        f_roles = {r: ex.submit(load_stakeholder, r, False) for r in VALID_ROLES}

        ws = f_ws.result()
        pipelines = f_pipes.result()
        proofs = f_proofs.result()
        events = f_events.result()
        app_state = f_app.result()
        board_sigs = f_sigs.result()
        ibox_feeds = f_ibox.result()
        users = f_users.result()
        wallet_txs = f_wtx.result()
        issue_reports = f_iss.result()
        role_docs = {r: fut.result() for r, fut in f_roles.items()}

    imgs = compact_bucket_index(force_refresh=False)

    roles_summary = {}
    bw = app_state.get("boardWorkflow") if isinstance(app_state, dict) and isinstance(app_state.get("boardWorkflow"), dict) else {}
    for r in VALID_ROLES:
        sdoc = role_docs.get(r) or {}
        jobs = sdoc.get("jobs") if isinstance(sdoc.get("jobs"), dict) else {}
        prof = sdoc.get("profile") if isinstance(sdoc.get("profile"), dict) else {}
        bw_active = 0
        bw_completed = 0
        for entry in bw.values():
            st = (entry.get("steps") or {}).get(r) if isinstance(entry, dict) else None
            if isinstance(st, dict):
                status = str(st.get("status") or "").lower()
                if status == "completed":
                    bw_completed += 1
                elif status in ("pending", "uploaded", "dispatched"):
                    bw_active += 1
        roles_summary[r] = {
            "completedJobs": len(jobs.get("completedJobs") or []) + bw_completed,
            "individualJobs": len(jobs.get("individualJobs") or []),
            "activeBoardJobs": bw_active,
            "walletBalance": prof.get("walletBalance"),
            "businessName": prof.get("businessName") or "",
            "hasProfile": bool(prof),
        }

    counts = {
        "workspace_campaigns": len(ws.get("campaigns") or []),
        "workspace_brands": len(ws.get("brands") or []),
        "workspace_partners": len(ws.get("partners") or []),
        "workspace_assets": len(ws.get("assets") or []),
        "workspace_orders": len(ws.get("orders") or []),
        "board_workflow": len(bw),
        "ibox_feeds": len(ibox_feeds),
        "pipelines": len(pipelines),
        "stakeholder_proofs": len(proofs),
        "stakeholder_users": len(users),
        "wallet_transactions": len(wallet_txs),
        "issue_reports": len(issue_reports),
        "workflow_events": len(events),
        "board_signals": len(board_sigs.get("byRole") or {}),
        "app_state": len(app_state),
        "images_bucket": int(imgs.get("count") or 0),
    }
    auth_state = get_supabase_auth_state()
    return {
        "provider": "supabase",
        "host": SUPABASE_URL.replace("https://", "").replace("http://", ""),
        "database": f"Supabase ({SUPABASE_BUCKET})",
        "bucket": SUPABASE_BUCKET,
        "publicUrl": SUPABASE_PUBLIC_BASE,
        "authMode": auth_state.get("mode", "unknown"),
        "canWrite": bool(auth_state.get("canWrite")),
        "secretKeyValid": bool(auth_state.get("secretKeyValid")),
        "warning": auth_state.get("warning"),
        "postgresMirror": get_postgres_mirror_status(),
        "tables": list(counts.keys()),
        "counts": counts,
        "rolesSummary": roles_summary,
        "totalRecords": sum(counts.values()),
    }


# ---------------------------------------------------------------------------
# Optional Non-Blocking Supabase Postgres REST Mirror & Cross-Module Engine
# ---------------------------------------------------------------------------

_PG_MIRROR_STATE: dict[str, object] = {
    "enabled": True,
    "availableTables": {},
    "lastError": None,
}

_PIPELINE_STAGE_BY_ROLE = {
    "fabricator": "fabricator",
    "printer": "printing",
    "logistics": "logistics",
    "installer": "installing",
    "proof-runner": "campaign",
}


def get_postgres_mirror_status() -> dict:
    return {
        "enabled": bool(_PG_MIRROR_STATE.get("enabled")),
        "availableTables": dict(_PG_MIRROR_STATE.get("availableTables") or {}),
        "lastError": _PG_MIRROR_STATE.get("lastError"),
    }


def _mirror_to_postgres(table: str, row: dict, on_conflict: str = "id") -> bool:
    """Best-effort mirror of records to Supabase Postgres REST API when schema tables exist."""
    if not table or not isinstance(row, dict):
        return False
    if _SUPABASE_AUTH_STATE.get("mode") == "publishable-readonly" or not SUPABASE_SECRET_KEY:
        return False
    known = _PG_MIRROR_STATE.get("availableTables")
    if isinstance(known, dict) and known.get(table) is False:
        return False
    try:
        url = f"{SUPABASE_URL}/rest/v1/{quote(table, safe='')}"
        if on_conflict:
            url += f"?on_conflict={quote(on_conflict, safe=',')}"
        resp = _get_session().post(
            url,
            json=row,
            headers=_auth_headers({
                "Content-Type": "application/json",
                "Prefer": "resolution=merge-duplicates,return=minimal",
            }),
            timeout=6,
        )
        if resp.ok:
            if isinstance(known, dict):
                known[table] = True
            return True
        if resp.status_code in (401, 403, 404):
            if isinstance(known, dict):
                known[table] = False
            _PG_MIRROR_STATE["lastError"] = f"Postgres mirror ({table}) HTTP {resp.status_code}"
        return False
    except Exception as err:
        _PG_MIRROR_STATE["lastError"] = str(err)
        return False


def _get_adjacent_roles(role: str) -> tuple[dict | None, dict | None, dict | None]:
    norm = normalize_role(role)
    for idx, meta in enumerate(BOARD_PROCESS_SEQUENCE):
        if meta["role"] == norm:
            prev_m = BOARD_PROCESS_SEQUENCE[idx - 1] if idx > 0 else None
            next_m = BOARD_PROCESS_SEQUENCE[idx + 1] if idx + 1 < len(BOARD_PROCESS_SEQUENCE) else None
            return prev_m, meta, next_m
    return None, None, None


def _compute_workflow_progress(entry: dict) -> tuple[int, int, str, str]:
    steps = entry.get("steps") if isinstance(entry.get("steps"), dict) else {}
    done_count = 0
    current_role = ""
    for meta in BOARD_PROCESS_SEQUENCE:
        rk = meta["role"]
        st = steps.get(rk) if isinstance(steps.get(rk), dict) else {}
        status = str(st.get("status") or "pending").lower()
        if status == "completed":
            done_count += 1
        elif not current_role:
            current_role = rk
    pct = int(round((done_count / len(BOARD_PROCESS_SEQUENCE)) * 100))
    if done_count >= len(BOARD_PROCESS_SEQUENCE):
        camp_status = "Live"
        current_role = "completed"
    elif done_count > 0:
        camp_status = "In Production"
    else:
        camp_status = "Scheduled"
    return done_count, pct, current_role, camp_status


def complete_module_step_interconnect(campaign_id: str, role: str, details: dict | None = None) -> dict:
    """Atomically complete a stakeholder module step in Supabase and hand off to the next module."""
    safe_role = normalize_role(role)
    if not safe_role:
        raise ValueError("Invalid stakeholder role")
    det = details if isinstance(details, dict) else {}
    cid = (campaign_id or det.get("campaignId") or "").strip() or "CMP-004"
    prev_meta, curr_meta, next_meta = _get_adjacent_roles(safe_role)
    now_iso = datetime.now(timezone.utc).isoformat()
    completed_at_label = det.get("completedAt") or datetime.now(timezone.utc).strftime("%d %b %Y • %H:%M UTC")
    s1 = (det.get("space1Image") or det.get("proofPhoto") or "").strip()
    s2 = (det.get("space2Image") or det.get("secondPhoto") or "").strip()
    completed_by = (det.get("completedBy") or det.get("businessName") or "").strip()
    job_code = (det.get("jobCode") or "").strip()
    payout_amount = float(det.get("payoutAmount") or 0)
    balance_after = det.get("balanceAfter")

    with _LOCK:
        # 1. Load & update board_workflow + app_state
        ws = load_workspace(force_refresh=True)
        app_state = load_app_state(force_refresh=True)
        bw_map = dict(app_state.get("boardWorkflow") or {})
        matched_camp = next((c for c in (ws.get("campaigns") or []) if isinstance(c, dict) and str(c.get("id")) == cid), None)
        if not matched_camp:
            matched_camp = {
                "id": cid,
                "jobCode": job_code or f"JOB-{cid}",
                "name": det.get("campaignName") or cid,
                "brand": det.get("brandName") or "",
                "location": det.get("location") or "Chennai",
            }
        bw_map = ensure_workflow_entries_for_campaigns(bw_map, [matched_camp], ws.get("agency"))
        entry = dict(bw_map.get(cid) or {})
        steps = dict(entry.get("steps") or _build_empty_board_steps())
        cur_step = dict(steps.get(safe_role) or {})
        cur_step.update({
            "step": curr_meta["step"] if curr_meta else cur_step.get("step", 1),
            "role": safe_role,
            "label": curr_meta["label"] if curr_meta else safe_role.title(),
            "processLabel": curr_meta["processLabel"] if curr_meta else "Process",
            "status": "completed",
            "space1Image": s1 or cur_step.get("space1Image"),
            "space2Image": s2 or cur_step.get("space2Image"),
            "completedAt": completed_at_label,
            "completedBy": completed_by or cur_step.get("completedBy") or "",
            "updatedAt": now_iso,
        })
        steps[safe_role] = cur_step

        # 2. Automatically unlock & hand off to the next module in the 5-stage sequence
        handoff_signal = None
        next_role = next_meta["role"] if next_meta else None
        if next_role:
            nxt_step = dict(steps.get(next_role) or {})
            if str(nxt_step.get("status") or "").lower() != "completed":
                nxt_step["status"] = "dispatched"
            nxt_step["handedOffFrom"] = safe_role
            nxt_step["handedOffFromLabel"] = curr_meta["label"] if curr_meta else safe_role.title()
            nxt_step["handedOffBy"] = completed_by
            nxt_step["handedOffAt"] = now_iso
            nxt_step["previousSpace1Image"] = cur_step.get("space1Image")
            nxt_step["previousSpace2Image"] = cur_step.get("space2Image")
            steps[next_role] = nxt_step

            sig_id = f"HND-{next_role[:3].upper()}-{int(time.time() * 1000) % 100000}"
            handoff_signal = {
                "signalId": sig_id,
                "boardId": BOARD_ID,
                "role": next_role,
                "campaignId": cid,
                "campaignName": entry.get("campaignName") or matched_camp.get("name") or cid,
                "brandName": entry.get("brandName") or matched_camp.get("brand") or "",
                "agencyName": entry.get("agencyName") or (ws.get("agency") or {}).get("name") or "Kraft Media Solutions",
                "agencyCode": entry.get("agencyCode") or (ws.get("agency") or {}).get("code") or "AGY-4827-1936",
                "jobCode": entry.get("jobCode") or job_code or f"JOB-{cid}",
                "processStep": next_meta["step"],
                "processLabel": next_meta["processLabel"],
                "handedOffFrom": safe_role,
                "handedOffFromLabel": curr_meta["label"] if curr_meta else safe_role.title(),
                "handedOffBy": completed_by,
                "handedOffAt": now_iso,
                "previousSpace1Image": cur_step.get("space1Image"),
                "previousSpace2Image": cur_step.get("space2Image"),
                "space1Image": nxt_step.get("space1Image"),
                "space2Image": nxt_step.get("space2Image"),
                "pushedAt": completed_at_label,
                "status": "ready_for_work",
            }

        entry["steps"] = steps
        entry["updatedAt"] = now_iso
        done_count, pct, active_role, camp_status = _compute_workflow_progress(entry)
        entry["completedStepsCount"] = done_count
        entry["progress"] = pct
        entry["activeRole"] = active_role
        entry["campaignStatus"] = camp_status
        bw_map[cid] = entry

        write_bucket_json("json_db/board_workflow.json", bw_map)
        app_state["boardWorkflow"] = bw_map
        write_json_record("app_state.json", app_state)
        write_bucket_json("json_db/app_state.json", app_state)

        # 3. Update workspace campaign progress & status so Main Agency App stays in sync
        updated_campaigns = []
        found_camp = False
        for c in (ws.get("campaigns") or []):
            if isinstance(c, dict) and str(c.get("id")) == cid:
                c_copy = dict(c)
                c_copy["progress"] = max(int(c_copy.get("progress") or 0), pct)
                c_copy["status"] = camp_status
                c_copy["activeModule"] = active_role
                c_copy["lastCompletedRole"] = safe_role
                c_copy["updatedAt"] = now_iso
                updated_campaigns.append(c_copy)
                found_camp = True
            else:
                updated_campaigns.append(c)
        if found_camp:
            save_workspace_payload({"campaigns": updated_campaigns, "lastUpdated": now_iso})

        # 4. Update board signals (mark current role completed & push handoff to next role)
        cur_sigs = load_board_signals(force_refresh=True)
        by_role_sig = dict(cur_sigs.get("byRole") or {})
        if isinstance(by_role_sig.get(safe_role), dict) and by_role_sig[safe_role].get("campaignId") == cid:
            done_sig = dict(by_role_sig[safe_role])
            done_sig["status"] = "completed"
            done_sig["completedAt"] = completed_at_label
            done_sig["completedBy"] = completed_by
            by_role_sig[safe_role] = done_sig
        if handoff_signal and next_role:
            by_role_sig[next_role] = handoff_signal
        all_sig = dict(cur_sigs.get("all") or {})
        all_sig["boardId"] = all_sig.get("boardId") or BOARD_ID
        all_sig["lastUpdated"] = now_iso
        all_sig["byRole"] = by_role_sig
        save_board_signals(next_role or safe_role, handoff_signal or by_role_sig.get(safe_role), all_sig)

        # 5. Update pipelines.json stage for current role + next role
        pipelines = load_pipelines(force_refresh=True)
        pdoc = dict(pipelines.get(cid) or {"campaignId": cid, "stages": {}})
        stages = dict(pdoc.get("stages") or {})
        curr_stage_key = _PIPELINE_STAGE_BY_ROLE.get(safe_role, safe_role)
        curr_stage = dict(stages.get(curr_stage_key) or {})
        curr_stage["status"] = "completed"
        curr_stage["completedAt"] = completed_at_label
        curr_stage["completedBy"] = completed_by
        if s1:
            curr_stage["proofPhoto"] = s1
        if s2:
            if safe_role == "printer":
                curr_stage["installerPhoto"] = s2
            elif safe_role == "logistics":
                curr_stage["deliveryPhoto"] = s2
            elif safe_role == "proof-runner":
                curr_stage["eveningPhoto"] = s2
            else:
                curr_stage["handoverPhoto"] = s2
        stages[curr_stage_key] = curr_stage
        if next_role:
            nxt_stage_key = _PIPELINE_STAGE_BY_ROLE.get(next_role, next_role)
            nxt_stage = dict(stages.get(nxt_stage_key) or {})
            if nxt_stage.get("status") != "completed":
                nxt_stage["status"] = "in_progress"
                nxt_stage["handedOffFrom"] = safe_role
                nxt_stage["handedOffAt"] = now_iso
            stages[nxt_stage_key] = nxt_stage
        pdoc["stages"] = stages
        pdoc["progress"] = pct
        pdoc["activeRole"] = active_role
        pdoc["lastUpdated"] = now_iso
        save_pipeline_doc(cid, pdoc)

        # 6. Record both Space 1 & Space 2 proofs in stakeholder_proofs.json
        for slot_num, img_url in ((1, s1), (2, s2)):
            if img_url:
                append_proof({
                    "role": safe_role,
                    "slot": slot_num,
                    "campaignId": cid,
                    "jobCode": entry.get("jobCode") or job_code,
                    "imageUrl": img_url,
                    "isSupabase": is_supabase_url(img_url),
                    "note": f"Interconnected completion ({curr_meta['label'] if curr_meta else safe_role}) Space {slot_num}",
                })

        # 7. Record wallet transaction if payoutAmount provided
        wallet_tx = None
        if payout_amount > 0:
            wallet_tx = record_wallet_transaction(
                role=safe_role,
                tx_type="credit",
                amount=payout_amount,
                note=f"Module settlement ({curr_meta['label'] if curr_meta else safe_role}): {entry.get('campaignName') or cid}",
                job_code=entry.get("jobCode") or job_code,
                balance_after=balance_after,
            )

        # 8. Record unified cross-module handoff event
        append_workflow_event({
            "eventType": "MODULE_HANDOFF" if next_role else "CAMPAIGN_ALL_MODULES_COMPLETED",
            "role": safe_role,
            "campaignId": cid,
            "jobCode": entry.get("jobCode") or job_code,
            "brand": entry.get("brandName") or "",
            "details": {
                "fromRole": safe_role,
                "toRole": next_role or "completed",
                "completedBy": completed_by,
                "progress": pct,
                "campaignStatus": camp_status,
                "payoutAmount": payout_amount,
            },
        })

        # 8b. Auto-populate iBox Completed module images (Slots 1-4) once Installer or Proof Runner completes
        ibox_synced = None
        if safe_role in ("installer", "proof-runner") or done_count >= len(BOARD_PROCESS_SEQUENCE):
            try:
                ibox_synced = sync_completed_campaign_to_ibox(cid, entry, day=1)
                if ibox_synced:
                    entry["ibox"] = ibox_synced
                    if isinstance(ibox_synced.get("days"), dict):
                        entry["dailyProofs"] = ibox_synced["days"]
            except Exception:
                pass

        # 9. Best-effort mirror to Supabase Postgres REST tables (if provisioned)
        _mirror_to_postgres("taaraa_board_workflows", {
            "campaign_id": cid,
            "job_code": entry.get("jobCode") or "",
            "campaign_name": entry.get("campaignName") or cid,
            "brand_name": entry.get("brandName") or "",
            "progress": pct,
            "active_role": active_role,
            "status": camp_status,
            "steps_json": steps,
            "updated_at": now_iso,
        }, on_conflict="campaign_id")

        return {
            "success": True,
            "campaignId": cid,
            "completedRole": safe_role,
            "nextRole": next_role,
            "nextRoleLabel": next_meta["label"] if next_meta else None,
            "progress": pct,
            "completedStepsCount": done_count,
            "campaignStatus": camp_status,
            "boardWorkflowEntry": entry,
            "handoffSignal": handoff_signal,
            "walletTransaction": wallet_tx,
        }


def dispatch_module_handoff(campaign_id: str, from_role: str, to_role: str | None = None, details: dict | None = None) -> dict:
    """Explicitly dispatch a cross-module handoff signal & proofs in Supabase."""
    safe_from = normalize_role(from_role)
    if not safe_from:
        raise ValueError("Invalid source role")
    _, curr_meta, default_next = _get_adjacent_roles(safe_from)
    safe_to = normalize_role(to_role or "") or (default_next["role"] if default_next else "")
    if not safe_to:
        raise ValueError("No target module available for handoff")
    _, target_meta, _ = _get_adjacent_roles(safe_to)
    det = details if isinstance(details, dict) else {}
    cid = (campaign_id or "").strip() or "CMP-004"
    now_iso = datetime.now(timezone.utc).isoformat()
    pushed_label = datetime.now(timezone.utc).strftime("%d %b %Y • %H:%M UTC")

    with _LOCK:
        app_state = load_app_state(force_refresh=True)
        bw_map = dict(app_state.get("boardWorkflow") or {})
        entry = dict(bw_map.get(cid) or {})
        steps = dict(entry.get("steps") or _build_empty_board_steps())
        from_step = dict(steps.get(safe_from) or {})
        to_step = dict(steps.get(safe_to) or {})
        if str(to_step.get("status") or "").lower() != "completed":
            to_step["status"] = "dispatched"
        to_step["handedOffFrom"] = safe_from
        to_step["handedOffFromLabel"] = curr_meta["label"] if curr_meta else safe_from.title()
        to_step["handedOffBy"] = det.get("handedOffBy") or from_step.get("completedBy") or ""
        to_step["handedOffAt"] = now_iso
        to_step["previousSpace1Image"] = det.get("space1Image") or from_step.get("space1Image")
        to_step["previousSpace2Image"] = det.get("space2Image") or from_step.get("space2Image")
        steps[safe_to] = to_step
        entry["campaignId"] = cid
        entry["steps"] = steps
        entry["updatedAt"] = now_iso
        bw_map[cid] = entry
        write_bucket_json("json_db/board_workflow.json", bw_map)
        app_state["boardWorkflow"] = bw_map
        write_json_record("app_state.json", app_state)
        write_bucket_json("json_db/app_state.json", app_state)

        signal = {
            "signalId": f"HND-{safe_to[:3].upper()}-{int(time.time() * 1000) % 100000}",
            "boardId": BOARD_ID,
            "role": safe_to,
            "campaignId": cid,
            "campaignName": entry.get("campaignName") or det.get("campaignName") or cid,
            "brandName": entry.get("brandName") or det.get("brandName") or "",
            "jobCode": entry.get("jobCode") or det.get("jobCode") or f"JOB-{cid}",
            "processStep": target_meta["step"] if target_meta else 1,
            "processLabel": target_meta["processLabel"] if target_meta else "Process",
            "handedOffFrom": safe_from,
            "handedOffFromLabel": curr_meta["label"] if curr_meta else safe_from.title(),
            "handedOffBy": to_step["handedOffBy"],
            "handedOffAt": now_iso,
            "previousSpace1Image": to_step.get("previousSpace1Image"),
            "previousSpace2Image": to_step.get("previousSpace2Image"),
            "pushedAt": pushed_label,
            "status": "ready_for_work",
            "note": det.get("note") or f"Handed off from {curr_meta['label'] if curr_meta else safe_from}",
        }
        cur_sigs = load_board_signals(force_refresh=True)
        by_role_sig = dict(cur_sigs.get("byRole") or {})
        by_role_sig[safe_to] = signal
        all_sig = dict(cur_sigs.get("all") or {})
        all_sig["boardId"] = all_sig.get("boardId") or BOARD_ID
        all_sig["lastUpdated"] = now_iso
        all_sig["byRole"] = by_role_sig
        save_board_signals(safe_to, signal, all_sig)
        append_workflow_event({
            "eventType": "MODULE_HANDOFF",
            "role": safe_from,
            "campaignId": cid,
            "jobCode": signal["jobCode"],
            "brand": signal["brandName"],
            "details": {"fromRole": safe_from, "toRole": safe_to, "note": signal["note"]},
        })
        return {"success": True, "signal": signal, "boardWorkflowEntry": entry}


def build_interconnect_matrix(limit_events: int = 25) -> dict:
    """Return the unified real-time cross-module interconnection matrix from Supabase."""
    with ThreadPoolExecutor(max_workers=10) as ex:
        f_ws = ex.submit(load_workspace, False)
        f_app = ex.submit(load_app_state, False)
        f_sigs = ex.submit(load_board_signals, False)
        f_events = ex.submit(load_workflow_events, False)
        f_issues = ex.submit(load_issue_reports, False)
        f_wtx = ex.submit(load_wallet_transactions, False)
        f_roles = {r: ex.submit(load_stakeholder, r, False) for r in VALID_ROLES}

        ws = f_ws.result()
        app_state = f_app.result()
        board_sigs = f_sigs.result()
        events = f_events.result()
        issues = f_issues.result()
        wallet_txs = f_wtx.result()
        role_docs = {r: fut.result() for r, fut in f_roles.items()}

    bw_map = ensure_workflow_entries_for_campaigns(
        app_state.get("boardWorkflow") if isinstance(app_state, dict) else {},
        ws.get("campaigns") or [],
        ws.get("agency") if isinstance(ws, dict) else {},
        brand_creatives_map=app_state.get("brandCreativesMap") if isinstance(app_state, dict) else {},
        ibox_feeds_map=app_state.get("iboxFeeds") if isinstance(app_state, dict) else {},
    )

    campaigns_matrix = []
    module_stats = {
        m["role"]: {
            "step": m["step"],
            "role": m["role"],
            "label": m["label"],
            "processLabel": m["processLabel"],
            "completed": 0,
            "active": 0,
            "pending": 0,
            "incomingHandoffs": 0,
            "individualJobs": len(((role_docs.get(m["role"]) or {}).get("jobs") or {}).get("individualJobs") or []),
            "walletBalance": ((role_docs.get(m["role"]) or {}).get("profile") or {}).get("walletBalance"),
            "businessName": ((role_docs.get(m["role"]) or {}).get("profile") or {}).get("businessName") or "",
            "latestSignal": (board_sigs.get("byRole") or {}).get(m["role"]),
        }
        for m in BOARD_PROCESS_SEQUENCE
    }

    for cid, entry in bw_map.items():
        if not isinstance(entry, dict):
            continue
        done_count, pct, active_role, camp_status = _compute_workflow_progress(entry)
        steps_out = []
        raw_steps = entry.get("steps") if isinstance(entry.get("steps"), dict) else {}
        for m in BOARD_PROCESS_SEQUENCE:
            rk = m["role"]
            st = raw_steps.get(rk) if isinstance(raw_steps.get(rk), dict) else {}
            status = str(st.get("status") or "pending").lower()
            if status == "completed":
                module_stats[rk]["completed"] += 1
            elif status in ("dispatched", "uploaded", "ready_for_work"):
                module_stats[rk]["active"] += 1
                if st.get("handedOffFrom"):
                    module_stats[rk]["incomingHandoffs"] += 1
            else:
                module_stats[rk]["pending"] += 1
            steps_out.append({
                "step": m["step"],
                "role": rk,
                "label": m["label"],
                "processLabel": m["processLabel"],
                "status": status,
                "space1Image": st.get("space1Image"),
                "space2Image": st.get("space2Image"),
                "completedAt": st.get("completedAt"),
                "completedBy": st.get("completedBy"),
                "handedOffFrom": st.get("handedOffFrom"),
                "handedOffAt": st.get("handedOffAt"),
                "previousSpace1Image": st.get("previousSpace1Image"),
                "previousSpace2Image": st.get("previousSpace2Image"),
            })
        campaigns_matrix.append({
            "campaignId": cid,
            "jobCode": entry.get("jobCode") or f"JOB-{cid}",
            "campaignName": entry.get("campaignName") or cid,
            "brandName": entry.get("brandName") or "",
            "location": entry.get("location") or "Chennai",
            "agencyName": entry.get("agencyName") or "",
            "creativeUrl": entry.get("creativeUrl") or entry.get("brandCreativeUrl") or "",
            "completedSteps": done_count,
            "totalSteps": len(BOARD_PROCESS_SEQUENCE),
            "progress": pct,
            "activeRole": active_role,
            "status": camp_status,
            "updatedAt": entry.get("updatedAt") or entry.get("createdAt") or "",
            "steps": steps_out,
        })

    campaigns_matrix.sort(key=lambda c: (c.get("updatedAt") or "", c.get("campaignId") or ""), reverse=True)
    auth_state = get_supabase_auth_state()
    return {
        "success": True,
        "provider": "supabase",
        "host": SUPABASE_URL.replace("https://", "").replace("http://", ""),
        "bucket": SUPABASE_BUCKET,
        "authMode": auth_state.get("mode", "unknown"),
        "canWrite": bool(auth_state.get("canWrite")),
        "warning": auth_state.get("warning"),
        "postgresMirror": get_postgres_mirror_status(),
        "connectedApps": {
            "mainAppUrl": MAIN_APP_URL,
            "boardSiteUrl": BOARD_SITE_URL,
            "boardId": BOARD_ID,
        },
        "sequence": list(BOARD_PROCESS_SEQUENCE),
        "modules": [module_stats[m["role"]] for m in BOARD_PROCESS_SEQUENCE],
        "campaigns": campaigns_matrix,
        "recentEvents": events[:limit_events],
        "openIssues": issues[:20],
        "recentTransactions": wallet_txs[:20],
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }



def _serialize_value(val):
    if isinstance(val, datetime):
        return val.isoformat()
    if isinstance(val, list):
        return [_serialize_value(v) for v in val]
    if isinstance(val, dict):
        return {k: _serialize_value(v) for k, v in val.items() if k != "_id"}
    return val


def _clean_doc(doc, include_id=False):
    if not doc:
        return None
    cleaned = {}
    if include_id and "id" in doc:
        cleaned["id"] = str(doc["id"])
    for k, v in doc.items():
        if k == "_id":
            continue
        cleaned[k] = _serialize_value(v)
    return cleaned


def build_role_prompt(role: str, slot: int, brand_name: str = "RAMRAJ COTTON", artwork_desc: str = "") -> str:
    brand_ctx = f" Brand: {brand_name}." if brand_name else ""
    art_ctx = f" {artwork_desc.strip()}" if artwork_desc and artwork_desc.strip() else ""
    if role == "printer":
        if slot == 1:
            return (
                "Using the exact design from the provided reference image of the brand’s uploaded poster, "
                "generate a realistic professional photograph of a large-format digital printer that has just finished printing that same poster. "
                "The finished poster is partially ejected from the machine and clearly shows the complete brand design with accurate colors, layout, "
                "and details matching the reference image. Soft studio lighting highlights the printer and the freshly printed poster. "
                "Clean modern print shop environment, slightly blurred background. "
                f"Photorealistic, sharp focus on the printed poster so the brand design is fully recognizable.{brand_ctx}{art_ctx}"
            )
        return (
            "Using the exact design from the provided reference image of the brand’s uploaded poster, "
            "generate a realistic photograph of a professional installer carefully collecting the finished printed poster. "
            "The poster (rolled or flat with protective packaging) clearly displays the brand’s design matching the reference image. "
            "Soft natural lighting, clean modern print facility in the background. "
            "Focus on the installer handling the poster so the brand design remains clearly visible. "
            f"Photorealistic, professional atmosphere.{brand_ctx}{art_ctx}"
        )
    if role == "installer":
        if slot == 1:
            return (
                "Using the exact design from the provided reference image of the brand’s uploaded poster/product, "
                "generate a realistic photograph of an installer receiving the finished fabricated product from a fabricator. "
                "The product packaging or the product itself clearly shows the brand design matching the reference image. "
                "Industrial but clean workshop loading area, natural daylight mixed with soft workshop lighting. "
                f"Focus on the handover so the brand design is recognizable. Photorealistic style.{brand_ctx}{art_ctx}"
            )
        return (
            "Using the exact design from the provided reference image of the brand’s uploaded poster, "
            "generate a realistic photograph of a professional installer standing next to the freshly installed poster/signage "
            "on a clean modern wall or storefront. The installed poster clearly displays the complete brand design matching the reference image, "
            "looking neat and professionally mounted. Soft natural lighting, contemporary commercial environment. "
            f"Sharp focus on the installed poster so the brand design is fully visible. Photorealistic.{brand_ctx}{art_ctx}"
        )
    if role == "fabricator":
        if slot == 1:
            return (
                "Using the exact design from the provided reference image of the brand’s uploaded poster/product, "
                "generate a realistic professional photograph of a fabricator’s workshop showing the completed fabricated product "
                "neatly arranged and ready for collection. The finished product clearly shows the brand design matching the reference image "
                "with accurate colors and details. Soft industrial lighting, clean organized workshop. "
                f"Focus on the finished product so the brand design is prominent. Photorealistic style.{brand_ctx}{art_ctx}"
            )
        return (
            "Using the exact design from the provided reference image of the brand’s uploaded poster/product, "
            "generate a realistic photograph of a logistics worker carefully collecting the finished product from the fabricator’s workshop. "
            "The product or its packaging clearly displays the brand design matching the reference image. "
            "Clean industrial loading area, soft natural and workshop lighting. "
            f"Focus on the handover moment with the brand design visible. Photorealistic.{brand_ctx}{art_ctx}"
        )
    if role == "logistics":
        return (
            "Using the exact design from the provided reference image of the brand’s uploaded poster/product, "
            "generate a realistic professional photograph of a logistics worker handing over the packaged product to an installer "
            "at a job site or commercial location. The product packaging clearly shows the brand design matching the reference image. "
            "Soft natural daylight, clean commercial background. Focus on the secure handover so the brand design remains recognizable. "
            f"Photorealistic, professional mood.{brand_ctx}{art_ctx}"
        )
    if role == "proof-runner":
        if slot == 1:
            return (
                "Using the exact design from the provided reference image of the brand’s uploaded poster, "
                "generate a clean modern smartphone screen mockup showing a barcode/QR scanner interface. "
                "The phone screen displays a scanning frame, and in the background or preview area the brand’s design "
                "from the reference image is partially visible. Minimal clean UI, soft lighting on the phone, "
                f"high-resolution realistic smartphone rendering.{brand_ctx}{art_ctx}"
            )
        return (
            "Using the exact design from the provided reference image of the brand’s uploaded poster/product, "
            "generate a realistic photograph of a professional man (proof runner) holding a smartphone and scanning a barcode/QR code "
            "on the product or poster. The product/poster clearly shows the brand design matching the reference image, "
            "and the phone screen displays the scanner interface. Soft natural lighting, clean commercial environment. "
            f"Focus on the phone screen and the product so both the scanner UI and the brand design are clearly visible. Photorealistic style.{brand_ctx}{art_ctx}"
        )
    if role == "completed":
        if slot == 1:
            return (
                "Using the exact design from the provided reference image of the brand’s uploaded poster, "
                "generate a photorealistic commercial photograph of the completed installation on a clean modern commercial facade in bright "
                "natural daylight. The poster/signage clearly displays the complete brand design matching the reference image. "
                f"4K photorealistic commercial photography.{brand_ctx}{art_ctx}"
            )
        return (
            f"Create a photorealistic executive advertising audit scene showing a modern corporate agency review table with digital "
            f"tablet and audit reports certifying the successful completion and live performance of the campaign for {brand_name}. "
            f"Professional commercial aesthetic, clear natural lighting, 4K resolution.{art_ctx}"
        )
    if role == "daily-audit":
        if slot == 1:
            return (
                "Using the exact design from the provided reference image of the brand’s uploaded poster, "
                "generate a photorealistic wide-angle camera photograph from an elevated fixed smart IoT iBox camera "
                "mounted opposite a large outdoor highway unipole billboard in crisp bright morning daylight (8:30 AM). "
                "The billboard clearly displays the complete brand design matching the reference image with accurate colors "
                f"and layout. Clear blue morning sky, urban Indian avenue traffic below, sharp focus, 4K CCTV/iBox optical clarity.{brand_ctx}{art_ctx}"
            )
        if slot == 2:
            return (
                "Using the exact design from the provided reference image of the brand’s uploaded poster, "
                "generate a photorealistic wide-angle camera photograph from an elevated fixed smart IoT iBox camera "
                "mounted opposite a large outdoor highway unipole billboard at dusk/evening (7:45 PM). "
                "The billboard is brightly and evenly illuminated by overhead LED floodlights against a deep twilight sky, "
                "vividly displaying the exact brand design matching the reference image. Illuminated city traffic below, "
                f"high-contrast nighttime camera clarity.{brand_ctx}{art_ctx}"
            )
        if slot == 3:
            return (
                "Using the exact design from the provided reference image of the brand’s uploaded poster, "
                "generate a photorealistic ground-level street audit photograph taken in bright morning sunlight (10:30 AM) "
                "looking up at a large mounted outdoor unipole billboard displaying the exact brand design matching the reference image. "
                "In the foreground, a certified field ProofRunner inspector wearing a high-visibility safety vest and holding a "
                f"smartphone is logging morning verification. Crisp natural daylight, realistic commercial street photography.{brand_ctx}{art_ctx}"
            )
        return (
            "Using the exact design from the provided reference image of the brand’s uploaded poster, "
            "generate a photorealistic ground-level evening street audit photograph taken at night (8:15 PM) "
            "looking up at a floodlit outdoor unipole billboard vividly displaying the exact brand design matching the reference image "
            "under bright overhead LED spotlights. In the foreground, a field ProofRunner inspector in a reflective safety vest "
            f"holds a glowing smartphone verifying nighttime billboard illumination. Photorealistic 4K photography.{brand_ctx}{art_ctx}"
        )
    return (
        "Using the exact design from the provided reference image of the brand’s uploaded poster, "
        f"generate a photorealistic commercial advertising production scene for {brand_name}. Ultra-realistic 4K photography.{art_ctx}"
    )


# =========================================================
# Standalone Stakeholder Portal Page Routes
# =========================================================

STAKEHOLDER_UI_ROLES = ("printer", "fabricator", "logistics", "installer")
ROLE_TITLES = {
    "printer": "Printer",
    "fabricator": "Fabricator",
    "logistics": "Logistic",
    "installer": "Installer",
}


@app.route("/")
@app.route("/signin")
def page_signin():
    return render_template("signin.html", page_title="Sign In | TAARAA Stakeholders")


@app.route("/register")
@app.route("/register/")
def page_register():
    return render_template("register.html", page_title="Register | TAARAA Stakeholders")


@app.route("/roles")
def page_roles():
    return render_template("roles.html", page_title="Stakeholder Roles | TAARAA Stakeholders")


@app.route("/portal")
@app.route("/portal/")
def page_portal_root():
    return redirect("/roles")


@app.route("/partner-login")
@app.route("/partner-login/")
def page_partner_login_root():
    return redirect("/signin")


@app.route("/portal/<role>")
@app.route("/partner-login/<role>")
def page_stakeholder_portal(role):
    if role == "proof-runner":
        return redirect("/roles")
    safe_role = role if role in STAKEHOLDER_UI_ROLES else "printer"
    initial_screen = request.args.get("screen", "")
    role_title = ROLE_TITLES.get(safe_role, "Stakeholder")
    return render_template(
        "stakeholder_portal.html",
        role=safe_role,
        initial_screen=initial_screen,
        page_title=f"{role_title} Portal | TAARAA Stakeholders",
    )


@app.route("/assets/<path:filename>")
def serve_asset(filename):
    return send_from_directory(ASSETS_DIR, filename)


@app.route("/favicon.ico")
def serve_favicon():
    return send_from_directory(STATIC_DIR, "favicon.ico")


@app.errorhandler(404)
def page_not_found(e):
    return render_template("404.html", page_title="Page Not Found | TAARAA Stakeholders"), 404


# =========================================================
# Supabase Unified JSON Database API Routes (TaaraOS/records)
# =========================================================

@app.route("/api/db", methods=["GET"])
@app.route("/api/db/health", methods=["GET"])
def api_db_health():
    connected, _bucket_info, latency_ms, err = check_bucket_health()
    auth_state = get_supabase_auth_state()
    if connected:
        try:
            overview = get_db_overview()
            return jsonify({
                "connected": True,
                "provider": "supabase",
                "host": SUPABASE_URL.replace("https://", "").replace("http://", ""),
                "database": overview["database"],
                "bucket": SUPABASE_BUCKET,
                "publicUrl": SUPABASE_PUBLIC_BASE,
                "authMode": auth_state.get("mode", "secret"),
                "canWrite": bool(auth_state.get("canWrite")),
                "secretKeyValid": bool(auth_state.get("secretKeyValid")),
                "warning": auth_state.get("warning"),
                "tables": overview["tables"],
                "collections": overview["counts"],
                "rolesSummary": overview.get("rolesSummary") or {},
                "totalRecords": overview["totalRecords"],
                "latencyMs": latency_ms,
                "maskedUri": get_masked_summary(),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })
        except Exception as ov_err:
            err = str(ov_err)
    return jsonify({
        "connected": False,
        "provider": "supabase",
        "host": SUPABASE_URL.replace("https://", "").replace("http://", ""),
        "database": f"Supabase ({SUPABASE_BUCKET})",
        "bucket": SUPABASE_BUCKET,
        "publicUrl": SUPABASE_PUBLIC_BASE,
        "authMode": auth_state.get("mode", "disconnected"),
        "canWrite": False,
        "secretKeyValid": False,
        "warning": auth_state.get("warning"),
        "tables": [],
        "collections": {},
        "rolesSummary": {},
        "totalRecords": 0,
        "latencyMs": latency_ms,
        "error": err,
        "maskedUri": get_masked_summary(),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })


@app.route("/api/db/pipeline", methods=["GET", "POST"])
def api_db_pipeline():
    try:
        if request.method == "GET":
            campaign_id = request.args.get("campaignId", "CMP-004")
            pipelines = load_pipelines(force_refresh=False) or {}
            return jsonify({"success": True, "pipeline": pipelines.get(campaign_id)})

        body = request.get_json(silent=True) or {}
        campaign_id = body.get("campaignId") or "CMP-004"
        doc_to_save = {k: v for k, v in body.items() if k != "_id"}
        doc_to_save["campaignId"] = campaign_id
        doc_to_save["lastUpdated"] = doc_to_save.get("lastUpdated") or datetime.now(timezone.utc).isoformat()
        save_pipeline_doc(campaign_id, doc_to_save)
        return jsonify({"success": True, "id": campaign_id})
    except Exception as err:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(err), "errorType": type(err).__name__}), 500


@app.route("/api/db/proof", methods=["POST"])
def api_db_proof():
    try:
        body = request.get_json(silent=True) or {}
        doc = {k: v for k, v in body.items() if k != "_id"}
        new_id = append_proof(doc)
        return jsonify({"success": True, "id": str(new_id)})
    except Exception as err:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(err), "errorType": type(err).__name__}), 500


@app.route("/api/db/proofs", methods=["GET"])
def api_db_proofs():
    try:
        limit = int(request.args.get("limit", 20))
        proofs = load_proofs(force_refresh=False)[:limit]
        return jsonify({"success": True, "proofs": proofs})
    except Exception as err:
        return jsonify({"success": False, "proofs": [], "error": str(err)}), 500


@app.route("/api/db/campaigns", methods=["GET", "POST"])
@app.route("/api/db/campaign", methods=["POST"])
def api_db_campaigns():
    try:
        if request.method == "GET":
            ws = load_workspace(force_refresh=False)
            return jsonify({"success": True, "campaigns": ws.get("campaigns") or []})

        body = request.get_json(silent=True)
        if isinstance(body, dict) and (isinstance(body.get("campaign"), dict) or body.get("id")):
            camp_obj = body.get("campaign") if isinstance(body.get("campaign"), dict) else body
            res = save_campaign_record(
                camp_obj,
                agency=body.get("agency") if isinstance(body.get("agency"), dict) else None,
                creative_data_url=body.get("creativeDataUrl"),
                creative_file_name=body.get("creativeFileName"),
            )
            return jsonify(res)

        incoming = body if isinstance(body, list) else ([body] if body else [])
        ws = load_workspace(force_refresh=True)
        by_id = {str(c["id"]): c for c in (ws.get("campaigns") or []) if isinstance(c, dict) and c.get("id")}
        for c in incoming:
            if isinstance(c, dict) and c.get("id"):
                clean_c = _sanitize_campaign_dict(c)
                by_id[str(clean_c["id"])] = clean_c
        ws["campaigns"] = list(by_id.values())
        ws["lastUpdated"] = datetime.now(timezone.utc).isoformat()
        save_workspace_payload({"campaigns": ws["campaigns"], "lastUpdated": ws["lastUpdated"]})
        return jsonify({"success": True, "count": len(incoming)})
    except Exception as err:
        return jsonify({"success": False, "error": str(err)}), 500


@app.route("/api/db/workflow-event", methods=["POST"])
@app.route("/api/db/event", methods=["POST"])
def api_db_workflow_event():
    try:
        body = request.get_json(silent=True) or {}
        doc = {k: v for k, v in body.items() if k != "_id"}
        new_id = append_workflow_event(doc)
        return jsonify({"success": True, "id": str(new_id)})
    except Exception as err:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(err), "errorType": type(err).__name__}), 500


@app.route("/api/db/workflow-events", methods=["GET"])
@app.route("/api/db/events", methods=["GET"])
def api_db_workflow_events():
    try:
        limit = int(request.args.get("limit", 50))
        events = load_workflow_events(force_refresh=False)[:limit]
        return jsonify({"success": True, "events": events})
    except Exception as err:
        return jsonify({"success": False, "events": [], "error": str(err)}), 500


@app.route("/api/db/config", methods=["POST"])
def api_db_config():
    return jsonify({
        "success": True,
        "provider": "supabase",
        "database": f"Supabase ({SUPABASE_BUCKET})",
        "bucket": SUPABASE_BUCKET,
    })


@app.route("/api/db/workspace", methods=["POST"])
def api_db_workspace():
    try:
        body = request.get_json(silent=True) or {}
        ws, counts = save_workspace_payload(body)
        if "cart" in body:
            update_app_state_kv({"cart": body.get("cart") or {}, "workspace_meta": {"lastUpdated": ws["lastUpdated"]}})
        return jsonify({"success": True, "counts": counts, "lastUpdated": ws["lastUpdated"]})
    except Exception as err:
        return jsonify({"success": False, "error": str(err)}), 500


@app.route("/api/db/stakeholder/<role>", methods=["GET", "POST"])
def api_db_stakeholder(role):
    safe_role = normalize_role(role)
    if not safe_role:
        return jsonify({"success": False, "error": "Invalid stakeholder role"}), 400
    try:
        if request.method == "GET":
            sdoc = load_stakeholder(safe_role, force_refresh=False) or {}
            return jsonify({
                "success": True,
                "role": safe_role,
                "profile": sdoc.get("profile"),
                "jobs": sdoc.get("jobs"),
            })
        body = request.get_json(silent=True) or {}
        save_stakeholder(safe_role, body)
        return jsonify({"success": True, "role": safe_role})
    except Exception as err:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(err), "errorType": type(err).__name__}), 500


@app.route("/api/db/board-signals", methods=["GET", "POST"])
def api_db_board_signals():
    try:
        if request.method == "GET":
            sigs = load_board_signals(force_refresh=False)
            return jsonify({"success": True, "signals": sigs.get("all") or {}, "byRole": sigs.get("byRole") or {}})

        body = request.get_json(silent=True) or {}
        role = body.get("role")
        payload = body.get("payload")
        all_signals = body.get("allSignals")
        save_board_signals(role, payload, all_signals)
        try:
            append_workflow_event({
                "eventType": "BOARD_SIGNAL_PUSHED",
                "role": role or "all",
                "details": {"role": role or "all"},
            })
        except Exception:
            pass
        return jsonify({"success": True})
    except Exception as err:
        return jsonify({"success": False, "error": str(err)}), 500


@app.route("/api/db/kv/<key>", methods=["GET"])
def api_db_kv_get(key):
    try:
        app_state = load_app_state(force_refresh=False) or {}
        return jsonify({"success": True, "key": key, "value": app_state.get(key)})
    except Exception as err:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(err), "errorType": type(err).__name__}), 500


@app.route("/api/db/kv", methods=["POST"])
def api_db_kv_set():
    try:
        body = request.get_json(silent=True) or {}
        if isinstance(body.get("items"), dict):
            update_app_state_kv(body["items"])
            return jsonify({"success": True, "count": len(body["items"])})
        key = (body.get("key") or "").strip()
        if not key:
            return jsonify({"success": False, "error": "key required"}), 400
        update_app_state_kv({key: body.get("value")})
        return jsonify({"success": True, "key": key})
    except Exception as err:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(err), "errorType": type(err).__name__}), 500


def _revalidate_hot_paths(extra_paths: list[str] | None = None) -> tuple[bool, int]:
    """Revalidate hot TAARAA OS Main files in parallel via ETag If-None-Match (0 bytes when unchanged)."""
    before = _get_sync_version()
    paths = list(_HOT_WATCH_PATHS)
    for ep in (extra_paths or []):
        if ep and ep not in paths:
            paths.append(ep)
    spec = {p: (p, {}) for p in paths}
    try:
        _parallel_read_json(spec, force_refresh=True)
    except Exception:
        pass
    after = _get_sync_version()
    return (after != before), after


def _supabase_watcher_loop():
    while True:
        try:
            time.sleep(1.8)
            with _SYNC_LOCK:
                has_subs = bool(_SSE_SUBSCRIBERS)
            if not has_subs:
                continue
            _revalidate_hot_paths()
        except Exception:
            time.sleep(2.5)


def _ensure_watcher_started():
    global _WATCHER_STARTED
    if _IS_SERVERLESS or _WATCHER_STARTED:
        return
    with _SYNC_LOCK:
        if _WATCHER_STARTED:
            return
        _WATCHER_STARTED = True
        threading.Thread(target=_supabase_watcher_loop, daemon=True, name="taaraa-supabase-watcher").start()


def load_fast_db_state(role: str = "", campaign_id: str = "CMP-004", since_version: int = 0) -> dict:
    """Ultra-fast delta sync reading only hot TAARAA OS Main + active role records via ETag 304 caching."""
    safe_role = normalize_role(role) if role else ""
    extra = [f"records/stakeholders/{safe_role}.json", f"json_db/stakeholders/{safe_role}/signal.json"] if safe_role else []
    changed, current_ver = _revalidate_hot_paths(extra_paths=extra)
    if since_version and since_version == current_ver and not changed:
        return {
            "success": True,
            "changed": False,
            "version": current_ver,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    # Fetch remaining collections in parallel (hot files already warm in _JSON_CACHE!)
    with ThreadPoolExecutor(max_workers=6) as ex:
        f_ws = ex.submit(load_workspace, False)
        f_app = ex.submit(load_app_state, False)
        f_sigs = ex.submit(load_board_signals, False)
        f_ibox = ex.submit(load_ibox_feeds, False)
        f_pipes = ex.submit(load_pipelines, False)
        f_role = ex.submit(load_stakeholder, safe_role, False) if safe_role else None

        ws = f_ws.result()
        app_state = f_app.result()
        board_sigs = f_sigs.result()
        ibox_feeds = f_ibox.result()
        pipelines = f_pipes.result()
        sdoc = f_role.result() if f_role else {}

    st_profiles = {}
    st_jobs = {}
    if safe_role and isinstance(sdoc, dict):
        if isinstance(sdoc.get("profile"), dict) and sdoc["profile"]:
            st_profiles[safe_role] = sdoc["profile"]
        if isinstance(sdoc.get("jobs"), dict) and sdoc["jobs"]:
            st_jobs[safe_role] = sdoc["jobs"]

    data_models = build_supabase_data_models(ws, app_state=app_state, ibox_feeds=ibox_feeds)
    ws["campaigns"] = data_models["campaigns"]
    ws["assets"] = data_models["assets"]
    ws["brands"] = data_models["brands"]
    ws["partners"] = data_models["partners"]
    ws["orders"] = data_models["orders"]

    has_workspace = bool(
        ws.get("agency")
        or ws.get("brands")
        or ws.get("campaigns")
        or ws.get("partners")
        or ws.get("assets")
        or ws.get("orders")
    )
    return {
        "success": True,
        "changed": True,
        "version": current_ver,
        "hasWorkspace": has_workspace,
        "workspace": ws if has_workspace else {},
        "dataModels": data_models,
        "pipeline": pipelines.get(campaign_id),
        "stakeholderProfiles": st_profiles,
        "stakeholderJobs": st_jobs,
        "boardSignals": {
            "all": board_sigs.get("all") or {},
            "byRole": board_sigs.get("byRole") or {},
        },
        "iboxFeeds": ibox_feeds,
        "appState": {
            "boardWorkflow": app_state.get("boardWorkflow") or {},
            "brandCreativesMap": app_state.get("brandCreativesMap") or {},
        },
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def ingest_main_os_push(body: dict) -> dict:
    """Direct high-speed ingest endpoint for pushes from TAARAA OS Main Software."""
    payload = body if isinstance(body, dict) else {}
    now_iso = datetime.now(timezone.utc).isoformat()
    summary: dict = {"ingestedAt": now_iso}
    with _LOCK:
        # Clear stale hot cache so merge starts from fresh state
        invalidate_supabase_cache(list(_HOT_WATCH_PATHS), reason="main_push_start")

        # 1. Single campaign push (with optional brand creative)
        if isinstance(payload.get("campaign"), dict) or (payload.get("id") and payload.get("name")):
            camp_obj = payload.get("campaign") if isinstance(payload.get("campaign"), dict) else payload
            res = save_campaign_record(
                camp_obj,
                agency=payload.get("agency") if isinstance(payload.get("agency"), dict) else None,
                creative_data_url=payload.get("creativeDataUrl"),
                creative_file_name=payload.get("creativeFileName"),
            )
            summary["campaign"] = res

        # 2. Full or partial workspace / campaigns list push
        if isinstance(payload.get("workspace"), dict) or isinstance(payload.get("campaigns"), list):
            ws_in = dict(payload.get("workspace") or {})
            if isinstance(payload.get("campaigns"), list):
                ws_in["campaigns"] = payload["campaigns"]
            if isinstance(payload.get("agency"), dict):
                ws_in["agency"] = payload["agency"]
            ws_out, counts = save_workspace_payload(ws_in)
            summary["workspaceCounts"] = counts
            summary["campaignsTotal"] = len(ws_out.get("campaigns") or [])

        # 3. Board workflow / creatives / signals / pipeline updates
        kv_updates = {}
        if isinstance(payload.get("boardWorkflow"), dict):
            kv_updates["boardWorkflow"] = payload["boardWorkflow"]
        if isinstance(payload.get("brandCreativesMap"), dict):
            kv_updates["brandCreativesMap"] = payload["brandCreativesMap"]
        if isinstance(payload.get("appState"), dict):
            kv_updates.update(payload["appState"])
        if kv_updates:
            update_app_state_kv(kv_updates)
            summary["appStateUpdated"] = list(kv_updates.keys())

        if isinstance(payload.get("boardSignals"), dict):
            bs = payload["boardSignals"]
            save_board_signals(bs.get("role") or "all", bs.get("payload"), bs.get("allSignals") or bs.get("all"))
            summary["boardSignalsUpdated"] = True

        if isinstance(payload.get("pipeline"), dict) and payload["pipeline"].get("campaignId"):
            save_pipeline_doc(payload["pipeline"]["campaignId"], payload["pipeline"])
            summary["pipelineUpdated"] = payload["pipeline"]["campaignId"]

        ver = _bump_sync_version("main_os_push", {"summary": list(summary.keys())})
        summary["version"] = ver
        summary["success"] = True
        return summary


@app.route("/api/db/state", methods=["GET"])
def api_db_state():
    try:
        campaign_id = request.args.get("campaignId", "CMP-004")
        result = load_full_db_state(campaign_id)
        result["version"] = _get_sync_version()
        return jsonify(result)
    except Exception as err:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(err), "errorType": type(err).__name__}), 500


@app.route("/api/db/models", methods=["GET"])
def api_db_models():
    """Fetch all structured real data models (Campaigns, Assets, Brands, Partners, Agency, Orders) directly from Supabase."""
    try:
        force = request.args.get("refresh") == "1"
        with ThreadPoolExecutor(max_workers=3) as ex:
            f_ws = ex.submit(load_workspace, force)
            f_app = ex.submit(load_app_state, force)
            f_ibox = ex.submit(load_ibox_feeds, force)
            ws = f_ws.result() or {}
            app_state = f_app.result() or {}
            ibox_feeds = f_ibox.result() or {}
        models = build_supabase_data_models(ws, app_state=app_state, ibox_feeds=ibox_feeds)
        return jsonify({
            "success": True,
            "provider": "supabase",
            "bucket": SUPABASE_BUCKET,
            "version": _get_sync_version(),
            "models": models,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
    except Exception as err:
        return jsonify({"success": False, "error": str(err)}), 500


@app.route("/api/db/fast-state", methods=["GET"])
def api_db_fast_state():
    try:
        role = (request.args.get("role") or "").strip()
        campaign_id = request.args.get("campaignId", "CMP-004")
        try:
            since = int(request.args.get("since") or 0)
        except Exception:
            since = 0
        return jsonify(load_fast_db_state(role=role, campaign_id=campaign_id, since_version=since))
    except Exception as err:
        return jsonify({"success": False, "error": str(err)}), 500


@app.route("/api/ingest/main-push", methods=["POST"])
@app.route("/api/sync/push", methods=["POST"])
def api_ingest_main_push():
    try:
        body = request.get_json(silent=True) or {}
        return jsonify(ingest_main_os_push(body))
    except Exception as err:
        return jsonify({"success": False, "error": str(err)}), 500


@app.route("/api/db/invalidate", methods=["GET", "POST"])
def api_db_invalidate():
    try:
        body = request.get_json(silent=True) or {}
        paths = body.get("paths") if isinstance(body.get("paths"), list) else None
        ver = invalidate_supabase_cache(paths=paths, reason="external_invalidate")
        _revalidate_hot_paths()
        return jsonify({"success": True, "version": ver})
    except Exception as err:
        return jsonify({"success": False, "error": str(err)}), 500


@app.route("/api/db/stream", methods=["GET"])
def api_db_stream():
    if _IS_SERVERLESS:
        init_payload = json.dumps({"version": _get_sync_version(), "mode": "poll"})
        return Response(f"event: sync\ndata: {init_payload}\n\n", mimetype="text/event-stream")

    _ensure_watcher_started()
    q: queue.Queue = queue.Queue(maxsize=32)
    with _SYNC_LOCK:
        _SSE_SUBSCRIBERS.add(q)

    def _gen():
        try:
            init_data = json.dumps({"version": _get_sync_version(), "reason": "connected", "ts": datetime.now(timezone.utc).isoformat()})
            yield f"event: sync\ndata: {init_data}\n\n"
            while True:
                try:
                    evt = q.get(timeout=15)
                    yield f"event: sync\ndata: {json.dumps(evt)}\n\n"
                except queue.Empty:
                    yield ": keepalive\n\n"
        finally:
            with _SYNC_LOCK:
                _SSE_SUBSCRIBERS.discard(q)

    return Response(
        stream_with_context(_gen()),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.route("/api/db/sync-all", methods=["POST"])
def api_db_sync_all():
    try:
        body = request.get_json(silent=True) or {}
        result = sync_all_state(body)
        return jsonify({
            "success": True,
            "synced": result.get("counts") or {},
            "boardWorkflowCount": result.get("boardWorkflowCount", 0),
            "campaignsCount": result.get("campaignsCount", 0),
        })
    except Exception as err:
        return jsonify({"success": False, "error": str(err)}), 500


@app.route("/api/db/overview", methods=["GET"])
def api_db_overview():
    try:
        overview = get_db_overview()
        return jsonify({"success": True, **overview})
    except Exception as err:
        return jsonify({"success": False, "error": str(err)}), 500


@app.route("/api/auth/register", methods=["POST"])
def api_auth_register():
    body = request.get_json(silent=True) or {}
    email = (body.get("email") or "").strip().lower()
    password = str(body.get("password") or "")
    role = normalize_role(body.get("role") or "printer") or "printer"
    label = (body.get("label") or ROLE_TITLES.get(role) or role.title()).strip()
    profile_obj = body.get("profile") if isinstance(body.get("profile"), dict) else {}
    if not email or len(password) < 4:
        return jsonify({"success": False, "error": "Valid email and password (min 4 chars) are required"}), 400
    user, persisted, err_msg = register_stakeholder_user(email, password, role, label, profile_obj)
    return jsonify({
        "success": True,
        "user": user,
        "profile": profile_obj,
        "persistedToSupabase": persisted,
        **({"supabaseWarning": err_msg} if err_msg else {}),
    })


@app.route("/api/auth/signin", methods=["POST"])
def api_auth_signin():
    body = request.get_json(silent=True) or {}
    email = (body.get("email") or "").strip().lower()
    password = str(body.get("password") or "")
    if not email or not password:
        return jsonify({"success": False, "error": "Email and password are required"}), 400
    user = authenticate_stakeholder_user(email, password)
    if not user:
        return jsonify({"success": False, "error": "Invalid email or password. Please check your credentials and try again."}), 401
    role = normalize_role(user.get("role") or "printer") or "printer"
    profile_data = None
    try:
        sdoc = load_stakeholder(role, force_refresh=False)
        profile_data = sdoc.get("profile")
    except Exception:
        pass
    try:
        append_workflow_event({
            "eventType": "USER_SIGNED_IN",
            "role": role,
            "details": {"email": user.get("email"), "target": user.get("target")},
        })
    except Exception:
        pass
    return jsonify({"success": True, "user": user, "profile": profile_data})


@app.route("/api/auth/signout", methods=["POST"])
def api_auth_signout():
    body = request.get_json(silent=True) or {}
    role = normalize_role(body.get("role") or "") or None
    try:
        append_workflow_event({
            "eventType": "USER_SIGNED_OUT",
            "role": role,
            "details": {"email": (body.get("email") or "").strip().lower()},
        })
    except Exception:
        pass
    return jsonify({"success": True})


@app.route("/api/db/stakeholder-users", methods=["GET"])
def api_db_stakeholder_users():
    try:
        users = [_sanitize_user_record(u) for u in load_stakeholder_users(force_refresh=False)]
        return jsonify({"success": True, "count": len(users), "users": users})
    except Exception as err:
        return jsonify({"success": False, "count": 0, "users": [], "error": str(err)}), 500


@app.route("/api/db/wallet-transactions", methods=["GET", "POST"])
def api_db_wallet_transactions():
    try:
        if request.method == "GET":
            role = normalize_role(request.args.get("role") or "")
            limit = int(request.args.get("limit", 50))
            rows = load_wallet_transactions(force_refresh=False)
            if role:
                rows = [r for r in rows if normalize_role(r.get("role") or "") == role]
            return jsonify({"success": True, "transactions": rows[:limit]})
        body = request.get_json(silent=True) or {}
        tx = record_wallet_transaction(
            role=body.get("role") or "printer",
            tx_type=body.get("type") or "credit",
            amount=float(body.get("amount") or 0),
            note=body.get("note") or "",
            job_code=body.get("jobCode") or "",
            balance_after=body.get("balanceAfter"),
        )
        return jsonify({"success": True, "transaction": tx})
    except Exception as err:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(err), "errorType": type(err).__name__}), 500


@app.route("/api/db/issue-reports", methods=["GET", "POST"])
def api_db_issue_reports():
    try:
        if request.method == "GET":
            role = normalize_role(request.args.get("role") or "")
            limit = int(request.args.get("limit", 50))
            rows = load_issue_reports(force_refresh=False)
            if role:
                rows = [r for r in rows if normalize_role(r.get("role") or "") == role]
            return jsonify({"success": True, "issues": rows[:limit]})
        body = request.get_json(silent=True) or {}
        issue = record_issue_report(body.get("role") or "proof-runner", body)
        return jsonify({"success": True, "issue": issue})
    except Exception as err:
        return jsonify({"success": False, "error": str(err)}), 500


@app.route("/api/interconnect/matrix", methods=["GET"])
def api_interconnect_matrix():
    try:
        limit_events = int(request.args.get("limitEvents", 25))
        return jsonify(build_interconnect_matrix(limit_events=limit_events))
    except Exception as err:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(err), "errorType": type(err).__name__}), 500


@app.route("/api/interconnect/campaign/<campaign_id>", methods=["GET"])
def api_interconnect_campaign(campaign_id):
    try:
        matrix = build_interconnect_matrix(limit_events=15)
        match = next((c for c in matrix.get("campaigns") or [] if c.get("campaignId") == campaign_id), None)
        if not match:
            return jsonify({"success": False, "error": "Campaign not found"}), 404
        return jsonify({"success": True, "campaign": match, "sequence": matrix.get("sequence")})
    except Exception as err:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(err), "errorType": type(err).__name__}), 500


@app.route("/api/interconnect/complete-step", methods=["POST"])
def api_interconnect_complete_step():
    try:
        body = request.get_json(silent=True) or {}
        role = body.get("role") or ""
        campaign_id = body.get("campaignId") or ""
        res = complete_module_step_interconnect(campaign_id, role, body)
        return jsonify(res)
    except ValueError as verr:
        return jsonify({"success": False, "error": str(verr)}), 400
    except Exception as err:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(err), "errorType": type(err).__name__}), 500


@app.route("/api/interconnect/handoff", methods=["POST"])
def api_interconnect_handoff():
    try:
        body = request.get_json(silent=True) or {}
        res = dispatch_module_handoff(
            campaign_id=body.get("campaignId") or "",
            from_role=body.get("fromRole") or body.get("role") or "",
            to_role=body.get("toRole") or "",
            details=body,
        )
        return jsonify(res)
    except ValueError as verr:
        return jsonify({"success": False, "error": str(verr)}), 400
    except Exception as err:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(err), "errorType": type(err).__name__}), 500


def approve_stakeholder_job_in_supabase(campaign_id: str, role: str, details: dict | None = None) -> dict:
    """Persist stakeholder job approval back to Supabase board_workflow, workspace, campaigns & stakeholder records."""
    safe_role = normalize_role(role)
    if not safe_role:
        raise ValueError("Invalid stakeholder role")
    det = details if isinstance(details, dict) else {}
    cid = (campaign_id or det.get("campaignId") or "").strip()
    if not cid:
        raise ValueError("campaignId is required")
    now_iso = datetime.now(timezone.utc).isoformat()
    approved_by = (det.get("approvedBy") or det.get("businessName") or safe_role.title()).strip()
    job_id = (det.get("jobId") or f"exchange-{cid}").strip()
    job_code = (det.get("jobCode") or f"JOB-{cid}").strip()

    with _LOCK:
        ws = load_workspace(force_refresh=True)
        app_state = load_app_state(force_refresh=True)
        bw_map = dict(app_state.get("boardWorkflow") or {})
        camps = list(ws.get("campaigns") or [])
        matched = next((c for c in camps if isinstance(c, dict) and str(c.get("id")) == cid), None)
        if matched:
            bw_map = ensure_workflow_entries_for_campaigns(bw_map, [matched], ws.get("agency"))
        entry = dict(bw_map.get(cid) or {"campaignId": cid, "jobCode": job_code, "steps": _build_empty_board_steps()})
        steps = dict(entry.get("steps") or _build_empty_board_steps())
        st = dict(steps.get(safe_role) or {})
        cur_status = str(st.get("status") or "pending").lower()
        if cur_status not in ("completed", "dispatched"):
            st["status"] = "accepted"
        st["approved"] = True
        st["approvedBy"] = approved_by
        st["approvedAt"] = now_iso
        steps[safe_role] = st
        approvals = dict(entry.get("stakeholderApprovals") if isinstance(entry.get("stakeholderApprovals"), dict) else {})
        approvals[safe_role] = {"approved": True, "approvedBy": approved_by, "approvedAt": now_iso, "jobId": job_id}
        entry["steps"] = steps
        entry["stakeholderApprovals"] = approvals
        entry["updatedAt"] = now_iso
        bw_map[cid] = entry
        app_state["boardWorkflow"] = bw_map

        # Mirror approval onto matching campaign in workspace & campaigns.json
        for idx, c in enumerate(camps):
            if isinstance(c, dict) and str(c.get("id")) == cid:
                c_approvals = dict(c.get("stakeholderApprovals") if isinstance(c.get("stakeholderApprovals"), dict) else {})
                c_approvals[safe_role] = {"approved": True, "approvedBy": approved_by, "approvedAt": now_iso}
                camps[idx] = {**c, "stakeholderApprovals": c_approvals, "updatedAt": now_iso}
                break
        ws["campaigns"] = camps
        ws["lastUpdated"] = now_iso

        # Persist acceptedAgencyJobIds on the stakeholder record
        sdoc = load_stakeholder(safe_role, force_refresh=True)
        s_jobs = dict(sdoc.get("jobs") if isinstance(sdoc.get("jobs"), dict) else {})
        accepted_map = dict(s_jobs.get("acceptedAgencyJobIds") if isinstance(s_jobs.get("acceptedAgencyJobIds"), dict) else {})
        accepted_map[job_id] = True
        s_jobs["acceptedAgencyJobIds"] = accepted_map
        sdoc["role"] = safe_role
        sdoc["jobs"] = s_jobs
        sdoc["updatedAt"] = now_iso

        _parallel_write_json([
            ("json_db/board_workflow.json", bw_map),
            ("records/app_state.json", app_state),
            ("json_db/app_state.json", app_state),
            ("records/workspace.json", ws),
            ("json_db/workspace.json", ws),
            ("json_db/campaigns.json", camps),
            (f"records/stakeholders/{safe_role}.json", sdoc),
            (f"json_db/stakeholders/{safe_role}/jobs.json", s_jobs),
        ])
        try:
            append_workflow_event({
                "eventType": "STAKEHOLDER_JOB_APPROVED",
                "role": safe_role,
                "campaignId": cid,
                "jobCode": job_code,
                "brand": entry.get("brandName") or "",
                "details": {"approvedBy": approved_by, "jobId": job_id, "campaignName": entry.get("campaignName") or cid},
            })
        except Exception:
            pass
        return {
            "success": True,
            "campaignId": cid,
            "role": safe_role,
            "jobId": job_id,
            "approvedAt": now_iso,
            "boardWorkflowEntry": entry,
        }


@app.route("/api/interconnect/approve-job", methods=["POST"])
def api_interconnect_approve_job():
    try:
        body = request.get_json(silent=True) or {}
        res = approve_stakeholder_job_in_supabase(
            campaign_id=body.get("campaignId") or "",
            role=body.get("role") or "",
            details=body,
        )
        return jsonify(res)
    except ValueError as verr:
        return jsonify({"success": False, "error": str(verr)}), 400
    except Exception as err:
        return jsonify({"success": False, "error": str(err)}), 500


# =========================================================
# OpenAI, Image Proxy & Supabase Storage Endpoints
# =========================================================

@app.route("/api/config/public", methods=["GET"])
def api_config_public():
    return jsonify({
        "supabaseUrl": SUPABASE_URL,
        "supabasePublishableKey": SUPABASE_PUBLISHABLE_KEY,
        "supabaseJwksUrl": SUPABASE_JWKS_URL,
        "supabaseBucket": SUPABASE_BUCKET,
        "supabasePublicUrl": SUPABASE_PUBLIC_BASE,
        "database": f"Supabase ({SUPABASE_BUCKET})",
        "boardSiteUrl": BOARD_SITE_URL,
        "openaiConfigured": bool(OPENAI_API_KEY),
    })


IMAGE_MODELS = ["gpt-image-2", "gpt-image-2.6-sunburst", "gpt-image-1.5", "gpt-image-1-mini"]


def _load_reference_image_bytes(ref_str: str):
    """Resolve a brand reference image (data URL, /assets/*, or http(s) URL) to (filename, bytes, mime)."""
    if not ref_str or not isinstance(ref_str, str):
        return None
    ref = ref_str.strip()
    if not ref or ref.startswith("data:image/svg+xml") or ref.lower().endswith(".svg"):
        return None

    if ref.startswith("data:image/"):
        match = re.match(r"^data:(image/(?:png|jpeg|jpg|webp));base64,(.+)$", ref, re.IGNORECASE | re.DOTALL)
        if not match:
            return None
        mime = match.group(1).lower()
        if mime == "image/jpg":
            mime = "image/jpeg"
        ext = "jpg" if mime == "image/jpeg" else mime.split("/")[1]
        try:
            raw = base64.b64decode(match.group(2))
            return (f"reference.{ext}", raw, mime)
        except Exception:
            return None

    if ref.startswith("/assets/") or ref.startswith("/media/"):
        is_media = ref.startswith("/media/")
        rel = ref[len("/media/" if is_media else "/assets/"):].lstrip("/\\")
        base_root = os.path.realpath(MEDIA_DIR if is_media else ASSETS_DIR)
        full_path = os.path.realpath(os.path.join(base_root, rel))
        if not full_path.startswith(base_root + os.sep) or not os.path.isfile(full_path):
            return None
        ext = os.path.splitext(full_path)[1].lower()
        mime_map = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}
        mime = mime_map.get(ext)
        if not mime:
            return None
        try:
            with open(full_path, "rb") as f:
                return (os.path.basename(full_path), f.read(), mime)
        except Exception:
            return None

    parsed = urlparse(ref)
    if parsed.scheme in ("http", "https"):
        try:
            resp = requests.get(ref, timeout=10)
            if not resp.ok:
                return None
            ct = (resp.headers.get("Content-Type") or "").split(";")[0].strip().lower()
            if not ct.startswith("image/") or "svg" in ct:
                return None
            if ct == "image/jpg":
                ct = "image/jpeg"
            ext = "jpg" if ct == "image/jpeg" else ct.split("/")[1]
            return (f"reference.{ext}", resp.content, ct)
        except Exception:
            return None

    return None


def _parse_openai_error(resp):
    try:
        err = (resp.json() or {}).get("error") or {}
        code = err.get("code") or err.get("type") or f"http_{resp.status_code}"
        msg = err.get("message") or f"OpenAI HTTP {resp.status_code}"
        return code, msg
    except Exception:
        return f"http_{resp.status_code}", f"OpenAI HTTP {resp.status_code}"


@app.route("/api/openai/status", methods=["GET"])
def api_openai_status():
    key = OPENAI_API_KEY or ""
    masked = f"{key[:10]}...{key[-6:]}" if len(key) > 16 else ("configured" if key else "")
    payload = {
        "configured": bool(key),
        "maskedKey": masked,
        "models": IMAGE_MODELS,
    }
    if request.args.get("probe") == "1" and key:
        try:
            resp = requests.get(
                "https://api.openai.com/v1/models",
                headers={"Authorization": f"Bearer {key}"},
                timeout=12,
            )
            payload["probeStatus"] = resp.status_code
            payload["modelsAvailable"] = resp.ok
            if resp.ok:
                available = {m.get("id") for m in resp.json().get("data", []) if m.get("id")}
                payload["enabledImageModels"] = [m for m in IMAGE_MODELS if m in available]
            else:
                code, msg = _parse_openai_error(resp)
                payload["errorCode"] = code
                payload["error"] = msg
        except Exception as err:
            payload["modelsAvailable"] = False
            payload["error"] = str(err)
    return jsonify(payload)


@app.route("/api/openai/generate-image", methods=["POST"])
def api_openai_generate_image():
    body = request.get_json(silent=True) or {}
    role = body.get("role", "printer")
    slot = int(body.get("slot", 1) or 1)
    try:
        day_num = max(1, int(body.get("day") or 1))
    except Exception:
        day_num = 1
    campaign_id = (body.get("campaignId") or "").strip()
    campaign_name = (body.get("campaignName") or "").strip()
    brand_name = body.get("brandName", "RAMRAJ COTTON")
    prompt = (body.get("prompt") or "").strip() or build_role_prompt(role, slot, brand_name)
    reference_image = body.get("referenceImage") or ""
    quality = (body.get("quality") or "medium").strip() or "medium"
    size = body.get("size", "1536x1024")

    if not OPENAI_API_KEY:
        return jsonify({
            "success": False,
            "error": "OPENAI_API_KEY not configured",
            "errorCode": "missing_api_key",
            "provider": "openai",
            "prompt": prompt,
        })

    ref_img = _load_reference_image_bytes(reference_image)
    if ref_img is None and (campaign_id or brand_name or campaign_name):
        resolved_ref_url = resolve_campaign_creative_url(
            campaign_id=campaign_id,
            brand_name=brand_name,
            campaign_name=campaign_name,
        )
        if resolved_ref_url:
            reference_image = resolved_ref_url
            ref_img = _load_reference_image_bytes(resolved_ref_url)

    def _openai_output_key() -> str:
        ts_ms = int(time.time() * 1000)
        if role == "daily-audit" and campaign_id:
            safe_cid = re.sub(r"[^a-zA-Z0-9._-]", "_", campaign_id) or "campaign"
            return f"campaigns/{safe_cid}/daily_audit/day{day_num:02d}_slot{slot}_{ts_ms}.png"
        return f"openai/{role}_slot{slot}_{ts_ms}.png"

    last_error_code = None
    last_error_msg = None
    last_status = 500

    # Tier 1: Reference Image-to-Image Edit so the generated photo matches the brand's exact poster/product
    if ref_img is not None:
        filename, raw_bytes, mime_type = ref_img
        for model in IMAGE_MODELS:
            try:
                resp = requests.post(
                    "https://api.openai.com/v1/images/edits",
                    headers={"Authorization": f"Bearer {OPENAI_API_KEY}"},
                    data={
                        "model": model,
                        "prompt": prompt[:3900],
                        "size": size,
                        "quality": quality,
                    },
                    files={"image[]": (filename, raw_bytes, mime_type)},
                    timeout=140,
                )
                if resp.ok:
                    data = resp.json()
                    item = (data.get("data") or [{}])[0]
                    if item.get("b64_json"):
                        supabase_url = None
                        uploaded_key = ""
                        try:
                            raw_png = base64.b64decode(item["b64_json"])
                            ok_sb, uploaded_url, obj_key, _err = upload_image_bytes(
                                raw_png,
                                _openai_output_key(),
                                "image/png",
                            )
                            if ok_sb:
                                supabase_url = uploaded_url
                                uploaded_key = obj_key or ""
                        except Exception:
                            pass
                        return jsonify({
                            "success": True,
                            "imageUrl": f"data:image/png;base64,{item['b64_json']}",
                            "supabaseUrl": supabase_url,
                            "objectKey": uploaded_key,
                            "resolvedReferenceUrl": reference_image if isinstance(reference_image, str) and not reference_image.startswith("data:") else "",
                            "prompt": prompt,
                            "provider": f"openai-{model}-edit",
                            "model": model,
                            "usedReferenceImage": True,
                        })
                    if item.get("url"):
                        return jsonify({
                            "success": True,
                            "imageUrl": item["url"],
                            "prompt": prompt,
                            "provider": f"openai-{model}-edit",
                            "model": model,
                            "usedReferenceImage": True,
                        })
                last_status = resp.status_code
                last_error_code, last_error_msg = _parse_openai_error(resp)
                if resp.status_code in (401, 429) or last_error_code in (
                    "credit_balance_exhausted",
                    "insufficient_quota",
                    "invalid_api_key",
                ):
                    return jsonify({
                        "success": False,
                        "error": last_error_msg,
                        "errorCode": last_error_code,
                        "httpStatus": last_status,
                        "provider": "openai",
                        "prompt": prompt,
                    })
            except Exception as err:
                last_error_code = "request_exception"
                last_error_msg = str(err)

    # Tier 2: Text-to-Image Generation using gpt-image-2 / gpt-image-2.6-sunburst / gpt-image-1.5
    for model in IMAGE_MODELS:
        try:
            resp = requests.post(
                "https://api.openai.com/v1/images/generations",
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {OPENAI_API_KEY}",
                },
                json={
                    "model": model,
                    "prompt": prompt[:3900],
                    "n": 1,
                    "size": size,
                    "quality": quality,
                },
                timeout=140,
            )
            if resp.ok:
                data = resp.json()
                item = (data.get("data") or [{}])[0]
                if item.get("b64_json"):
                    supabase_url = None
                    uploaded_key = ""
                    try:
                        raw_png = base64.b64decode(item["b64_json"])
                        ok_sb, uploaded_url, obj_key, _err = upload_image_bytes(
                            raw_png,
                            _openai_output_key(),
                            "image/png",
                        )
                        if ok_sb:
                            supabase_url = uploaded_url
                            uploaded_key = obj_key or ""
                    except Exception:
                        pass
                    return jsonify({
                        "success": True,
                        "imageUrl": f"data:image/png;base64,{item['b64_json']}",
                        "supabaseUrl": supabase_url,
                        "objectKey": uploaded_key,
                        "prompt": prompt,
                        "provider": f"openai-{model}",
                        "model": model,
                        "usedReferenceImage": False,
                    })
                if item.get("url"):
                    return jsonify({
                        "success": True,
                        "imageUrl": item["url"],
                        "prompt": prompt,
                        "provider": f"openai-{model}",
                        "model": model,
                        "usedReferenceImage": False,
                    })
            last_status = resp.status_code
            last_error_code, last_error_msg = _parse_openai_error(resp)
            if resp.status_code in (401, 429) or last_error_code in (
                "credit_balance_exhausted",
                "insufficient_quota",
                "invalid_api_key",
            ):
                return jsonify({
                    "success": False,
                    "error": last_error_msg,
                    "errorCode": last_error_code,
                    "httpStatus": last_status,
                    "provider": "openai",
                    "prompt": prompt,
                })
        except Exception as err:
            last_error_code = "request_exception"
            last_error_msg = str(err)

    return jsonify({
        "success": False,
        "error": last_error_msg or "OpenAI image generation failed",
        "errorCode": last_error_code or "generation_failed",
        "httpStatus": last_status,
        "provider": "openai",
        "prompt": prompt,
    })


@app.route("/api/openai/vision", methods=["POST"])
def api_openai_vision():
    body = request.get_json(silent=True) or {}
    image_url = (body.get("imageUrl") or "").strip()
    if not image_url:
        return jsonify({"success": False, "description": ""})

    if image_url.startswith("data:image/svg+xml") or image_url.endswith(".svg"):
        desc = (
            "RAMRAJ COTTON festive commercial advertisement: prominent golden 'RAMRAJ COTTON' brand typography "
            "logo at the top, traditional South Indian festive menswear featuring pristine white silk dhoti with "
            "an ornate golden zari border (veshti) paired with a matching crisp silk kurta shirt, festive auspicious "
            "maroon and gold background accents, elegant commercial advertising photography."
        )
        return jsonify({"success": True, "description": desc})

    try:
        resp = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {OPENAI_API_KEY}",
            },
            json={
                "model": "gpt-4o-mini",
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": (
                                    "You are an expert art director analyzing this brand advertisement artwork for commercial "
                                    "OOH billboard and print production. Describe brand identity, products featured, color palette, "
                                    "and visual composition in 2-3 vivid sentences so an AI generator can preserve the exact design."
                                ),
                            },
                            {"type": "image_url", "image_url": {"url": image_url}},
                        ],
                    }
                ],
                "max_tokens": 280,
            },
            timeout=12,
        )
        if resp.ok:
            data = resp.json()
            desc = (
                ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
            ).strip()
            if desc:
                return jsonify({"success": True, "description": desc})
        return jsonify({"success": False, "description": ""})
    except Exception:
        return jsonify({"success": False, "description": ""})


@app.route("/api/proxy-image", methods=["GET"])
def api_proxy_image():
    target = (request.args.get("url") or "").strip()
    if not target:
        return jsonify({"error": "Missing url parameter"}), 400
    parsed = urlparse(target)
    if parsed.scheme != "https" or parsed.hostname != "image.pollinations.ai":
        return jsonify({"error": "Disallowed proxy host"}), 403
    try:
        resp = requests.get(target, timeout=8)
        if not resp.ok:
            return jsonify({"error": f"Upstream HTTP {resp.status_code}"}), 502
        content_type = resp.headers.get("Content-Type", "image/jpeg")
        return Response(
            resp.content,
            status=200,
            content_type=content_type,
            headers={"Access-Control-Allow-Origin": "*", "Cache-Control": "no-store"},
        )
    except Exception as err:
        return jsonify({"error": str(err)}), 504


def _decode_media_input(file_data: str):
    """Convert base64 data URI, utf8 SVG URI, or HTTP image URL into (bytes, content_type, ext)."""
    if not file_data or not isinstance(file_data, str):
        return None, None, None
    s = file_data.strip()
    ext_map = {
        "image/jpeg": "jpg",
        "image/jpg": "jpg",
        "image/png": "png",
        "image/webp": "webp",
        "image/gif": "gif",
        "image/svg+xml": "svg",
        "application/pdf": "pdf",
    }

    if s.startswith("data:"):
        b64_match = re.match(r"^data:([^;,]+);base64,(.+)$", s, re.IGNORECASE | re.DOTALL)
        if b64_match:
            mime = b64_match.group(1).lower()
            raw = base64.b64decode(b64_match.group(2))
            return raw, mime, ext_map.get(mime, "bin")
        utf8_match = re.match(r"^data:image/svg\+xml(?:;charset=[^,;]+)?;utf8,(.+)$", s, re.IGNORECASE | re.DOTALL)
        if utf8_match:
            from urllib.parse import unquote
            svg_text = unquote(utf8_match.group(1))
            return svg_text.encode("utf-8"), "image/svg+xml", "svg"
        return None, None, None

    parsed = urlparse(s)
    if parsed.scheme in ("http", "https"):
        resp = requests.get(s, timeout=15)
        if resp.ok:
            ct = (resp.headers.get("Content-Type") or "application/octet-stream").split(";")[0].strip().lower()
            return resp.content, ct, ext_map.get(ct, "jpg")

    return None, None, None


def _save_local_media(raw_bytes: bytes, object_key: str) -> str:
    clean_key = re.sub(r"[^a-zA-Z0-9/._-]", "_", object_key.lstrip("/"))
    media_root = os.path.realpath(MEDIA_DIR)
    os.makedirs(media_root, exist_ok=True)
    target = os.path.realpath(os.path.join(media_root, clean_key))
    if not target.startswith(media_root + os.sep):
        raise ValueError("Invalid media path")
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "wb") as f:
        f.write(raw_bytes)
    return f"/media/{clean_key}"


@app.route("/media/<path:filename>")
def serve_media(filename):
    clean_key = (filename or "").replace("\\", "/").lstrip("/")
    if not clean_key:
        return ("", 404)
    media_root = os.path.realpath(MEDIA_DIR)
    os.makedirs(media_root, exist_ok=True)
    target = os.path.realpath(os.path.join(media_root, clean_key))
    if not target.startswith(media_root + os.sep):
        return ("", 404)
    if os.path.isfile(target):
        return send_from_directory(MEDIA_DIR, filename)

    encoded_key = quote(clean_key, safe="/")
    upstreams = [
        f"{SUPABASE_PUBLIC_BASE}/{encoded_key}",
        f"{SUPABASE_PUBLIC_BASE}/images/{encoded_key}",
    ]
    try:
        b_parsed = urlparse(BOARD_SITE_URL)
        r_parsed = urlparse(f"http://{request.host or ''}")
        loopback = {"127.0.0.1", "localhost", "::1"}
        same_host = b_parsed.netloc.lower() == r_parsed.netloc.lower() or (
            (b_parsed.hostname or "").lower() in loopback
            and (r_parsed.hostname or "").lower() in loopback
            and (b_parsed.port or 80) == (r_parsed.port or 80)
        )
        if BOARD_SITE_URL and not same_host:
            upstreams.append(f"{BOARD_SITE_URL.rstrip('/')}/media/{encoded_key}")
    except Exception:
        pass

    for upstream in upstreams:
        try:
            resp = requests.get(upstream, timeout=5)
            if resp.ok and resp.content:
                try:
                    _save_local_media(resp.content, clean_key)
                except Exception:
                    pass
                return Response(
                    resp.content,
                    status=200,
                    content_type=resp.headers.get("Content-Type", "image/jpeg"),
                    headers={"Cache-Control": "public, max-age=3600"},
                )
        except Exception:
            continue
    return ("", 404)


@app.route("/api/supabase/status", methods=["GET"])
@app.route("/api/storage/status", methods=["GET"])
def api_supabase_status():
    connected, _info, latency_ms, err = check_bucket_health()
    auth_state = get_supabase_auth_state()
    return jsonify({
        "success": connected,
        "connected": connected,
        "provider": "supabase",
        "host": SUPABASE_URL.replace("https://", "").replace("http://", ""),
        "bucket": SUPABASE_BUCKET,
        "publicUrl": SUPABASE_PUBLIC_BASE,
        "authMode": auth_state.get("mode", "unknown"),
        "canWrite": bool(auth_state.get("canWrite")),
        "secretKeyValid": bool(auth_state.get("secretKeyValid")),
        "warning": auth_state.get("warning"),
        "latencyMs": latency_ms,
        "error": err,
    })


@app.route("/api/supabase/images", methods=["GET"])
@app.route("/api/storage/images", methods=["GET"])
def api_supabase_images():
    role = normalize_role(request.args.get("role", "")) or (request.args.get("role", "").strip().lower())
    campaign_id = (request.args.get("campaignId", "") or "").strip()
    slot1_file = (request.args.get("slot1File", "") or "").strip()
    slot2_file = (request.args.get("slot2File", "") or "").strip()
    refresh = (request.args.get("refresh", "") or "").strip().lower() in ("1", "true", "yes")

    data = list_image_objects(force_refresh=refresh)
    by_fn = data.get("byFilename") or {}
    by_cr = data.get("byCampaignRole") or {}
    by_role = data.get("byRole") or {}

    def _resolve(slot_num: str, fn_hint: str) -> str:
        if fn_hint and by_fn.get(fn_hint):
            return by_fn[fn_hint]
        if campaign_id and role:
            cr_url = (by_cr.get(campaign_id) or {}).get(role, {}).get(slot_num)
            if cr_url:
                return cr_url
        if role:
            r_url = (by_role.get(role) or {}).get(slot_num)
            if r_url:
                return r_url
        return ""

    return jsonify({
        **data,
        "resolved": {
            "space1Image": _resolve("1", slot1_file),
            "space2Image": _resolve("2", slot2_file),
            "creativeUrl": (data.get("byCampaignCreative") or {}).get(campaign_id, "") if campaign_id else "",
            "dailyAudit": (data.get("byCampaignDailyAudit") or {}).get(campaign_id, {}) if campaign_id else {},
        },
    })


@app.route("/api/supabase/upload", methods=["POST"])
@app.route("/api/storage/upload", methods=["POST"])
def api_supabase_upload():
    body = request.get_json(silent=True) or {}
    file_data = body.get("fileDataOrUrl") or ""
    folder = re.sub(r"[^a-zA-Z0-9/_-]", "_", (body.get("folder") or "taaraa_os/uploads").strip()).strip("/")
    raw_name = (body.get("fileName") or body.get("publicId") or "media").strip()
    safe_base = re.sub(r"[^a-zA-Z0-9._-]", "_", os.path.splitext(raw_name)[0])[:64] or "media"

    if not file_data:
        return jsonify({"success": False, "isSupabase": False, "error": "Missing fileDataOrUrl"}), 400

    if isinstance(file_data, str) and is_supabase_url(file_data):
        obj_key = ""
        marker = f"/{SUPABASE_BUCKET}/"
        if marker in file_data:
            obj_key = file_data.split(marker, 1)[1]
        return jsonify({
            "success": True,
            "url": file_data,
            "objectKey": obj_key,
            "provider": "supabase",
            "isSupabase": True,
        })

    try:
        raw_bytes, mime_type, ext = _decode_media_input(file_data)
        if not raw_bytes:
            return jsonify({"success": False, "url": file_data, "isSupabase": False, "error": "Unsupported media format"}), 400

        unique_pid = f"{safe_base}_{int(time.time() * 1000)}"
        object_key = f"{folder}/{unique_pid}.{ext}"
        ok, public_url, final_key, err_msg = upload_image_bytes(raw_bytes, object_key, mime_type)
        if ok:
            return jsonify({
                "success": True,
                "url": public_url,
                "objectKey": final_key,
                "provider": "supabase",
                "isSupabase": True,
            })
        local_url = _save_local_media(raw_bytes, object_key)
        return jsonify({
            "success": True,
            "url": local_url,
            "objectKey": object_key,
            "provider": "local",
            "isSupabase": False,
            "fallbackLocal": True,
            "supabaseError": err_msg,
        })
    except Exception as err:
        return jsonify({
            "success": False,
            "url": file_data,
            "isSupabase": False,
            "error": str(err),
        }), 500


@app.route("/api/db/campaign-creative", methods=["POST"])
def api_db_campaign_creative():
    body = request.get_json(silent=True) or {}
    campaign_id = (body.get("campaignId") or "").strip()
    file_data = body.get("fileDataOrUrl") or body.get("imageUrl") or ""
    raw_name = (body.get("fileName") or "creative").strip()
    brand_name = (body.get("brandName") or "").strip()
    campaign_name = (body.get("campaignName") or "").strip()
    job_code = (body.get("jobCode") or "").strip()
    file_size = (body.get("fileSize") or "").strip()

    if not campaign_id:
        return jsonify({"success": False, "error": "campaignId is required"}), 400
    if not file_data:
        return jsonify({"success": False, "error": "fileDataOrUrl is required"}), 400

    safe_cid = re.sub(r"[^a-zA-Z0-9._-]", "_", campaign_id) or "campaign"
    safe_base = re.sub(r"[^a-zA-Z0-9._-]", "_", os.path.splitext(raw_name)[0])[:64] or "creative"

    final_url = ""
    obj_key = ""
    provider = "supabase"
    is_sb = False
    fallback_local = False
    sb_error = None

    try:
        if isinstance(file_data, str) and is_supabase_url(file_data):
            final_url = file_data
            marker = f"/{SUPABASE_BUCKET}/"
            if marker in file_data:
                obj_key = file_data.split(marker, 1)[1]
            is_sb = True
        else:
            raw_bytes, mime_type, ext = _decode_media_input(file_data)
            if not raw_bytes:
                return jsonify({"success": False, "isSupabase": False, "error": "Unsupported media format"}), 400

            unique_pid = f"{safe_base}_{int(time.time() * 1000)}"
            object_key = f"taaraa_os/campaigns/{safe_cid}/creative/{unique_pid}.{ext}"
            ok, public_url, final_key, err_msg = upload_image_bytes(raw_bytes, object_key, mime_type)
            if ok:
                final_url = public_url
                obj_key = final_key
                is_sb = True
            else:
                final_url = _save_local_media(raw_bytes, object_key)
                obj_key = object_key
                provider = "local"
                is_sb = False
                fallback_local = True
                sb_error = err_msg

        saved = save_campaign_creative_record(
            campaign_id=campaign_id,
            image_url=final_url,
            file_name=raw_name,
            object_key=obj_key,
            brand_name=brand_name,
            campaign_name=campaign_name,
            job_code=job_code,
            is_supabase=is_sb,
            file_size=file_size,
        )
        return jsonify({
            "success": True,
            "url": final_url,
            "supabaseUrl": final_url if is_sb else None,
            "objectKey": obj_key,
            "provider": provider,
            "isSupabase": is_sb,
            "campaignId": saved["campaignId"],
            "jobCode": saved["jobCode"],
            "fileName": saved["fileName"],
            "uploadedAt": saved["uploadedAt"],
            "boardWorkflowEntry": saved["boardWorkflowEntry"],
            "brandCreativeEntry": saved["brandCreativeEntry"],
            "fallbackLocal": fallback_local,
            **({"supabaseError": sb_error} if sb_error else {}),
        })
    except Exception as err:
        return jsonify({
            "success": False,
            "isSupabase": is_sb,
            "url": final_url or None,
            "error": str(err),
        }), 500


@app.route("/api/db/ibox", methods=["GET"])
def api_db_ibox():
    try:
        campaign_id = (request.args.get("campaignId", "") or "").strip()
        refresh = (request.args.get("refresh", "") or "").strip().lower() in ("1", "true", "yes")
        feeds = load_ibox_feeds(force_refresh=refresh)
        return jsonify({
            "success": True,
            "iboxFeeds": feeds,
            "ibox": feeds.get(campaign_id) if campaign_id else None,
        })
    except Exception as err:
        return jsonify({"success": False, "iboxFeeds": {}, "error": str(err)}), 500


@app.route("/api/db/ibox/sync-completed", methods=["POST"])
def api_db_ibox_sync_completed():
    try:
        body = request.get_json(silent=True) or {}
        cid = (body.get("campaignId") or "").strip()
        if cid:
            res = sync_completed_campaign_to_ibox(cid, day=int(body.get("day") or 1))
            return jsonify({"success": True, "campaignId": cid, "ibox": res})
        summary = backfill_all_completed_ibox_feeds()
        return jsonify({"success": True, **summary})
    except Exception as err:
        return jsonify({"success": False, "error": str(err)}), 500


@app.route("/api/db/daily-proof", methods=["POST"])
def api_db_daily_proof():
    body = request.get_json(silent=True) or {}
    campaign_id = (body.get("campaignId") or "").strip() or "CMP-004"
    try:
        day_num = max(1, int(body.get("day") or 1))
    except Exception:
        day_num = 1
    slot_num, slot_key = _normalize_daily_slot(slot=body.get("slot"), slot_key=body.get("slotKey"))
    img_input = body.get("imageUrl") or body.get("fileDataOrUrl") or ""
    job_code = (body.get("jobCode") or "").strip()
    brand_name = (body.get("brandName") or "").strip()
    campaign_name = (body.get("campaignName") or "").strip()
    asset_code = (body.get("assetCode") or "").strip()
    location = (body.get("location") or "").strip()

    if not img_input:
        return jsonify({"success": False, "error": "imageUrl or fileDataOrUrl is required"}), 400

    safe_cid = re.sub(r"[^a-zA-Z0-9._-]", "_", campaign_id) or "campaign"
    final_url = ""
    obj_key = ""
    provider = "supabase"
    is_sb = False
    fallback_local = False
    sb_error = None

    try:
        if isinstance(img_input, str) and is_supabase_url(img_input):
            final_url = img_input
            marker = f"/{SUPABASE_BUCKET}/"
            if marker in img_input:
                obj_key = img_input.split(marker, 1)[1]
            is_sb = True
        else:
            raw_bytes, mime_type, ext = _decode_media_input(img_input)
            if not raw_bytes:
                return jsonify({"success": False, "isSupabase": False, "error": "Unsupported media format"}), 400
            object_key = f"taaraa_os/campaigns/{safe_cid}/daily_audit/day{day_num:02d}_slot{slot_num}_{int(time.time() * 1000)}.{ext}"
            ok, public_url, final_key, err_msg = upload_image_bytes(raw_bytes, object_key, mime_type)
            if ok:
                final_url = public_url
                obj_key = final_key
                is_sb = True
            else:
                final_url = _save_local_media(raw_bytes, object_key)
                obj_key = object_key
                provider = "local"
                is_sb = False
                fallback_local = True
                sb_error = err_msg

        saved = save_campaign_daily_proof(
            campaign_id=campaign_id,
            day=day_num,
            slot_key=slot_key,
            image_url=final_url,
            slot=slot_num,
            object_key=obj_key,
            job_code=job_code,
            brand_name=brand_name,
            campaign_name=campaign_name,
            asset_code=asset_code,
            location=location,
            is_supabase=is_sb,
        )
        return jsonify({
            "success": True,
            "url": final_url,
            "supabaseUrl": final_url if is_sb else None,
            "objectKey": obj_key,
            "provider": provider,
            "isSupabase": is_sb,
            "campaignId": saved["campaignId"],
            "jobCode": saved["jobCode"],
            "day": saved["day"],
            "slot": saved["slot"],
            "slotKey": saved["slotKey"],
            "ibox": saved["ibox"],
            "boardWorkflowEntry": saved["boardWorkflowEntry"],
            "fallbackLocal": fallback_local,
            **({"supabaseError": sb_error} if sb_error else {}),
        })
    except Exception as err:
        return jsonify({
            "success": False,
            "isSupabase": is_sb,
            "url": final_url or None,
            "error": str(err),
        }), 500


def _pick_available_port(preferred_port: int) -> int:
    import socket

    candidates = [preferred_port] + [p for p in (5002, 5052, 8002, 8082) if p != preferred_port]
    for port in candidates:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.bind(("0.0.0.0", port))
            if port != preferred_port:
                print(f"[TAARAA Stakeholders] Port {preferred_port} unavailable/forbidden; starting on http://127.0.0.1:{port}")
            return port
        except OSError:
            continue
        finally:
            sock.close()
    return preferred_port


if __name__ == "__main__":
    run_port = _pick_available_port(PORT)
    print(f"[TAARAA Stakeholders] Starting server on http://127.0.0.1:{run_port}")
    app.run(host="0.0.0.0", port=run_port, debug=True, use_reloader=False)
