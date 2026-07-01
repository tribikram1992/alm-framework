"""
session.py
Manages the authenticated HTTP session for ALM 25.1 SaaS.

ALM 25.1 SaaS auth flow:
  1. POST /authentication-point/authenticate  → Basic Auth → sets LWSSO_COOKIE_KEY
  2. POST /rest/site-session                  → establishes QCSession cookie
  3. All subsequent calls carry both cookies
  4. On 401 → re-authenticate transparently (session TTL is ~1hr)

Handles:
  - Retry with exponential backoff on transient 5xx
  - Re-auth on 401 (once per request)
  - Rate limit detection (429)
  - Connection timeout handling
  - XML ↔ JSON response parsing (ALM REST returns XML by default;
    we request JSON via Accept header)
"""

import time
import base64
import logging
import requests
from requests import Session, Response
from typing import Any, Dict, Optional

from core.config import ALMConfig
from core.exceptions import (
    ALMAuthError,
    ALMConnectionError,
    ALMNotFoundError,
    ALMRateLimitError,
    ALMRequestError,
)

logger = logging.getLogger(__name__)

_RETRY_ON = {500, 502, 503, 504}
_MAX_RETRIES = 3
_BACKOFF_BASE = 2       # seconds
_TIMEOUT = 30           # seconds per request


class ALMSession:
    """
    Thread-unsafe single-session wrapper.
    Use as a context manager: `with ALMSession(config) as s:`
    """

    def __init__(self, config: ALMConfig):
        self.config = config
        self._session: Optional[Session] = None
        self._authenticated = False

    # ── Context manager ───────────────────────────────────────

    def __enter__(self) -> "ALMSession":
        self._connect()
        return self

    def __exit__(self, *_) -> None:
        self._disconnect()

    # ── Lifecycle ─────────────────────────────────────────────

    def _connect(self) -> None:
        self._session = requests.Session()
        self._session.headers.update({
            "Accept": "application/json",
            "Content-Type": "application/json",
        })
        self._authenticate()

    def _disconnect(self) -> None:
        if self._session and self._authenticated:
            try:
                self._session.delete(
                    f"{self.config.base_url}/authentication-point/logout",
                    timeout=10,
                )
                logger.info("ALM session signed out")
            except Exception:
                pass  # best-effort
            finally:
                self._session.close()
                self._authenticated = False

    # ── Authentication ────────────────────────────────────────

    def _authenticate(self) -> None:
        """
        ALM 25.1 SaaS two-step auth:
          Step 1: Basic auth → LWSSO_COOKIE_KEY
          Step 2: POST site-session → QCSession cookie
        """
        creds = base64.b64encode(
            f"{self.config.username}:{self.config.password}".encode()
        ).decode()

        # Step 1 — get LWSSO cookie
        try:
            r1 = self._session.get(
                self.config.auth_url,
                headers={"Authorization": f"Basic {creds}"},
                timeout=_TIMEOUT,
            )
        except requests.exceptions.ConnectionError as e:
            raise ALMConnectionError(f"Cannot reach ALM at {self.config.auth_url}: {e}")
        except requests.exceptions.Timeout:
            raise ALMConnectionError(f"Timeout connecting to {self.config.auth_url}")

        if r1.status_code == 401:
            raise ALMAuthError("Authentication failed — check username and password")
        if not r1.ok:
            raise ALMAuthError(
                f"Auth step 1 returned HTTP {r1.status_code}: {r1.text[:300]}",
                status_code=r1.status_code,
            )

        lwsso = r1.cookies.get("LWSSO_COOKIE_KEY")
        if not lwsso:
            raise ALMAuthError(
                "Auth step 1 succeeded but LWSSO_COOKIE_KEY cookie was not returned. "
                "Check your ALM_BASE_URL — it may be missing /qcbin."
            )

        # Step 2 — establish QCSession
        try:
            r2 = self._session.post(
                self.config.session_url,
                timeout=_TIMEOUT,
            )
        except requests.exceptions.ConnectionError as e:
            raise ALMConnectionError(f"Cannot establish site session: {e}")

        if not r2.ok:
            raise ALMAuthError(
                f"Auth step 2 (site-session) returned HTTP {r2.status_code}: {r2.text[:300]}",
                status_code=r2.status_code,
            )

        self._authenticated = True
        logger.info(
            f"ALM session authenticated — domain={self.config.domain}, "
            f"project={self.config.project}"
        )

    # ── HTTP verbs ────────────────────────────────────────────

    def get(self, url: str, params: Optional[Dict] = None) -> Any:
        return self._request("GET", url, params=params)

    def post(self, url: str, body: Dict) -> Any:
        return self._request("POST", url, json=body)

    # ── Core dispatcher ───────────────────────────────────────

    def _request(
        self,
        method: str,
        url: str,
        params: Optional[Dict] = None,
        json: Optional[Dict] = None,
        _retry: int = 0,
        _reauth: bool = False,
    ) -> Any:
        if not self._authenticated:
            raise ALMAuthError("Session not authenticated — call connect() first")

        logger.debug(f"{method} {url} params={params}")

        try:
            resp: Response = self._session.request(
                method, url, params=params, json=json, timeout=_TIMEOUT
            )
        except requests.exceptions.ConnectionError as e:
            raise ALMConnectionError(f"Connection lost: {method} {url} — {e}")
        except requests.exceptions.Timeout:
            raise ALMConnectionError(f"Timeout: {method} {url}")

        # ── 401: re-auth once then retry ──────────────────────
        if resp.status_code == 401:
            if not _reauth:
                logger.warning("Session expired — reauthenticating")
                self._authenticate()
                return self._request(method, url, params, json, _retry, _reauth=True)
            raise ALMAuthError("Unauthorized after reauthentication — check credentials")

        # ── 404 ───────────────────────────────────────────────
        if resp.status_code == 404:
            raise ALMNotFoundError(resource=url)

        # ── 429 rate limit ────────────────────────────────────
        if resp.status_code == 429:
            retry_after = int(resp.headers.get("Retry-After", 60))
            raise ALMRateLimitError(retry_after=retry_after)

        # ── Transient 5xx — exponential backoff retry ─────────
        if resp.status_code in _RETRY_ON:
            if _retry < _MAX_RETRIES:
                wait = _BACKOFF_BASE ** _retry
                logger.warning(
                    f"HTTP {resp.status_code} on {url} — "
                    f"retry {_retry + 1}/{_MAX_RETRIES} in {wait}s"
                )
                time.sleep(wait)
                return self._request(method, url, params, json, _retry + 1, _reauth)
            raise ALMRequestError(
                f"Server error {resp.status_code} after {_MAX_RETRIES} retries",
                status_code=resp.status_code,
                endpoint=url,
            )

        # ── Any other non-2xx ────────────────────────────────
        if not resp.ok:
            raise ALMRequestError(
                f"HTTP {resp.status_code}: {resp.text[:500]}",
                status_code=resp.status_code,
                endpoint=url,
            )

        if not resp.content:
            return {}

        try:
            return resp.json()
        except ValueError:
            # ALM occasionally returns XML even with Accept: application/json
            # Surface the raw text so the caller can decide
            return {"_raw": resp.text}
