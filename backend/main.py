"""
main.py — FastAPI server for ALM 25.1 SaaS framework.

Endpoints:
  GET  /api/health
  POST /api/connect              (validates credentials, returns session info)
  GET  /api/test-cases           (folder-recursive fetch)
  GET  /api/requirements         (folder-recursive fetch)
  GET  /api/defects              (flat fetch with optional query)
  GET  /api/fetch-all            (all three in one call)
  GET  /api/folders/tests        (returns folder tree only)
  GET  /api/folders/requirements (returns folder tree only)
"""

import logging
import sys
import os
from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Add backend dir to path so imports resolve
sys.path.insert(0, os.path.dirname(__file__))

from core.config import load_config, ALMConfig
from core.session import ALMSession
from core.exceptions import (
    ALMError, ALMAuthError, ALMConnectionError,
    ALMNotFoundError, ALMRateLimitError, ALMRequestError, ALMFolderError,
)
from modules import RequirementsModule, TestCasesModule, DefectsModule
from utils.logger import setup_logging

setup_logging()
logger = logging.getLogger("alm.api")

_config: Optional[ALMConfig] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _config
    try:
        _config = load_config()
        logger.info(
            f"ALM config loaded — {_config.base_url} "
            f"| domain={_config.domain} | project={_config.project}"
        )
    except Exception as e:
        logger.error(f"Config load failed: {e}")
    yield


app = FastAPI(
    title="ALM 25.1 Framework API",
    version="1.0.0",
    description="Recursive fetch of Requirements, Test Cases, and Defects from ALM 25.1 SaaS",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# ── Response models ───────────────────────────────────────────

class DataResponse(BaseModel):
    status: str = "ok"
    count: int
    data: List[Dict[str, Any]]

class FolderTreeResponse(BaseModel):
    status: str = "ok"
    folder_count: int
    folders: List[Dict[str, Any]]

class FetchAllResponse(BaseModel):
    status: str = "ok"
    requirements: Dict[str, Any]
    test_cases: Dict[str, Any]
    defects: Dict[str, Any]

class ConnectRequest(BaseModel):
    base_url: str
    domain: str
    project: str
    username: str
    password: str
    test_root_folder: str = "Root"
    req_root_folder: str = "Root"

# ── Error mapping ─────────────────────────────────────────────

def _to_http(e: ALMError) -> HTTPException:
    if isinstance(e, ALMNotFoundError):
        return HTTPException(404, detail={"type": "not_found", "message": str(e)})
    if isinstance(e, ALMAuthError):
        return HTTPException(401, detail={"type": "auth_error", "message": str(e)})
    if isinstance(e, ALMRateLimitError):
        return HTTPException(429, detail={"type": "rate_limited", "message": str(e), "retry_after": e.retry_after})
    if isinstance(e, ALMConnectionError):
        return HTTPException(503, detail={"type": "connection_error", "message": str(e)})
    if isinstance(e, ALMFolderError):
        return HTTPException(404, detail={"type": "folder_error", "message": str(e)})
    if isinstance(e, ALMRequestError):
        return HTTPException(502, detail={"type": "upstream_error", "message": str(e)})
    return HTTPException(500, detail={"type": "internal_error", "message": str(e)})


def _require_config() -> ALMConfig:
    if _config is None:
        raise HTTPException(503, detail="Config not loaded — check .env file")
    return _config


# ── Routes ────────────────────────────────────────────────────

@app.get("/api/health")
def health():
    cfg = _config
    return {
        "status": "ok",
        "configured": cfg is not None,
        "server": cfg.base_url if cfg else None,
        "domain": cfg.domain if cfg else None,
        "project": cfg.project if cfg else None,
    }


@app.post("/api/connect")
def connect(req: ConnectRequest):
    """
    Validates connection credentials on demand.
    Useful for the UI to test connectivity before fetching.
    """
    import os
    from core.config import ALMConfig

    # Build a temporary config from the request body
    tmp = ALMConfig(
        base_url=req.base_url.rstrip("/"),
        domain=req.domain,
        project=req.project,
        username=req.username,
        password=req.password,
        test_root_folder=req.test_root_folder,
        req_root_folder=req.req_root_folder,
        page_size=100,
        max_pages=50,
    )
    try:
        with ALMSession(tmp) as session:
            # Ping the project endpoint to verify access
            session.get(tmp.api_base)
        return {
            "status": "connected",
            "server": req.base_url,
            "domain": req.domain,
            "project": req.project,
        }
    except ALMError as e:
        raise _to_http(e)
    except Exception as e:
        raise HTTPException(500, detail=str(e))


@app.get("/api/test-cases", response_model=DataResponse)
def get_test_cases(
    folder: Optional[str] = Query(None, description="Root folder name to start from (overrides .env)"),
):
    cfg = _require_config()
    try:
        with ALMSession(cfg) as session:
            module = TestCasesModule(session, cfg)
            tests, _ = module.fetch_from_folder(root_folder_name=folder)
            return {"status": "ok", "count": len(tests), "data": tests}
    except ALMError as e:
        raise _to_http(e)
    except Exception as e:
        logger.exception("Unexpected error in /api/test-cases")
        raise HTTPException(500, detail=str(e))


@app.get("/api/requirements", response_model=DataResponse)
def get_requirements(
    folder: Optional[str] = Query(None, description="Root folder name to start from"),
):
    cfg = _require_config()
    try:
        with ALMSession(cfg) as session:
            module = RequirementsModule(session, cfg)
            reqs, _ = module.fetch_from_folder(root_folder_name=folder)
            return {"status": "ok", "count": len(reqs), "data": reqs}
    except ALMError as e:
        raise _to_http(e)
    except Exception as e:
        logger.exception("Unexpected error in /api/requirements")
        raise HTTPException(500, detail=str(e))


@app.get("/api/defects", response_model=DataResponse)
def get_defects(
    query: Optional[str] = Query(None, description="OQL filter e.g. {status[Open]}"),
):
    cfg = _require_config()
    try:
        with ALMSession(cfg) as session:
            module = DefectsModule(session, cfg)
            defects = module.fetch_defects(query=query)
            return {"status": "ok", "count": len(defects), "data": defects}
    except ALMError as e:
        raise _to_http(e)
    except Exception as e:
        logger.exception("Unexpected error in /api/defects")
        raise HTTPException(500, detail=str(e))


@app.get("/api/folders/tests", response_model=FolderTreeResponse)
def get_test_folders(
    folder: Optional[str] = Query(None),
):
    """Returns the folder tree only — useful for populating the folder picker in UI."""
    cfg = _require_config()
    try:
        from core.folder_traversal import FolderTraverser
        with ALMSession(cfg) as session:
            traverser = FolderTraverser(session, cfg, cfg.test_folders_url)
            _, folder_meta = traverser.collect_folder_ids(folder or cfg.test_root_folder)
            path_map = traverser.build_folder_path_map(folder_meta)
            for f in folder_meta:
                f["path"] = path_map.get(f["id"], f.get("name", ""))
            return {"status": "ok", "folder_count": len(folder_meta), "folders": folder_meta}
    except ALMError as e:
        raise _to_http(e)


@app.get("/api/fetch-all", response_model=FetchAllResponse)
def fetch_all(
    test_folder: Optional[str] = Query(None),
    req_folder: Optional[str] = Query(None),
    defect_query: Optional[str] = Query(None),
):
    """Fetches requirements, test cases, and defects in a single session."""
    cfg = _require_config()
    result: Dict[str, Any] = {}

    try:
        with ALMSession(cfg) as session:

            # Requirements
            try:
                rm = RequirementsModule(session, cfg)
                reqs, req_folders = rm.fetch_from_folder(root_folder_name=req_folder)
                result["requirements"] = {
                    "count": len(reqs),
                    "data": reqs,
                    "folder_count": len(req_folders),
                }
            except ALMError as e:
                logger.warning(f"Requirements fetch failed: {e}")
                result["requirements"] = {"count": 0, "data": [], "error": str(e)}

            # Test Cases
            try:
                tm = TestCasesModule(session, cfg)
                tests, test_folders = tm.fetch_from_folder(root_folder_name=test_folder)
                result["test_cases"] = {
                    "count": len(tests),
                    "data": tests,
                    "folder_count": len(test_folders),
                }
            except ALMError as e:
                logger.warning(f"Test cases fetch failed: {e}")
                result["test_cases"] = {"count": 0, "data": [], "error": str(e)}

            # Defects
            try:
                dm = DefectsModule(session, cfg)
                defects = dm.fetch_defects(query=defect_query)
                result["defects"] = {"count": len(defects), "data": defects}
            except ALMError as e:
                logger.warning(f"Defects fetch failed: {e}")
                result["defects"] = {"count": 0, "data": [], "error": str(e)}

    except ALMError as e:
        raise _to_http(e)
    except Exception as e:
        logger.exception("Unexpected error in /api/fetch-all")
        raise HTTPException(500, detail=str(e))

    return {
        "status": "ok",
        "requirements": result.get("requirements", {}),
        "test_cases": result.get("test_cases", {}),
        "defects": result.get("defects", {}),
    }
