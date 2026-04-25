from __future__ import annotations

import html
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.dependencies import get_db, get_repository_service


router = APIRouter(tags=["pages"])
TEMPLATES_DIR = Path(__file__).resolve().parents[1] / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


def _render_or_fallback(
    request: Request,
    template_name: str,
    context: dict,
    fallback_html: str,
) -> HTMLResponse:
    template_path = TEMPLATES_DIR / template_name
    if template_path.exists():
        return templates.TemplateResponse(
            request=request,
            name=template_name,
            context=context,
        )
    return HTMLResponse(fallback_html)


@router.get("/", response_class=HTMLResponse)
def home(
    request: Request,
    db: Session = Depends(get_db),
    repository_service=Depends(get_repository_service),
):
    directions = repository_service.list_directions_with_counts(db)
    latest_sync = repository_service.get_latest_sync_run(db)
    repositories = repository_service.list_repositories(db, page=1, page_size=10, base_url=str(request.base_url).rstrip("/"))

    items_html = "".join(
        f"<li><a href='/repositories/{item.id}'>{html.escape(item.full_name)}</a> - ⭐ {item.stars}</li>"
        for item in repositories.items
    )
    directions_html = "".join(
        f"<li><a href='/directions/{item.slug}'>{html.escape(item.name)}</a> ({item.repository_count})</li>"
        for item in directions
    )
    sync_text = latest_sync.status if latest_sync else "never"

    fallback_html = f"""
    <html>
      <body>
        <h1>GitHub TechRadar</h1>
        <p>Latest sync status: {html.escape(sync_text)}</p>
        <h2>Directions</h2>
        <ul>{directions_html}</ul>
        <h2>Recent repositories</h2>
        <ul>{items_html}</ul>
      </body>
    </html>
    """
    return _render_or_fallback(
        request,
        "index.html",
        {"request": request, "directions": directions, "latest_sync": latest_sync, "repositories": repositories.items},
        fallback_html,
    )


@router.get("/directions", response_class=HTMLResponse)
def directions_page(
    request: Request,
    db: Session = Depends(get_db),
    repository_service=Depends(get_repository_service),
):
    directions = repository_service.list_directions_with_counts(db)
    fallback_html = "<html><body><h1>Directions</h1><ul>{}</ul></body></html>".format(
        "".join(
            f"<li><a href='/directions/{item.slug}'>{html.escape(item.name)}</a> ({item.repository_count})</li>"
            for item in directions
        )
    )
    return _render_or_fallback(
        request,
        "directions.html",
        {"request": request, "directions": directions},
        fallback_html,
    )


@router.get("/directions/{slug}", response_class=HTMLResponse)
def direction_detail_page(
    slug: str,
    request: Request,
    db: Session = Depends(get_db),
    repository_service=Depends(get_repository_service),
):
    directions = repository_service.list_directions_with_counts(db)
    direction = next((item for item in directions if item.slug == slug), None)
    if direction is None:
        raise HTTPException(status_code=404, detail="Direction not found")

    repositories = repository_service.list_repositories(
        db,
        direction_slug=slug,
        page=1,
        page_size=50,
        base_url=str(request.base_url).rstrip("/"),
    )
    fallback_html = "<html><body><h1>{}</h1><ul>{}</ul></body></html>".format(
        html.escape(direction.name),
        "".join(
            f"<li><a href='/repositories/{item.id}'>{html.escape(item.full_name)}</a> - ⭐ {item.stars}</li>"
            for item in repositories.items
        ),
    )
    return _render_or_fallback(
        request,
        "direction_detail.html",
        {"request": request, "direction": direction, "repositories": repositories.items},
        fallback_html,
    )


@router.get("/repositories/{repo_id}", response_class=HTMLResponse)
def repository_detail_page(
    repo_id: int,
    request: Request,
    db: Session = Depends(get_db),
    repository_service=Depends(get_repository_service),
):
    repository = repository_service.get_repository_detail(db, repo_id, base_url=str(request.base_url).rstrip("/"))
    if repository is None:
        raise HTTPException(status_code=404, detail="Repository not found")

    directions_html = "".join(f"<li>{html.escape(item.name)}</li>" for item in repository.directions)
    summary_html = html.escape(repository.summary.summary_text) if repository.summary else "No summary yet."
    fallback_html = f"""
    <html>
      <body>
        <h1>{html.escape(repository.full_name)}</h1>
        <p>{html.escape(repository.description or '')}</p>
        <p><a href='{html.escape(repository.html_url)}' target='_blank'>GitHub</a></p>
        <h2>Directions</h2>
        <ul>{directions_html}</ul>
        <h2>Summary</h2>
        <p>{summary_html}</p>
      </body>
    </html>
    """
    return _render_or_fallback(
        request,
        "repository_detail.html",
        {"request": request, "repository": repository},
        fallback_html,
    )


@router.get("/sync-runs", response_class=HTMLResponse)
def sync_runs_page(
    request: Request,
    db: Session = Depends(get_db),
    repository_service=Depends(get_repository_service),
):
    sync_runs = repository_service.list_sync_runs(db)
    fallback_html = "<html><body><h1>Sync Runs</h1><ul>{}</ul></body></html>".format(
        "".join(
            f"<li>#{item.id} - {html.escape(item.status)} - fetched {item.total_fetched}</li>"
            for item in sync_runs
        )
    )
    return _render_or_fallback(
        request,
        "sync_runs.html",
        {"request": request, "sync_runs": sync_runs},
        fallback_html,
    )
