import os
from django.http import HttpResponse


class SimpleCorsMiddleware:
    """
    Fallback CORS middleware when django-cors-headers is unavailable.
    Keeps local development unblocked.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method == "OPTIONS":
            response = HttpResponse(status=200)
        else:
            response = self.get_response(request)

        allow_all = os.getenv("CORS_ALLOW_ALL_ORIGINS", "true").lower() == "true"
        allowed_origins = {
            origin.strip()
            for origin in os.getenv(
                "CORS_ALLOWED_ORIGINS",
                "http://127.0.0.1:5500,http://localhost:5500",
            ).split(",")
            if origin.strip()
        }

        request_origin = request.headers.get("Origin", "")
        if allow_all:
            response["Access-Control-Allow-Origin"] = "*"
        elif request_origin and request_origin in allowed_origins:
            response["Access-Control-Allow-Origin"] = request_origin
            response["Vary"] = "Origin"

        response["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
        response["Access-Control-Allow-Headers"] = (
            "Accept, Accept-Encoding, Authorization, Content-Type, DNT, Origin, "
            "User-Agent, X-CSRFToken, X-Requested-With, X-Admin-Token"
        )
        response["Access-Control-Allow-Credentials"] = "true"
        return response
