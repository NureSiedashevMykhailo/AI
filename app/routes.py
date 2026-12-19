from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, HTTPException, Request, status
from fastapi import Path as FastAPIPath

from app import services
from app.schemas import (
    CommentCreate,
    CommentRead,
    IssueCreate,
    IssuePriority,
    IssueRead,
    IssueStatus,
    IssueStatusUpdate,
    IssueUpdate,
    TriageResponse,
    UserRead,
)
from app.services import IssueConflictError, IssueNotFoundError
from app.triage import run_triage

router = APIRouter()


def _get_db_path(request: Request) -> str | Path:
    return request.app.state.db_path


@router.get("/users", response_model=list[UserRead], status_code=status.HTTP_200_OK)
def list_users_endpoint(request: Request) -> list[UserRead]:
    return services.get_users(_get_db_path(request))


@router.post("/issues", response_model=IssueRead, status_code=status.HTTP_201_CREATED)
def create_issue_endpoint(payload: IssueCreate, request: Request) -> IssueRead:
    return services.create_issue(_get_db_path(request), payload)


@router.get("/issues", response_model=list[IssueRead], status_code=status.HTTP_200_OK)
def list_issues_endpoint(
    request: Request,
    status: IssueStatus | None = None,
    priority: IssuePriority | None = None,
) -> list[IssueRead]:
    return services.get_issues(_get_db_path(request), status=status, priority=priority)


@router.get("/issues/{id}", response_model=IssueRead, status_code=status.HTTP_200_OK)
def get_issue_endpoint(
    id: Annotated[int, FastAPIPath(gt=0)],
    request: Request,
) -> IssueRead:
    try:
        return services.get_issue(_get_db_path(request), id)
    except IssueNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.patch("/issues/{id}", response_model=IssueRead, status_code=status.HTTP_200_OK)
def update_issue_endpoint(
    id: Annotated[int, FastAPIPath(gt=0)],
    payload: IssueUpdate,
    request: Request,
) -> IssueRead:
    try:
        return services.update_issue(_get_db_path(request), id, payload)
    except IssueNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except IssueConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.patch(
    "/issues/{id}/status",
    response_model=IssueRead,
    status_code=status.HTTP_200_OK,
)
def update_issue_status_endpoint(
    id: Annotated[int, FastAPIPath(gt=0)],
    payload: IssueStatusUpdate,
    request: Request,
) -> IssueRead:
    try:
        return services.update_issue_status(_get_db_path(request), id, payload)
    except IssueNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except IssueConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.post(
    "/issues/{id}/comments",
    response_model=CommentRead,
    status_code=status.HTTP_201_CREATED,
)
def add_comment_endpoint(
    id: Annotated[int, FastAPIPath(gt=0)],
    payload: CommentCreate,
    request: Request,
) -> CommentRead:
    try:
        return services.add_comment(_get_db_path(request), id, payload)
    except IssueNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.get(
    "/issues/{id}/comments",
    response_model=list[CommentRead],
    status_code=status.HTTP_200_OK,
)
def list_comments_endpoint(
    id: Annotated[int, FastAPIPath(gt=0)],
    request: Request,
) -> list[CommentRead]:
    try:
        return services.get_comments(_get_db_path(request), id)
    except IssueNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.post(
    "/issues/{id}/triage",
    response_model=TriageResponse,
    status_code=status.HTTP_200_OK,
)
def triage_issue_endpoint(
    id: Annotated[int, FastAPIPath(gt=0)],
    request: Request,
) -> TriageResponse:
    try:
        issue = services.get_issue(_get_db_path(request), id)
    except IssueNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    result = run_triage(
        issue.id,
        issue.title,
        issue.description,
        config=request.app.state.triage_config,
        provider=request.app.state.triage_provider,
        cards=request.app.state.category_cards,
        classifier=request.app.state.triage_classifier,
    )
    return TriageResponse(
        issue_id=result.issue_id,
        suggestion=result.suggestion,
        source=result.source,
        fallback_used=result.fallback_used,
        error_code=result.error_code,
        needs_review=result.needs_review,
        retrieved_card_ids=result.retrieved_card_ids,
        latency_ms=result.latency_ms,
    )
