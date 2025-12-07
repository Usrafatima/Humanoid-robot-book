from starlette.config import Config

config = Config(".env")

GOOGLE_CLIENT_ID = config("GOOGLE_CLIENT_ID", cast=str, default="")
GOOGLE_CLIENT_SECRET = config("GOOGLE_CLIENT_SECRET", cast=str, default="")
SECRET_KEY = config("SECRET_KEY", cast=str, default="super-secret")
