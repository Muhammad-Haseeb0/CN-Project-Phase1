import logging
import socket

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from Bugs import make_bug_router
from Network import connection_type, server_ip
from Schemas import ErrorDetail, Failure, HealthOut, Success, WhoAmIOut
from auth import get_current_user, router as auth_router
from database import Base, engine, get_db
from models import BugReport
from security import decrypt_contact, encrypt_contact

logger = logging.getLogger(__name__)


def error_response(status, message, fields=None, headers=None):
    error = Failure(error=ErrorDetail(message=message, fields=fields))
    return JSONResponse(error.model_dump(), status_code=status, headers=headers)


def create_app(*, db_engine=None):
    app = FastAPI(title="Bug Report Portal", responses={400: {"model": Failure}, "4XX": {"model": Failure}, 500: {"model": Failure}})

    @app.exception_handler(RequestValidationError)
    async def invalid_input(request, exc):
        fields = [".".join(map(str, item["loc"])) for item in exc.errors()]
        return error_response(400, "Invalid request", fields)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request, exc):
        message = exc.detail if isinstance(exc.detail, str) else "Request failed"
        return error_response(exc.status_code, message, headers=exc.headers)

    @app.exception_handler(Exception)
    async def unexpected_error(request, exc):
        logger.error("Unexpected error on %s (%s)", request.url.path, type(exc).__name__)
        return error_response(500, "Internal server error")

    @app.get("/api/v1/health", response_model=Success[HealthOut])
    def health():
        database = False
        if db_engine is not None:
            from sqlalchemy import select
            from sqlalchemy.exc import SQLAlchemyError

            try:
                with db_engine.connect() as connection:
                    connection.execute(select(1))
                database = True
            except SQLAlchemyError:
                logger.warning("Database reachability check failed")
        return Success(data=HealthOut(hostname=socket.gethostname(), ip=server_ip(), database=database))

    @app.get("/api/v1/whoami", response_model=Success[WhoAmIOut])
    def whoami(request: Request):
        if request.client is None:
            raise HTTPException(400, "Client IP is unavailable")
        client_ip = request.client.host
        host_ip = server_ip()
        return Success(data=WhoAmIOut(
            client_ip=client_ip,
            server_ip=host_ip,
            connection=connection_type(client_ip, host_ip),
        ))

    # attach auth routes (/register, /login)
    app.include_router(auth_router)

    # attach haseeb's bug routes with our db, auth, and fernet functions
    bug_router = make_bug_router(
        BugReport=BugReport,
        get_db=get_db,
        get_current_user=get_current_user,
        encrypt_contact=encrypt_contact,
        decrypt_contact=decrypt_contact,
    )
    app.include_router(bug_router)

    return app


# create postgres tables if they don't exist yet
Base.metadata.create_all(bind=engine)

app = create_app(db_engine=engine)