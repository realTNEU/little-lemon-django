from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("restaurant.urls")),
    # Registration (POST /auth/users/), current user (/auth/users/me/)
    path("auth/", include("djoser.urls")),
    # Token login (POST /auth/token/login/) and logout (POST /auth/token/logout/)
    path("auth/", include("djoser.urls.authtoken")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
