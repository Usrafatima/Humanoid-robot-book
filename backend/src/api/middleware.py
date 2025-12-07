from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

class LanguageMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp, default_language: str = "en"):
        super().__init__(app)
        self.default_language = default_language

    async def dispatch(self, request: Request, call_next):
        # Check for language in query parameter
        lang_param = request.query_params.get("lang")
        if lang_param:
            request.state.language = lang_param
        else:
            # Check for language in X-Language header
            lang_header = request.headers.get("X-Language")
            if lang_header:
                request.state.language = lang_header
            else:
                request.state.language = self.default_language
        
        response = await call_next(request)
        return response
