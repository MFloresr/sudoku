from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("entrar/", views.EntrarView.as_view(), name="entrar"),
    path("registro/", views.registro, name="registro"),
    path("demo/", views.demo, name="demo"),
    path("demo/reiniciar/", views.demo_reiniciar, name="demo_reiniciar"),
    path("demo/salir/", views.demo_salir, name="demo_salir"),
    path("demo/terminada/", views.demo_terminada, name="demo_terminada"),
    path("salir/", auth_views.LogoutView.as_view(), name="salir"),
    path("recuperar/", views.RecuperarView.as_view(), name="recuperar"),
    path("recuperar/enviado/", views.RecuperarEnviadoView.as_view(), name="recuperar_enviado"),
    path("recuperar/<uidb64>/<token>/", views.NuevaClaveView.as_view(), name="password_reset_confirm"),
    path("recuperar/hecho/", views.ClaveCambiadaView.as_view(), name="clave_cambiada"),
]
