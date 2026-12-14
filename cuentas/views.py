from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth import views as auth_views
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST

from sudoku.demo import CLAVE_SESION, DURACION, borrar_demo, crear_demo, crear_partidas

from .forms import EntrarForm, RecuperarForm, RegistroForm


class EntrarView(auth_views.LoginView):
    template_name = "cuentas/entrar.html"
    authentication_form = EntrarForm
    redirect_authenticated_user = True


def registro(request):
    if request.user.is_authenticated:
        return redirect("inicio")
    form = RegistroForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        usuario = form.save()
        login(request, usuario, backend="cuentas.backends.EmailBackend")
        messages.success(request, f"¡Bienvenido, {usuario.first_name}! Elige una dificultad para empezar.")
        return redirect("inicio")
    return render(request, "cuentas/registro.html", {"form": form})


def demo(request):
    """GET muestra la entrada a la demo (no escribe nada); POST la empieza."""
    if request.demo_restante:
        return redirect("inicio")
    if request.method != "POST":
        return render(request, "cuentas/demo.html", {"auto": not request.user.is_authenticated})
    usuario = crear_demo()
    login(request, usuario, backend="cuentas.backends.EmailBackend")
    request.session[CLAVE_SESION] = (usuario.date_joined + DURACION).timestamp()
    return redirect("inicio")


@require_POST
def demo_reiniciar(request):
    """Vuelve a las partidas de ejemplo; el reloj sigue corriendo."""
    if request.demo_restante:
        crear_partidas(request.user)
    return redirect("inicio")


@require_POST
def demo_salir(request):
    borrar_demo(request.user)
    logout(request)
    return redirect("entrar")


def demo_terminada(request):
    if request.demo_restante:  # aún queda tiempo
        return redirect("inicio")
    return render(request, "cuentas/demo_terminada.html")


class RecuperarView(auth_views.PasswordResetView):
    template_name = "cuentas/recuperar.html"
    form_class = RecuperarForm
    email_template_name = "cuentas/email_recuperar.txt"
    subject_template_name = "cuentas/email_recuperar_asunto.txt"
    success_url = reverse_lazy("recuperar_enviado")


class RecuperarEnviadoView(auth_views.PasswordResetDoneView):
    template_name = "cuentas/recuperar_enviado.html"


class NuevaClaveView(auth_views.PasswordResetConfirmView):
    template_name = "cuentas/nueva_clave.html"
    success_url = reverse_lazy("clave_cambiada")


class ClaveCambiadaView(auth_views.PasswordResetCompleteView):
    template_name = "cuentas/clave_cambiada.html"
