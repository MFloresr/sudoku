"""
Demo de 15 minutos.

Cada visitante recibe su propio usuario temporal con partidas ficticias, así nadie ve las
jugadas de otro y la solución sigue sin salir del servidor. El usuario se borra al salir o al
acabarse el tiempo; los abandonados se borran cuando alguien empieza otra demo.
"""
import random
import uuid
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from .models import Partida, Sudoku

DURACION = timedelta(minutes=15)
# Dominio reservado: no puede existir y el registro lo rechaza
DOMINIO = "@demo.invalid"
PREFIJO = "demo-"
MAXIMO = 200  # demos abiertas a la vez
CLAVE_SESION = "demo_hasta"

# (dificultad, número de partidas ganadas, rango de segundos)
GANADAS = [
    (Sudoku.FACIL, 6, (300, 720)),
    (Sudoku.MEDIA, 3, (780, 1260)),
    (Sudoku.DIFICIL, 1, (1500, 1800)),
]


def es_demo(user):
    return bool(
        user and user.is_authenticated
        and user.username.startswith(PREFIJO) and user.email.endswith(DOMINIO)
    )


def _demos():
    return get_user_model().objects.filter(username__startswith=PREFIJO, email__endswith=DOMINIO)


def borrar_demo(user):
    if es_demo(user):
        user.delete()  # sus partidas caen en cascada


def limpiar_demos():
    """Borra las demos caducadas, las que pasan del máximo y la antigua cuenta demo compartida."""
    _demos().filter(date_joined__lt=timezone.now() - DURACION).delete()
    sobran = list(_demos().order_by("-date_joined").values_list("pk", flat=True)[MAXIMO - 1:])
    if sobran:
        get_user_model().objects.filter(pk__in=sobran).delete()
    get_user_model().objects.filter(username="demo", email="demo@example.com").delete()


def _rellenar(sudoku, fraccion, azar):
    """Tablero del enunciado con una parte de los huecos ya resueltos (números correctos)."""
    huecos = [i for i, v in enumerate(sudoku.puzzle) if v == "0"]
    puestos = set(azar.sample(huecos, int(len(huecos) * fraccion)))
    return "".join(sudoku.solucion[i] if i in puestos else v for i, v in enumerate(sudoku.puzzle))


@transaction.atomic
def crear_demo():
    """Usuario temporal nuevo con sus partidas ficticias."""
    limpiar_demos()
    nombre = PREFIJO + uuid.uuid4().hex[:12]
    user = get_user_model()(username=nombre, email=nombre + DOMINIO, first_name="Demo")
    user.set_unusable_password()
    user.save()
    crear_partidas(user)
    return user


@transaction.atomic
def crear_partidas(user):
    """Borra las partidas de una demo y las vuelve a generar."""
    Partida.objects.filter(usuario=user).delete()

    # Las mismas partidas durante todo el día, distintas de un día a otro
    ahora = timezone.now()
    azar = random.Random(timezone.localdate().toordinal())
    usados = set()
    partidas, inicios = [], []

    def elegir(dificultad):
        ids = list(Sudoku.objects.filter(dificultad=dificultad).exclude(pk__in=usados).values_list("pk", flat=True))
        if not ids:
            return None
        pk = azar.choice(ids)
        usados.add(pk)
        return Sudoku.objects.get(pk=pk)

    # Ganadas: una por día hacia atrás, así la racha se ve
    dia = 1
    for dificultad, cuantas, (minimo, maximo) in GANADAS:
        for _ in range(cuantas):
            sudoku = elegir(dificultad)
            if sudoku is None:
                continue
            fin = ahora - timedelta(days=dia, hours=azar.randint(0, 5))
            segundos = azar.randint(minimo, maximo)
            partidas.append(Partida(
                usuario=user, sudoku=sudoku, estado=Partida.GANADA, tablero=sudoku.solucion,
                errores=azar.choice([0, 0, 1, 2]), pistas=azar.choice([0, 0, 1]), segundos=segundos, terminada=fin,
            ))
            inicios.append(fin - timedelta(seconds=segundos))
            dia += 1

    sudoku = elegir(Sudoku.MEDIA)
    if sudoku:
        fin = ahora - timedelta(days=dia, hours=2)
        partidas.append(Partida(
            usuario=user, sudoku=sudoku, estado=Partida.PERDIDA, tablero=_rellenar(sudoku, 0.3, azar),
            errores=3, segundos=azar.randint(300, 600), terminada=fin,
        ))
        inicios.append(fin - timedelta(minutes=8))

    sudoku = elegir(Sudoku.MEDIA)
    if sudoku:
        partidas.append(Partida(
            usuario=user, sudoku=sudoku, estado=Partida.EN_CURSO, tablero=_rellenar(sudoku, 0.55, azar),
            errores=1, segundos=azar.randint(360, 540),
        ))
        inicios.append(ahora - timedelta(minutes=10))

    # Pocas consultas: la base de datos está lejos de las funciones de Vercel
    Partida.objects.bulk_create(partidas)
    # empezada y actualizada se rellenan solas al crear; se corrigen para que las fechas cuadren
    for p, f in zip(partidas, inicios):
        p.empezada = f
        p.actualizada = p.terminada or ahora
    Partida.objects.bulk_update(partidas, ["empezada", "actualizada"])
