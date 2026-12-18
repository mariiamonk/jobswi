from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.responses import JSONResponse

from app.api.v1.auth import router as auth_router
from app.api.v1.profiles import router as profiles_router
from app.api.v1.search_preferences import (
    router as search_preferences_router,
)
from app.api.v1.vacancies import router as vacancies_router
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1.areas import router as areas_router
from app.api.v1.admin import router as admin_router

app = FastAPI(title="Jobswi API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(profiles_router)
app.include_router(search_preferences_router)
app.include_router(vacancies_router)
app.include_router(areas_router)
app.include_router(admin_router)

@app.get("/")
def read_root():
    return {"message": "Jobswi is running!"}

# FastAPI validation details can contain the submitted password or reset token.
@app.exception_handler(RequestValidationError)
async def safe_validation_error(request: Request, exc: RequestValidationError):
    if request.url.path.startswith("/api/v1/auth/"):
        return JSONResponse(status_code=422, content={"detail": [
            {"loc": error["loc"], "msg": error["msg"], "type": error["type"]}
            for error in exc.errors()
        ]})
    return await request_validation_exception_handler(request, exc)
