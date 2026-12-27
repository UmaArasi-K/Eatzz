from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.domain.errors import DomainError, ErrorCode

HTTP_STATUS_BY_CODE = {
    ErrorCode.INVALID_CREDENTIALS: 401,
    ErrorCode.NOT_FOUND: 404,
    ErrorCode.INVALID_QUANTITY: 422,
    ErrorCode.ALLERGEN_BLOCKED: 422,
    ErrorCode.DIET_BLOCKED: 422,
}


def _domain_error_response(request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, DomainError)
    status_code = HTTP_STATUS_BY_CODE.get(error.code, 409)
    return JSONResponse(
        {"error": {"code": error.code.value, "message": error.message}},
        status_code=status_code,
        headers={"WWW-Authenticate": "Bearer"} if status_code == 401 else None,
    )


def _validation_error_response(request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, RequestValidationError)
    message = "; ".join(
        f"{'.'.join(str(part) for part in problem['loc'][1:]) or 'body'}: {problem['msg']}"
        for problem in error.errors()
    )
    return JSONResponse({"error": {"code": "VALIDATION_ERROR", "message": message}}, status_code=422)


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, _validation_error_response)
    app.add_exception_handler(DomainError, _domain_error_response)
