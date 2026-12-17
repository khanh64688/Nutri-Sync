"""Translate application and framework errors into the meal API envelope."""

import logging
from collections.abc import Awaitable, Callable, Mapping

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.app.models.schemas import ApiErrorDetail, ApiErrorResponse

logger = logging.getLogger(__name__)

_HTTP_ERRORS = {
    400: ("bad_request", "Không thể đọc yêu cầu."),
    404: ("not_found", "Không tìm thấy tài nguyên."),
    405: ("method_not_allowed", "Phương thức yêu cầu không được hỗ trợ."),
    413: ("request_too_large", "Yêu cầu vượt giới hạn dung lượng."),
    415: ("unsupported_media_type", "Định dạng yêu cầu không được hỗ trợ."),
}


class ApiError(HTTPException):
    def __init__(self, status_code: int, code: str, message: str):
        self.error = ApiErrorDetail(code=code, message=message)
        super().__init__(status_code, detail=message)


def _response(status_code: int, error: ApiErrorDetail, headers: Mapping[str, str] | None = None) -> JSONResponse:
    return JSONResponse(ApiErrorResponse(error=error).model_dump(), status_code=status_code, headers=headers)


def register_error_handlers(app: FastAPI) -> None:
    @app.middleware("http")
    async def format_body_limit_error(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        response = await call_next(request)
        # The framework can emit a plain-text 413 before endpoint error handling.
        if response.status_code == 413 and response.headers.get("content-type", "").startswith("text/plain"):
            code, message = _HTTP_ERRORS[413]
            return _response(413, ApiErrorDetail(code=code, message=message))
        return response

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        if isinstance(exc, ApiError):
            return _response(exc.status_code, exc.error, exc.headers)
        code, message = _HTTP_ERRORS.get(exc.status_code, ("http_error", "Không thể xử lý yêu cầu."))
        return _response(exc.status_code, ApiErrorDetail(code=code, message=message), exc.headers)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        return _response(422, ApiErrorDetail(code="invalid_request", message="Dữ liệu gửi lên không hợp lệ."))

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.error("Unexpected API error: %s", type(exc).__name__)
        return _response(500, ApiErrorDetail(code="internal_error", message="Đã xảy ra lỗi. Vui lòng thử lại."))
