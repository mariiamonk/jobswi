from fastapi import FastAPI

from app.api.v1.auth import router as auth_router
from app.api.v1.profiles import router as profiles_router
from app.api.v1.search_preferences import (
    router as search_preferences_router,
)
from app.api.v1.vacancies import router as vacancies_router


app = FastAPI(title="Jobswi API")

app.include_router(auth_router)
app.include_router(profiles_router)
app.include_router(search_preferences_router)
app.include_router(vacancies_router)

@app.get("/")
def read_root():
    return {"message": "Jobswi is running!"}
