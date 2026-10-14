from fastapi import FastAPI
from app.api.v1.auth import router as auth_router


app = FastAPI(title="Jobswi API")

app.include_router(auth_router)


@app.get("/")
def read_root():
    return {"message": "Jobswi is running!"}
