/*
 * Reloj de la demo. El tiempo lo manda el servidor; aquí solo se muestra.
 * Se calcula con la hora de fin, así una pestaña dormida no alarga la demo.
 */
(function () {
  const reloj = document.getElementById("demo-reloj");
  const aviso = document.getElementById("demo-aviso");
  const fin = Date.now() + Number(reloj.dataset.segundos) * 1000;
  let terminado = false;

  function pintar() {
    const s = Math.max(0, Math.ceil((fin - Date.now()) / 1000));
    reloj.textContent = `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
    if (s > 0 && s <= 60 && !aviso.textContent) aviso.textContent = "Queda menos de un minuto de demo.";
    if (s === 0 && !terminado) {
      terminado = true;
      window.location.assign(reloj.dataset.fin);
    }
  }

  pintar();
  setInterval(pintar, 1000);
  document.addEventListener("visibilitychange", pintar);
})();
