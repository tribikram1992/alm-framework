"""
requirements.py
Fetches ALM Requirements with recursive folder traversal.
"""

import logging
from typing import Any, Dict, List, Optional, Tuple

from modules.base import BaseModule
from core.config import ALMConfig
from core.session import ALMSession
from core.folder_traversal import FolderTraverser

logger = logging.getLogger(__name__)

_REQ_FIELDS = [
    "id",
    "name",
    "description",
    "status",
    "type-id",
    "priority",
    "owner",
    "author",
    "creation-time",
    "last-modified",
    "parent-id",
    "father-name",
    "req-comment",
    "req-reviewed",
    "req-ver-stamp",
    "product-ver",
    "target-rel",
    "target-rcyc",
]


class RequirementsModule(BaseModule):

    FIELDS = _REQ_FIELDS

    def __init__(self, session: ALMSession, config: ALMConfig):
        super().__init__(session, config)
        self._folder_path_map: Dict[str, str] = {}

    def fetch_from_folder(
        self,
        root_folder_name: Optional[str] = None,
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        Recursively fetches all requirements under the given folder.

        Returns:
          (requirements, folder_tree)
        """
        root = root_folder_name or self.config.req_root_folder

        traverser = FolderTraverser(
            session=self.session,
            config=self.config,
            folder_base_url=self.config.req_folders_url,
        )
        folder_ids, folder_meta = traverser.collect_folder_ids(root)
        self._folder_path_map = traverser.build_folder_path_map(folder_meta)

        all_reqs: List[Dict[str, Any]] = []

        for folder_id in folder_ids:
            reqs = self.fetch_all(
                url=self.config.requirements_url,
                query=f'{{parent-id["{folder_id}"]}}',
            )
            for r in reqs:
                r["folder_id"] = folder_id
                r["folder_path"] = self._folder_path_map.get(folder_id, folder_id)
            all_reqs.extend(reqs)

        logger.info(
            f"RequirementsModule: {len(all_reqs)} requirements across "
            f"{len(folder_ids)} folders under '{root}'"
        )
        return all_reqs, folder_meta

    def parse_entity(self, raw: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "id": self._val(raw, "id", ""),
            "name": self._val(raw, "name", ""),
            "description": self._val(raw, "description", ""),
            "status": self._val(raw, "status"),
            "type": self._val(raw, "type-id"),
            "priority": self._val(raw, "priority"),
            "owner": self._val(raw, "owner"),
            "author": self._val(raw, "author"),
            "reviewed": self._val(raw, "req-reviewed"),
            "target_release": self._val(raw, "target-rel"),
            "target_cycle": self._val(raw, "target-rcyc"),
            "parent_folder_id": self._val(raw, "parent-id"),
            "created_at": self._val(raw, "creation-time"),
            "modified_at": self._val(raw, "last-modified"),
        }
