from fastapi import APIRouter

from .jira import router as jira_router
from .sprint_tickets import router as sprint_tickets_router  # ← NOUVEAU
from .sprints import router as sprints_router

router = APIRouter()
router.include_router(jira_router)
router.include_router(sprints_router)
router.include_router(sprint_tickets_router)  # ← NOUVEAU