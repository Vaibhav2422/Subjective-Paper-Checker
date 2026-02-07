"""
API v1 router
"""
from fastapi import APIRouter

from app.api.v1.endpoints import rubrics, answer_sheets, evaluations, results

api_router = APIRouter()

api_router.include_router(rubrics.router, prefix="/rubrics", tags=["rubrics"])
api_router.include_router(answer_sheets.router, prefix="/answer-sheets", tags=["answer-sheets"])
api_router.include_router(evaluations.router, prefix="/evaluations", tags=["evaluations"])
api_router.include_router(results.router, prefix="/results", tags=["results"])