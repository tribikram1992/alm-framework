"""
config.py
Loads ALM 25.1 SaaS connection settings from environment / .env file.
"""

import os
from dataclasses import dataclass, field
from dotenv import load_dotenv
from core.exceptions import ALMConfigError

load_dotenv()


@dataclass
class ALMConfig:
    base_url: str           # e.g. https://tenant.almcloud.opentext.com/qcbin
    domain: str
    project: str
    username: str
    password: str
    test_root_folder: str
    req_root_folder: str
    page_size: int
    max_pages: int

    # ── Derived URLs ──────────────────────────────────────────

    @property
    def auth_url(self) -> str:
        return f"{self.base_url}/authentication-point/authenticate"

    @property
    def session_url(self) -> str:
        return f"{self.base_url}/rest/site-session"

    @property
    def api_base(self) -> str:
        return f"{self.base_url}/rest/domains/{self.domain}/projects/{self.project}"

    # ── Entity collection endpoints ───────────────────────────

    @property
    def requirements_url(self) -> str:
        return f"{self.api_base}/requirements"

    @property
    def req_folders_url(self) -> str:
        return f"{self.api_base}/requirement-folders"

    @property
    def tests_url(self) -> str:
        return f"{self.api_base}/tests"

    @property
    def test_folders_url(self) -> str:
        return f"{self.api_base}/test-folders"

    @property
    def defects_url(self) -> str:
        return f"{self.api_base}/defects"

    def validate(self) -> None:
        missing = []
        if not self.base_url:
            missing.append("ALM_BASE_URL")
        if not self.domain:
            missing.append("ALM_DOMAIN")
        if not self.project:
            missing.append("ALM_PROJECT")
        if not self.username:
            missing.append("ALM_USERNAME")
        if not self.password:
            missing.append("ALM_PASSWORD")
        if missing:
            raise ALMConfigError(
                f"Missing required environment variables: {', '.join(missing)}\n"
                "Copy .env.example to .env and fill in your values."
            )


def load_config() -> ALMConfig:
    cfg = ALMConfig(
        base_url=os.getenv("ALM_BASE_URL", "").rstrip("/"),
        domain=os.getenv("ALM_DOMAIN", "DEFAULT"),
        project=os.getenv("ALM_PROJECT", ""),
        username=os.getenv("ALM_USERNAME", ""),
        password=os.getenv("ALM_PASSWORD", ""),
        test_root_folder=os.getenv("ALM_TEST_ROOT_FOLDER", "Root"),
        req_root_folder=os.getenv("ALM_REQ_ROOT_FOLDER", "Root"),
        page_size=int(os.getenv("ALM_PAGE_SIZE", "100")),
        max_pages=int(os.getenv("ALM_MAX_PAGES", "50")),
    )
    cfg.validate()
    return cfg
