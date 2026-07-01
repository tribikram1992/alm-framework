"""
defects.py
Fetches ALM Defects. Defects are flat (no folder hierarchy).
Supports optional OQL query filter.
"""

import logging
from typing import Any, Dict, List, Optional

from modules.base import BaseModule
from core.config import ALMConfig
from core.session import ALMSession

logger = logging.getLogger(__name__)

_DEFECT_FIELDS = [
    "id",
    "summary",
    "description",
    "status",
    "severity",
    "priority",
    "detected-by",
    "owner",
    "creation-time",
    "last-modified",
    "closing-date",
    "detected-in-rel",
    "detected-in-rcyc",
    "target-rel",
    "target-rcyc",
    "subject",
    "reproducible",
    "environment",
    "os-name",
    "bug-ver-stamp",
    "comment",
]


class DefectsModule(BaseModule):

    FIELDS = _DEFECT_FIELDS

    def __init__(self, session: ALMSession, config: ALMConfig):
        super().__init__(session, config)

    def fetch_defects(
        self,
        query: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Fetches all defects with optional OQL filter.
        Example query: '{status[Open]}'
        """
        defects = self.fetch_all(
            url=self.config.defects_url,
            query=query,
        )
        logger.info(f"DefectsModule: {len(defects)} defects fetched")
        return defects

    def parse_entity(self, raw: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "id": self._val(raw, "id", ""),
            "summary": self._val(raw, "summary", ""),
            "description": self._val(raw, "description", ""),
            "status": self._val(raw, "status"),
            "severity": self._val(raw, "severity"),
            "priority": self._val(raw, "priority"),
            "detected_by": self._val(raw, "detected-by"),
            "owner": self._val(raw, "owner"),
            "reproducible": self._val(raw, "reproducible"),
            "environment": self._val(raw, "environment"),
            "os": self._val(raw, "os-name"),
            "detected_in_release": self._val(raw, "detected-in-rel"),
            "detected_in_cycle": self._val(raw, "detected-in-rcyc"),
            "target_release": self._val(raw, "target-rel"),
            "target_cycle": self._val(raw, "target-rcyc"),
            "subject": self._val(raw, "subject"),
            "created_at": self._val(raw, "creation-time"),
            "modified_at": self._val(raw, "last-modified"),
            "closed_at": self._val(raw, "closing-date"),
        }
