"""
base.py
Abstract base for all entity modules.
Subclasses define FIELDS and parse_entity().
"""

import logging
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from core.session import ALMSession
from core.config import ALMConfig
from core.paginator import fetch_all_pages

logger = logging.getLogger(__name__)


class BaseModule(ABC):

    FIELDS: List[str] = []

    def __init__(self, session: ALMSession, config: ALMConfig):
        self.session = session
        self.config = config
        self.logger = logging.getLogger(self.__class__.__name__)

    def fetch_all(
        self,
        url: str,
        query: Optional[str] = None,
        extra_params: Optional[Dict] = None,
    ) -> List[Dict[str, Any]]:
        raw = fetch_all_pages(
            session=self.session,
            url=url,
            config=self.config,
            fields=self.FIELDS or None,
            query=query,
            extra_params=extra_params,
        )
        parsed, errors = [], []
        for item in raw:
            try:
                parsed.append(self.parse_entity(item))
            except Exception as e:
                self.logger.warning(f"Skipped entity id={item.get('id', '?')}: {e}")
                errors.append({"id": item.get("id"), "error": str(e)})

        if errors:
            self.logger.warning(f"{len(errors)} entities skipped due to parse errors")

        return parsed

    @abstractmethod
    def parse_entity(self, raw: Dict[str, Any]) -> Dict[str, Any]: ...

    @staticmethod
    def _val(raw: Dict, key: str, default: Any = None) -> Any:
        return raw.get(key, default)
