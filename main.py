from fastapi import FastAPI


app = FastAPI(title="Jobswi API")


@app.get("/")
def read_root():
    return {"message": "Jobswi is running!"}
