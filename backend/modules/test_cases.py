"""
test_cases.py
Fetches ALM test cases with full recursive folder traversal.

Flow:
  1. FolderTraverser.collect_folder_ids() → all folder IDs under root
  2. Fetch tests filtered to those folder IDs in batches
  3. Attach folder path to each test for display
"""

import logging
from typing import Any, Dict, List, Optional, Tuple

from modules.base import BaseModule
from core.config import ALMConfig
from core.session import ALMSession
from core.folder_traversal import FolderTraverser
from core.paginator import fetch_all_pages

logger = logging.getLogger(__name__)

# ALM field names for classic ALM 25.1 test entity
_TEST_FIELDS = [
    "id",
    "name",
    "description",
    "status",
    "type",
    "subtype-id",
    "creation-time",
    "last-modified",
    "owner",
    "responsible",
    "exec-date",
    "exec-time",
    "estimated-exec-time",
    "steps",
    "parent-id",
    "subject",         # folder reference
    "vc-status",
]


class TestCasesModule(BaseModule):

    FIELDS = _TEST_FIELDS

    def __init__(self, session: ALMSession, config: ALMConfig):
        super().__init__(session, config)
        self._folder_path_map: Dict[str, str] = {}

    # ── Public ────────────────────────────────────────────────

    def fetch_from_folder(
        self,
        root_folder_name: Optional[str] = None,
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        Recursively fetches all test cases under the given folder.

        Returns:
          (tests, folder_tree)
          tests       — list of parsed test case dicts
          folder_tree — list of folder metadata dicts (for UI tree rendering)
        """
        root = root_folder_name or self.config.test_root_folder

        # Step 1: Traverse folders
        traverser = FolderTraverser(
            session=self.session,
            config=self.config,
            folder_base_url=self.config.test_folders_url,
        )
        folder_ids, folder_meta = traverser.collect_folder_ids(root)
        self._folder_path_map = traverser.build_folder_path_map(folder_meta)

        # Step 2: Fetch tests for each folder
        # ALM REST: filter by parent-id (test folder id)
        # We batch this — one query per folder to keep queries simple
        all_tests: List[Dict[str, Any]] = []

        for folder_id in folder_ids:
            folder_tests = self.fetch_all(
                url=self.config.tests_url,
                query=f'{{parent-id["{folder_id}"]}}',
            )
            for t in folder_tests:
                t["folder_id"] = folder_id
                t["folder_path"] = self._folder_path_map.get(folder_id, folder_id)
            all_tests.extend(folder_tests)

        logger.info(
            f"TestCasesModule: {len(all_tests)} tests across "
            f"{len(folder_ids)} folders under '{root}'"
        )
        return all_tests, folder_meta

    def parse_entity(self, raw: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "id": self._val(raw, "id", ""),
            "name": self._val(raw, "name", ""),
            "description": self._val(raw, "description", ""),
            "status": self._val(raw, "status"),
            "type": self._val(raw, "subtype-id") or self._val(raw, "type"),
            "owner": self._val(raw, "owner"),
            "responsible": self._val(raw, "responsible"),
            "estimated_exec_time": self._val(raw, "estimated-exec-time"),
            "exec_date": self._val(raw, "exec-date"),
            "parent_folder_id": self._val(raw, "parent-id"),
            "vc_status": self._val(raw, "vc-status"),
            "created_at": self._val(raw, "creation-time"),
            "modified_at": self._val(raw, "last-modified"),
            # folder_id and folder_path are injected by fetch_from_folder()
        }
