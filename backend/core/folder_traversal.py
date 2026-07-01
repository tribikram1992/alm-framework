"""
folder_traversal.py
BFS-based recursive folder traversal for ALM test-folders and requirement-folders.

ALM folder structure:
  - Each folder has: id, name, parent-id
  - Root folder has parent-id = null or "0"
  - Folders are fetched by parent-id to walk the tree

Strategy:
  1. Find the target root folder by name/path from config
  2. BFS: queue starts with root folder id
  3. For each folder, fetch child folders and queue them
  4. Collect all folder IDs visited
  5. Caller fetches entities filtered to those folder IDs

This avoids deep recursion and handles trees of arbitrary depth.
"""

import logging
from collections import deque
from typing import Dict, List, Optional, Tuple, Any

from core.config import ALMConfig
from core.session import ALMSession
from core.paginator import fetch_all_pages, fields_to_dict
from core.exceptions import ALMFolderError, ALMNotFoundError

logger = logging.getLogger(__name__)


class FolderTraverser:
    """
    Generic BFS traverser for any ALM folder type.

    Usage:
        traverser = FolderTraverser(session, config, folder_url="/test-folders")
        folder_ids = traverser.collect_folder_ids(root_folder_name="Sprint 1")
    """

    def __init__(
        self,
        session: ALMSession,
        config: ALMConfig,
        folder_base_url: str,
    ):
        self.session = session
        self.config = config
        self.folder_base_url = folder_base_url  # e.g. config.test_folders_url

    # ── Public API ────────────────────────────────────────────

    def collect_folder_ids(
        self,
        root_folder_name: str = "Root",
    ) -> Tuple[List[str], List[Dict[str, Any]]]:
        """
        Returns:
          - List of all folder IDs under (and including) the root
          - List of folder metadata dicts (id, name, parent_id, path)

        Raises ALMFolderError if root folder is not found.
        """
        logger.info(f"Starting folder traversal from root: '{root_folder_name}'")

        root_id, root_meta = self._find_root_folder(root_folder_name)

        # BFS
        visited_ids: List[str] = []
        folder_meta: List[Dict[str, Any]] = [root_meta]
        queue: deque = deque([root_id])

        while queue:
            current_id = queue.popleft()
            if current_id in visited_ids:
                continue

            visited_ids.append(current_id)
            logger.debug(f"  Traversing folder id={current_id}")

            # Fetch direct children of this folder
            children = self._fetch_children(current_id)
            for child in children:
                child_id = child.get("id")
                if child_id and child_id not in visited_ids:
                    queue.append(child_id)
                    folder_meta.append(child)

        logger.info(
            f"Folder traversal complete — "
            f"{len(visited_ids)} folders found under '{root_folder_name}'"
        )
        return visited_ids, folder_meta

    def build_folder_path_map(
        self, folder_meta: List[Dict[str, Any]]
    ) -> Dict[str, str]:
        """
        Builds a map of folder_id → full_path string for display.
        e.g. "1042" → "Root / Sprint 1 / Login Tests"
        """
        id_to_meta = {f["id"]: f for f in folder_meta}
        path_map: Dict[str, str] = {}

        for f in folder_meta:
            path_map[f["id"]] = self._build_path(f["id"], id_to_meta)

        return path_map

    # ── Internals ─────────────────────────────────────────────

    def _find_root_folder(
        self, root_name: str
    ) -> Tuple[str, Dict[str, Any]]:
        """
        Finds the root folder by name.
        If root_name == "Root", returns the top-level folder (parent-id is null/"0").
        Otherwise, searches for a folder with matching name.
        """
        if root_name.lower() == "root":
            # Fetch folders with no parent (top level)
            data = fetch_all_pages(
                session=self.session,
                url=self.folder_base_url,
                config=self.config,
                query='{parent-id[0]}',   # folders with no parent
                fields=["id", "name", "parent-id"],
            )
            # ALM sometimes returns the root as parent-id = "0" or null
            # Pick the first one, or whichever is actually the root
            if not data:
                # Fallback: fetch without filter, find the one with null/0 parent
                data = fetch_all_pages(
                    session=self.session,
                    url=self.folder_base_url,
                    config=self.config,
                    fields=["id", "name", "parent-id"],
                )
                data = [
                    f for f in data
                    if f.get("parent-id") in (None, "0", "")
                ]

            if not data:
                raise ALMFolderError(
                    "Could not locate the root folder. "
                    "Check ALM_TEST_ROOT_FOLDER or ALM_REQ_ROOT_FOLDER in .env"
                )

            folder = data[0]
            meta = {
                "id": folder["id"],
                "name": folder.get("name", "Root"),
                "parent_id": None,
                "path": folder.get("name", "Root"),
            }
            return folder["id"], meta

        else:
            # Search for folder by name
            data = fetch_all_pages(
                session=self.session,
                url=self.folder_base_url,
                config=self.config,
                query=f'{{name["{root_name}"]}}',
                fields=["id", "name", "parent-id"],
            )
            if not data:
                raise ALMFolderError(
                    f"Folder '{root_name}' not found in ALM. "
                    "Check ALM_TEST_ROOT_FOLDER or ALM_REQ_ROOT_FOLDER in .env — "
                    "the name must match exactly (case-sensitive)."
                )
            folder = data[0]
            meta = {
                "id": folder["id"],
                "name": folder.get("name", root_name),
                "parent_id": folder.get("parent-id"),
                "path": folder.get("name", root_name),
            }
            return folder["id"], meta

    def _fetch_children(self, parent_id: str) -> List[Dict[str, Any]]:
        """Fetches immediate child folders of the given parent folder ID."""
        try:
            raw = fetch_all_pages(
                session=self.session,
                url=self.folder_base_url,
                config=self.config,
                query=f'{{parent-id["{parent_id}"]}}',
                fields=["id", "name", "parent-id"],
            )
        except ALMNotFoundError:
            logger.debug(f"No children found for folder id={parent_id}")
            return []

        return [
            {
                "id": f["id"],
                "name": f.get("name", ""),
                "parent_id": f.get("parent-id"),
                "path": "",  # populated later by build_folder_path_map
            }
            for f in raw
            if f.get("id")
        ]

    def _build_path(
        self, folder_id: str, id_to_meta: Dict[str, Dict]
    ) -> str:
        """Walks up the parent chain to build a full path string."""
        parts = []
        current_id = folder_id
        visited = set()

        while current_id and current_id not in visited:
            visited.add(current_id)
            meta = id_to_meta.get(current_id)
            if not meta:
                break
            parts.append(meta.get("name", current_id))
            current_id = meta.get("parent_id")

        return " / ".join(reversed(parts))
