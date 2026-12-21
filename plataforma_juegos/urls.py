from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView

admin.site.site_header = "Sudoku · Administración"
admin.site.site_title = "Sudoku"

urlpatterns = [
    # Instalación como app: el service worker tiene que colgar de la raíz para controlar todo el sitio
    path(
        "manifest.webmanifest",
        TemplateView.as_view(template_name="pwa/manifest.webmanifest", content_type="application/manifest+json"),
        name="manifest",
    ),
    path("sw.js", TemplateView.as_view(template_name="pwa/sw.js", content_type="application/javascript"), name="sw"),
    path("admin/", admin.site.urls),
    path("cuentas/", include("cuentas.urls")),
    path("", include("sudoku.urls")),
]
