import os

from django.http import JsonResponse
from django.urls import include, path


def root_health(_request):
    return JsonResponse(
        {
            "success": True,
            "data": {
                "message": "AI forum backend is running",
                "api": "/api/",
            },
        },
        json_dumps_params={"ensure_ascii": False},
    )


urlpatterns = [
    path("", root_health),
    path("api/", include("forum_api.urls")),
]

if os.getenv("ENABLE_DJANGO_ADMIN", "false").lower() == "true":
    from django.contrib import admin

    urlpatterns.append(path("debug-admin/", admin.site.urls))
