from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase
from django.urls import reverse


class CuentasTests(TestCase):
    def test_registro_crea_usuario_y_entra(self):
        r = self.client.post(reverse("registro"), {"nombre": "Ana", "email": "Ana@Example.com", "password": "unaclave-larga-9"})
        self.assertRedirects(r, reverse("inicio"))
        u = User.objects.get()
        self.assertEqual((u.email, u.first_name), ("ana@example.com", "Ana"))
        self.assertEqual(self.client.get(reverse("inicio")).status_code, 200)

    def test_registro_rechaza_email_repetido_y_clave_debil(self):
        User.objects.create_user("ana@example.com", "ana@example.com", "x-clave-larga-1")
        r = self.client.post(reverse("registro"), {"nombre": "Ana", "email": "ANA@example.com", "password": "12345678"})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Ya hay una cuenta con este email")
        self.assertEqual(User.objects.count(), 1)

    def test_entrar_con_email_sin_mayusculas(self):
        User.objects.create_user("ana@example.com", "ana@example.com", "clave-segura-123")
        r = self.client.post(reverse("entrar"), {"username": "ANA@example.com", "password": "clave-segura-123"})
        self.assertRedirects(r, reverse("inicio"))

    def test_entrar_mal(self):
        r = self.client.post(reverse("entrar"), {"username": "nadie@example.com", "password": "x"})
        self.assertContains(r, "no son correctos")

    def test_recuperar_envia_email(self):
        User.objects.create_user("ana@example.com", "ana@example.com", "clave-segura-123")
        r = self.client.post(reverse("recuperar"), {"email": "ana@example.com"})
        self.assertRedirects(r, reverse("recuperar_enviado"))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("/cuentas/recuperar/", mail.outbox[0].body)

    def test_salir(self):
        u = User.objects.create_user("ana@example.com", "ana@example.com", "clave-segura-123")
        self.client.force_login(u)
        self.assertRedirects(self.client.post(reverse("salir")), reverse("entrar"))


class DemoTests(TestCase):
    PUZZLE = "000260701680070090190004500820100040004602900050003028009300074040050036703018000"
    SOLUCION = "435269781682571493197834562826195347374682915951743628519326874248957136763418259"

    def setUp(self):
        from sudoku.models import Sudoku

        for nivel, n in (("facil", 8), ("media", 6), ("dificil", 2)):
            for _ in range(n):
                Sudoku.objects.create(
                    puzzle=self.PUZZLE, solucion=self.SOLUCION, huecos=self.PUZZLE.count("0"), dificultad=nivel
                )

    def empezar(self, cliente=None):
        r = (cliente or self.client).post(reverse("demo"))
        self.assertRedirects(r, reverse("inicio"))
        return User.objects.order_by("-pk").first()

    def caducar(self):
        sesion = self.client.session
        sesion["demo_hasta"] -= 16 * 60
        sesion.save()

    def test_el_get_no_crea_nada(self):
        r = self.client.get("/?demo=1", follow=True)
        self.assertContains(r, "Empezar la demo")
        self.assertEqual(User.objects.count(), 0)

    def test_empieza_con_partidas_y_reloj(self):
        from sudoku import estadisticas
        from sudoku.models import Partida

        u = self.empezar()
        self.assertFalse(u.is_staff or u.is_superuser or u.has_usable_password())
        self.assertEqual(u.partidas.filter(estado=Partida.GANADA).count(), 10)
        self.assertEqual(u.partidas.filter(estado=Partida.EN_CURSO).count(), 1)
        self.assertGreaterEqual(estadisticas.resumen(u)["racha"], 10)
        r = self.client.get(reverse("inicio"))
        self.assertContains(r, "Modo demo")
        self.assertContains(r, 'data-segundos="900"')

    def test_cada_visitante_tiene_la_suya(self):
        from django.test import Client

        uno, dos = self.empezar(), self.empezar(Client())
        self.assertNotEqual(uno.pk, dos.pk)
        r = self.client.post(reverse("api_pista", args=[dos.partidas.first().pk]), "{}", content_type="application/json")
        self.assertEqual(r.status_code, 404)

    def test_recargar_no_reinicia_el_reloj(self):
        self.empezar()
        hasta = self.client.session["demo_hasta"]
        self.assertRedirects(self.client.get("/?demo=1"), "/")
        self.assertEqual(self.client.session["demo_hasta"], hasta)
        self.assertEqual(User.objects.count(), 1)

    def test_al_acabarse_el_tiempo_se_borra_y_avisa(self):
        self.empezar()
        self.caducar()
        r = self.client.get(reverse("inicio"))
        self.assertRedirects(r, reverse("demo_terminada"))
        self.assertEqual(User.objects.count(), 0)
        self.assertContains(self.client.get(reverse("demo_terminada")), "Volver a probar")

    def test_si_otra_visita_la_borro_tambien_avisa(self):
        self.empezar().delete()
        self.assertRedirects(self.client.get(reverse("inicio")), reverse("demo_terminada"))

    def test_empezar_otra_limpia_las_caducadas_y_la_compartida(self):
        from datetime import timedelta

        from django.test import Client
        from django.utils import timezone

        vieja = self.empezar()
        User.objects.filter(pk=vieja.pk).update(date_joined=timezone.now() - timedelta(minutes=20))
        User.objects.create_user("demo", "demo@example.com", "demo-sudoku")
        real = User.objects.create_user("demo-ana@example.com", "demo-ana@example.com", "clave-segura-123")
        nueva = self.empezar(Client())
        self.assertEqual(set(User.objects.values_list("pk", flat=True)), {real.pk, nueva.pk})

    def test_reiniciar_y_salir(self):
        u = self.empezar()
        u.partidas.all().delete()
        self.client.post(reverse("demo_reiniciar"))
        self.assertEqual(u.partidas.count(), 12)
        self.assertRedirects(self.client.post(reverse("demo_salir")), reverse("entrar"))
        self.assertEqual(User.objects.count(), 0)

    def test_quien_tiene_cuenta_no_la_pierde(self):
        ana = User.objects.create_user("ana@example.com", "ana@example.com", "clave-segura-123")
        self.client.force_login(ana)
        r = self.client.get("/?demo=1")
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, "Modo demo")

    def test_no_se_puede_registrar_con_el_dominio_de_la_demo(self):
        r = self.client.post(reverse("registro"), {"nombre": "X", "email": "demo-x@demo.invalid", "password": "unaclave-larga-9"})
        self.assertContains(r, "Usa un email real")
        self.assertEqual(User.objects.count(), 0)
