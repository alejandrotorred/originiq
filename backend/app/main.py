"""FastAPI application factory. Routes stay thin; logic lives in app/services."""

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.api import (
    auth,
    cases,
    catalog,
    checklist,
    demo,
    documents,
    health,
    narrative,
    overview,
    report,
)
from app.api.deps import require_sign_in
from app.config import APP_DISPLAY_NAME, APP_VERSION, check_production_settings, get_settings
from app.middleware import add_middleware, configure_logging, error_body
from app.services.cases import CaseProblem
from app.services.checklist import ChecklistProblem
from app.services.demo import DemoProblem
from app.services.doc_extract import CorrectionError
from app.services.documents import DocumentProblem
from app.services.flags import FlagProblem
from app.services.imports import ImportProblem
from app.services.pdf_text import PdfError
from app.services.rate_limit import RateLimiter

API_PREFIX = "/api/v1"


def create_app() -> FastAPI:
    settings = get_settings()
    problems = check_production_settings(settings)
    if problems:
        # Fail closed: an unsafe deployment does not start at all.
        detail = " ".join(problems)
        raise RuntimeError(f"Unsafe settings for APP_ENV={settings.app_env}: {detail}")
    configure_logging()

    # The interactive API docs are for development only.
    dev = settings.app_env == "development"
    app = FastAPI(
        title=f"{APP_DISPLAY_NAME} API",
        version=APP_VERSION,
        docs_url="/docs" if dev else None,
        redoc_url=None,
        openapi_url="/openapi.json" if dev else None,
    )

    limiter = None
    if settings.rate_limits_enabled:
        limiter = RateLimiter(
            limits={
                "default": settings.rate_limit_default,
                "heavy": settings.rate_limit_heavy,
                "sign_in": settings.rate_limit_sign_in,
            }
        )
    add_middleware(app, limiter, settings.client_ip_header)
    # Added last, so it runs first: even 429 and 500 answers get CORS headers.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
        expose_headers=["Content-Disposition", "X-Request-ID", "Retry-After"],
    )

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
        body = error_body(f"http_{exc.status_code}", str(exc.detail), request=request)
        return JSONResponse(status_code=exc.status_code, content=body, headers=exc.headers)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=error_body(
                "validation_error", "Invalid request", {"errors": exc.errors()}, request
            ),
        )

    @app.exception_handler(ImportProblem)
    async def import_problem(request: Request, exc: ImportProblem) -> JSONResponse:
        # Committing twice or a data race is a conflict; a bad mapping is a bad request.
        status = 409 if exc.code in {"already_committed", "conflict"} else 400
        body = error_body(exc.code, str(exc), exc.details, request)
        return JSONResponse(status_code=status, content=body)

    @app.exception_handler(PdfError)
    async def pdf_error(request: Request, exc: PdfError) -> JSONResponse:
        body = error_body("invalid_pdf", str(exc), request=request)
        return JSONResponse(status_code=400, content=body)

    @app.exception_handler(CorrectionError)
    async def correction_error(request: Request, exc: CorrectionError) -> JSONResponse:
        body = error_body("invalid_value", str(exc), request=request)
        return JSONResponse(status_code=400, content=body)

    @app.exception_handler(DocumentProblem)
    async def document_problem(request: Request, exc: DocumentProblem) -> JSONResponse:
        body = error_body(exc.code, str(exc), request=request)
        return JSONResponse(status_code=400, content=body)

    @app.exception_handler(CaseProblem)
    async def case_problem(request: Request, exc: CaseProblem) -> JSONResponse:
        body = error_body(exc.code, str(exc), request=request)
        return JSONResponse(status_code=exc.status, content=body)

    @app.exception_handler(FlagProblem)
    async def flag_problem(request: Request, exc: FlagProblem) -> JSONResponse:
        body = error_body(exc.code, exc.message, request=request)
        return JSONResponse(status_code=exc.status, content=body)

    @app.exception_handler(DemoProblem)
    async def demo_problem(request: Request, exc: DemoProblem) -> JSONResponse:
        body = error_body("not_demo", str(exc), request=request)
        return JSONResponse(status_code=403, content=body)

    @app.exception_handler(ChecklistProblem)
    async def checklist_problem(request: Request, exc: ChecklistProblem) -> JSONResponse:
        body = error_body(exc.code, str(exc), request=request)
        return JSONResponse(status_code=exc.status, content=body)

    # Open to everyone: health (for the host's checks) and sign-in itself.
    app.include_router(health.router, prefix=API_PREFIX)
    app.include_router(auth.router, prefix=API_PREFIX)
    # Everything else needs a session token when an access code is configured.
    signed_in = [Depends(require_sign_in)]
    for module in (catalog, documents, cases, narrative, report, demo, overview, checklist):
        app.include_router(module.router, prefix=API_PREFIX, dependencies=signed_in)
    return app


app = create_app()
