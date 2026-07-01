"""
paginator.py
ALM REST uses 1-based start-index pagination with page-size.

Response shape:
  {
    "TotalResults": 350,
    "entities": [ { "Fields": [...], "Type": "..." }, ... ]
  }

We flatten Fields arrays into dicts here so modules
work with clean { field_name: value } dicts.
"""

import logging
from typing import Any, Dict, Generator, List, Optional

from core.config import ALMConfig
from core.exceptions import ALMPaginationError

logger = logging.getLogger(__name__)


def _fields_to_dict(entity: Dict) -> Dict[str, Any]:
    """
    Converts ALM's verbose field format:
      { "Name": "id", "values": [{"value": "42"}] }
    into a flat dict:
      { "id": "42" }
    Multi-value fields become lists.
    """
    result: Dict[str, Any] = {}
    for field in entity.get("Fields", []):
        name = field.get("Name", "")
        values = field.get("values", [])
        if not values:
            result[name] = None
        elif len(values) == 1:
            result[name] = values[0].get("value")
        else:
            result[name] = [v.get("value") for v in values]
    result["_type"] = entity.get("Type", "")
    return result


def fetch_all_pages(
    session,
    url: str,
    config: ALMConfig,
    extra_params: Optional[Dict] = None,
    fields: Optional[List[str]] = None,
    query: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    Fetches all pages for a given ALM REST collection URL.
    Returns a flat list of field-flattened entity dicts.
    """
    all_entities: List[Dict[str, Any]] = []
    start_index = 1
    page_size = config.page_size
    page = 0

    params: Dict[str, Any] = {
        "page-size": page_size,
        "start-index": start_index,
    }
    if fields:
        params["fields"] = ",".join(fields)
    if query:
        params["query"] = query
    if extra_params:
        params.update(extra_params)

    while page < config.max_pages:
        params["start-index"] = start_index
        logger.debug(f"Fetching page {page + 1} — start-index={start_index}, url={url}")

        data = session.get(url, params=params)

        # Handle raw XML fallback (shouldn't normally occur)
        if "_raw" in data:
            raise ALMPaginationError(
                f"Server returned XML instead of JSON at {url}. "
                "Ensure your ALM project supports JSON responses."
            )

        total = int(data.get("TotalResults", 0))
        entities_raw = data.get("entities", [])

        if not isinstance(entities_raw, list):
            raise ALMPaginationError(
                f"Unexpected response at {url}: 'entities' is not a list"
            )

        entities = [_fields_to_dict(e) for e in entities_raw]
        all_entities.extend(entities)

        logger.debug(
            f"  Page {page + 1}: got {len(entities)} entities "
            f"({len(all_entities)}/{total} total)"
        )

        # Stop when we have everything
        if len(all_entities) >= total or not entities:
            break

        start_index += page_size
        page += 1

    if page >= config.max_pages:
        logger.warning(
            f"Hit max_pages cap ({config.max_pages}) at {url}. "
            f"Fetched {len(all_entities)} entities. "
            "Increase ALM_MAX_PAGES in .env if records are being truncated."
        )

    return all_entities


# Re-export for modules that just need the field flattener
fields_to_dict = _fields_to_dict
