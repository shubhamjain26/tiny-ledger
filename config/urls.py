from django.conf import settings
from django.http import FileResponse
from django.urls import include, path, re_path


def _spa_index(_request, *args, **kwargs):
    return FileResponse(open(settings.BASE_DIR / "frontend_dist" / "index.html", "rb"))


urlpatterns = [
    path("api/v1/", include("ledger.api.urls")),
    re_path(r"^(?!api/).*$", _spa_index),
]
