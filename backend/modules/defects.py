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
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

_DEFECT_FIELDS = [
    "actual-fix-time",
    "attachment",
    "closing-date",
    "closing-version",
    "creation-time",
    "cycle-id",
    "cycle-reference",
    "description",
    "detected-by",
    "detected-in-rcyc",
    "detected-in-rel",
    "detection-version",
    "dev-comments",
    "environment",
    "estimated-fix-time",
    "extended-reference",
    "has-change",
    "has-linkage",
    "has-others-linkage",
    "id",
    "last-modified",
    "name",
    "owner",
    "planned-closing-ver",
    "priority",
    "project",
    "reproducible",
    "request-id",
    "request-note",
    "request-server",
    "request-type",
    "responsible-team",
    "run-reference",
    "severity",
    "status",
    "step-reference",
    "subject",
    "target-rcyc",
    "target-rel",
    "test-reference",
    "to-mail",
    "user-template-01",
    "user-template-02",
    "user-template-03",
    "user-template-04",
    "user-template-05",
    "user-template-06",
    "user-template-07",
    "user-template-08",
    "user-template-09",
    "user-template-10",
    "user-template-80",
    "user-template-90",
    "user-template-94",
    "user-template-95",
    "user-template-96",
    "user-template-97",
    "user-template-98",
    "ver-stamp",
]

def _strip_html(text: Optional[str])->str:
        if not text:
            return ""
        BLOCK_TAGS = {"p", "div","br","li", "tr","h1","h2","h3","h4","h5","h6","blockquote","pre"}
        TAB_TAGS={"td","th"}
        soup = BeautifulSoup(text,"html.parser")
        for tag in soup.find_all(BLOCK_TAGS):
             tag.insert_before("\n")
        for tag in soup.find_all(TAB_TAGS):
             tag.insert_before("\t")
        result = soup.get_text(separator="")
        lines=[" ".join(line.split()) for line in result.splitlines()]
        lines = [l for l in lines if l.strip()]
        return "\n".join(lines).replace("\xa0"," ")
        # return BeautifulSoup(text,"html.parser").get_text(separator="\n", strip=True)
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
            "actual_fix_time": self._val(raw, "actual-fix-time"),
            "attachment": self._val(raw, "attachment"),
            "closing_date": self._val(raw, "closing-date"),
            "closing_version": self._val(raw, "closing-version"),
            "creation_time": self._val(raw, "creation-time"),
            "cycle_id": self._val(raw, "cycle-id"),
            "cycle_reference": self._val(raw, "cycle-reference"),
            "description": _strip_html( self._val(raw, "description")),
            "detected_by": self._val(raw, "detected-by"),
            "detected_in_rcyc": self._val(raw, "detected-in-rcyc"),
            "detected_in_rel": self._val(raw, "detected-in-rel"),
            "detection_version": self._val(raw, "detection-version"),
            "dev_comments": self._val(raw, "dev-comments"),
            "environment": self._val(raw, "environment"),
            "estimated_fix_time": self._val(raw, "estimated-fix-time"),
            "extended_reference": self._val(raw, "extended-reference"),
            "has_change": self._val(raw, "has-change"),
            "has_linkage": self._val(raw, "has-linkage"),
            "has_others_linkage": self._val(raw, "has-others-linkage"),
            "id": self._val(raw, "id"),
            "last_modified": self._val(raw, "last-modified"),
            "name": self._val(raw, "name"),
            "owner": self._val(raw, "owner"),
            "planned_closing_ver": self._val(raw, "planned-closing-ver"),
            "priority": self._val(raw, "priority"),
            "project": self._val(raw, "project"),
            "reproducible": self._val(raw, "reproducible"),
            "request_id": self._val(raw, "request-id"),
            "request_note": self._val(raw, "request-note"),
            "request_server": self._val(raw, "request-server"),
            "request_type": self._val(raw, "request-type"),
            "responsible_team": self._val(raw, "responsible-team"),
            "run_reference": self._val(raw, "run-reference"),
            "severity": self._val(raw, "severity"),
            "status": self._val(raw, "status"),
            "step_reference": self._val(raw, "step-reference"),
            "subject": self._val(raw, "subject"),
            "target_rcyc": self._val(raw, "target-rcyc"),
            "target_rel": self._val(raw, "target-rel"),
            "test_reference": self._val(raw, "test-reference"),
            "to_mail": self._val(raw, "to-mail"),
            "user_template_01": self._val(raw, "user-template-01"),
            "user_template_02": self._val(raw, "user-template-02"),
            "user_template_03": self._val(raw, "user-template-03"),
            "user_template_04": self._val(raw, "user-template-04"),
            "user_template_05": self._val(raw, "user-template-05"),
            "user_template_06": self._val(raw, "user-template-06"),
            "user_template_07": self._val(raw, "user-template-07"),
            "user_template_08": self._val(raw, "user-template-08"),
            "user_template_09": self._val(raw, "user-template-09"),
            "user_template_10": self._val(raw, "user-template-10"),
            "user_template_80": self._val(raw, "user-template-80"),
            "user_template_90": self._val(raw, "user-template-90"),
            "user_template_94": self._val(raw, "user-template-94"),
            "user_template_95": self._val(raw, "user-template-95"),
            "user_template_96": self._val(raw, "user-template-96"),
            "user_template_97": self._val(raw, "user-template-97"),
            "user_template_98": self._val(raw, "user-template-98"),
            "ver_stamp": self._val(raw, "ver-stamp"),
        }
