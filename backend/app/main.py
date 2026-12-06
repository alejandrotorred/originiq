"""FastAPI application factory. Routes stay thin; logic lives in app/services."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.api import cases, catalog, demo, documents, health, narrative, report
from app.config import APP_DISPLAY_NAME, APP_VERSION, get_settings
from app.services.cases import CaseProblem
from app.services.demo import DemoProblem
from app.services.doc_extract import CorrectionError
from app.services.documents import DocumentProblem
from app.services.flags import FlagProblem
from app.services.imports import ImportProblem
from app.services.pdf_text import PdfError

API_PREFIX = "/api/v1"


def error_body(code: str, message: str, details: object | None = None) -> dict:
    return {"error": {"code": code, "message": message, "details": details or {}}}


def create_app() -> FastAPI:
    app = FastAPI(title=f"{APP_DISPLAY_NAME} API", version=APP_VERSION)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=get_settings().cors_origin_list,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(HTTPException)
    async def http_error(_: Request, exc: HTTPException) -> JSONResponse:
        body = error_body(f"http_{exc.status_code}", str(exc.detail))
        return JSONResponse(status_code=exc.status_code, content=body)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=error_body("validation_error", "Invalid request", {"errors": exc.errors()}),
        )

    @app.exception_handler(ImportProblem)
    async def import_problem(_: Request, exc: ImportProblem) -> JSONResponse:
        # Committing twice or a data race is a conflict; a bad mapping is a bad request.
        status = 409 if exc.code in {"already_committed", "conflict"} else 400
        return JSONResponse(status_code=status, content=error_body(exc.code, str(exc), exc.details))

    @app.exception_handler(PdfError)
    async def pdf_error(_: Request, exc: PdfError) -> JSONResponse:
        return JSONResponse(status_code=400, content=error_body("invalid_pdf", str(exc)))

    @app.exception_handler(CorrectionError)
    async def correction_error(_: Request, exc: CorrectionError) -> JSONResponse:
        return JSONResponse(status_code=400, content=error_body("invalid_value", str(exc)))

    @app.exception_handler(DocumentProblem)
    async def document_problem(_: Request, exc: DocumentProblem) -> JSONResponse:
        return JSONResponse(status_code=400, content=error_body(exc.code, str(exc)))

    @app.exception_handler(CaseProblem)
    async def case_problem(_: Request, exc: CaseProblem) -> JSONResponse:
        return JSONResponse(status_code=exc.status, content=error_body(exc.code, str(exc)))

    @app.exception_handler(FlagProblem)
    async def flag_problem(_: Request, exc: FlagProblem) -> JSONResponse:
        return JSONResponse(status_code=exc.status, content=error_body(exc.code, exc.message))

    @app.exception_handler(DemoProblem)
    async def demo_problem(_: Request, exc: DemoProblem) -> JSONResponse:
        return JSONResponse(status_code=403, content=error_body("not_demo", str(exc)))

    app.include_router(health.router, prefix=API_PREFIX)
    app.include_router(catalog.router, prefix=API_PREFIX)
    app.include_router(documents.router, prefix=API_PREFIX)
    app.include_router(cases.router, prefix=API_PREFIX)
    app.include_router(narrative.router, prefix=API_PREFIX)
    app.include_router(report.router, prefix=API_PREFIX)
    app.include_router(demo.router, prefix=API_PREFIX)
    return app


app = create_app()
