/*
 * Ayuda de la app: guía paso a paso (Driver.js, se descarga al pulsar) e instalación como aplicación.
 * Chrome, Edge y Android avisan con «beforeinstallprompt» (se guarda para lanzarlo desde nuestro botón);
 * iPhone y iPad no lo tienen y allí se enseñan los pasos de «Añadir a pantalla de inicio».
 */
(function () {
  'use strict';
  var evento = null;
  var instalada = matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
  var esIos = /iphone|ipad|ipod/i.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);

  function avisar() { window.dispatchEvent(new CustomEvent('ayuda-cambio')); }
  var plataforma = esIos ? 'ios' : (/android/i.test(navigator.userAgent) ? 'android' : 'otro');
  // El botón está siempre a la vista, salvo que la app ya esté instalada
  function puedeInstalar() { return !instalada; }

  addEventListener('beforeinstallprompt', function (e) { e.preventDefault(); evento = e; avisar(); });
  addEventListener('appinstalled', function () { instalada = true; evento = null; avisar(); });

  // El service worker solo se registra en la versión publicada
  if ('serviceWorker' in navigator && location.hostname !== 'localhost' && location.hostname !== '127.0.0.1') {
    addEventListener('load', function () { navigator.serviceWorker.register('/sw.js', { scope: '/' }).catch(function () {}); });
  }

  function instalar() {
    if (evento) {
      var e = evento; evento = null; avisar();
      e.prompt(); return e.userChoice;
    }
    window.dispatchEvent(new CustomEvent('ayuda-ios'));
    return Promise.resolve();
  }

  // Un sitio de la pantalla, o nada si no está a la vista
  function visible(el) { return el && el.getClientRects().length > 0; }
  function uno() {
    for (var i = 0; i < arguments.length; i++) {
      var lista = document.querySelectorAll(arguments[i]);
      for (var j = 0; j < lista.length; j++) if (visible(lista[j])) return lista[j];
    }
    return null;
  }

  var MENU = { el: function () { return uno('nav[aria-label="Principal"]'); }, titulo: 'Tus apartados', texto: 'Inicio, la lista de Sudokus y tu Perfil con las estadísticas.', lado: 'top' };
  var AYUDA = { el: function () { return uno('[data-ayuda="boton"]'); }, titulo: 'Ayuda e instalación', texto: 'Aquí vuelves a abrir esta guía y, si tu dispositivo lo permite, instalas el Sudoku como app.', lado: 'top' };

  var GUIAS = {
    inicio: [
      { el: function () { return uno('section[aria-label="Partida en curso"]'); }, titulo: 'Tu partida en curso', texto: 'Si dejaste un sudoku a medias, aquí sigues justo donde lo dejaste.', lado: 'bottom' },
      { el: function () { return uno('#t-nueva'); }, titulo: 'Nueva partida', texto: 'Elige la dificultad: fácil, media o difícil. Cada sudoku tiene una única solución.', lado: 'bottom' },
      { el: function () { return uno('section[aria-label="Tus números"]'); }, titulo: 'Tus números', texto: 'Partidas jugadas, ganadas y tu mejor tiempo.', lado: 'top' },
      MENU, AYUDA
    ],
    lista: [
      { el: function () { return uno('main h1', 'h1'); }, titulo: 'Todos los sudokus', texto: 'Cada uno tiene su número y su dificultad. Los que ya resolviste aparecen marcados.', lado: 'bottom' },
      { el: function () { return uno('ul.grid > li'); }, titulo: 'Elige uno', texto: 'Toca un sudoku para empezar o continuar con él.', lado: 'bottom' },
      MENU, AYUDA
    ],
    jugar: [
      { el: function () { return uno('section[aria-label="Tablero"]'); }, titulo: 'El tablero', texto: 'Toca una casilla para elegirla. Los números iguales y la fila, columna y cuadro se resaltan para ayudarte.', lado: 'bottom' },
      { el: function () { return uno('[role="group"][aria-label="Números"]'); }, titulo: 'Los números', texto: 'Pulsa un número para ponerlo en la casilla elegida. Se apaga cuando ya están los nueve.', lado: 'top' },
      { el: function () { return uno('button[aria-pressed]'); }, titulo: 'Notas', texto: 'Activa las notas para apuntar posibles números pequeños en una casilla, sin jugártela.', lado: 'top' },
      { el: function () { return uno('[aria-label^="Vidas"]'); }, titulo: 'Vidas', texto: 'Cada error cuesta una vida. Sin vidas, la partida termina y puedes reintentar.', lado: 'bottom' },
      MENU, AYUDA
    ],
    perfil: [
      { el: function () { return uno('section[aria-label="Resumen"]'); }, titulo: 'Tu resumen', texto: 'Cuántas partidas llevas, cuántas has ganado y tu mejor tiempo.', lado: 'bottom' },
      { el: function () { return uno('#t-niveles'); }, titulo: 'Por dificultad', texto: 'Tu progreso en fácil, media y difícil.', lado: 'bottom' },
      { el: function () { return uno('#t-ultimas'); }, titulo: 'Últimas partidas', texto: 'Toca una para repasarla.', lado: 'top' },
      MENU, AYUDA
    ]
  };

  function cargar(tag, atributos) {
    return new Promise(function (ok, mal) {
      var el = document.createElement(tag);
      for (var k in atributos) el[k] = atributos[k];
      el.onload = ok; el.onerror = mal; document.head.appendChild(el);
    });
  }

  function guia() {
    var pagina = document.body.dataset.pagina;
    var pasos = GUIAS[pagina];
    if (!pasos) return Promise.resolve();
    var base = document.body.dataset.estaticos;
    return Promise.all([
      window.driver ? 0 : cargar('script', { src: base + 'js/driver.js' }),
      cargar('link', { rel: 'stylesheet', href: base + 'css/driver.css' }),
      cargar('link', { rel: 'stylesheet', href: base + 'css/guia.css' })
    ]).then(function () {
      var reducido = matchMedia('(prefers-reduced-motion: reduce)').matches;
      var steps = pasos.map(function (p) { return { p: p, e: p.el() }; })
        .filter(function (x) { return visible(x.e); })
        .map(function (x) { return { element: x.e, popover: { title: x.p.titulo, description: x.p.texto, side: x.p.lado || 'bottom', align: 'center' } }; });
      if (!steps.length) return;
      window.driver.js.driver({
        steps: steps, showProgress: true, progressText: '{{current}} de {{total}}',
        nextBtnText: 'Siguiente', prevBtnText: 'Anterior', doneBtnText: 'Entendido', closeBtnLabel: 'Cerrar la guía',
        popoverClass: 'guia-sudoku', animate: !reducido, smoothScroll: !reducido, stagePadding: 6, stageRadius: 12, overlayOpacity: 0.62
      }).drive();
    });
  }

  // Estado compartido con los botones de la cabecera, la barra inferior y el menú (Alpine)
  document.addEventListener('alpine:init', function () {
    window.Alpine.store('ayuda', {
      menu: false, ios: false, plataforma: plataforma, instalable: puedeInstalar(),
      alternar: function () { this.menu = !this.menu; },
      guia: function () { this.menu = false; return guia(); },
      instalar: function () { this.menu = false; if (!evento) { this.ios = true; return; } return instalar(); }
    });
  });
  addEventListener('ayuda-cambio', function () { var a = window.Alpine && window.Alpine.store('ayuda'); if (a) a.instalable = puedeInstalar(); });

  window.ayudaApp = { puedeInstalar: puedeInstalar, instalar: instalar, guia: guia };
})();
