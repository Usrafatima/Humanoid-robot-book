from fastapi import FastAPI
from backend.src.api.endpoints import router
from backend.src.api.middleware import LanguageMiddleware
from backend.src.db.database import engine
from backend.src.models import user as user_model

user_model.Base.metadata.create_all(bind=engine)

app = FastAPI()

app.add_middleware(LanguageMiddleware, default_language="en")
app.include_router(router)

@app.get("/")
def read_root():
    return {"Hello": "World"}
