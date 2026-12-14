"""Controla el reloj de la demo y el enlace ?demo=1."""
from django.contrib.auth import logout
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone

from .demo import CLAVE_SESION, borrar_demo, es_demo


def demo_middleware(get_response):
    def middleware(request):
        hasta = request.session.get(CLAVE_SESION)
        request.demo_restante = None
        if hasta is not None:
            restante = hasta - timezone.now().timestamp()
            # Sin usuario: otra visita ya borró esta demo caducada
            if restante <= 0 or not es_demo(request.user):
                borrar_demo(request.user)
                logout(request)
                return redirect("demo_terminada")
            request.demo_restante = int(restante) + 1

        if request.method == "GET" and request.GET.get("demo") == "1":
            if request.demo_restante:  # recargar no reinicia el reloj
                return redirect(request.path)
            if not request.user.is_authenticated:
                if request.path != reverse("demo"):
                    return redirect("demo")

        return get_response(request)

    return middleware
