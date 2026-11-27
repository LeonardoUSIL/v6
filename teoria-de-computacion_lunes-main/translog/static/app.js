const archivo = document.getElementById('archivo');
const texto = document.getElementById('contenido');
const nombre = document.getElementById('nombre-archivo');
const base = nombre.textContent;

archivo.addEventListener('change', async () => {
  const f = archivo.files[0];
  if (!f) return;
  texto.value = await f.text();
  nombre.textContent = f.name;
});
texto.addEventListener('input', () => { archivo.value = ''; nombre.textContent = base; });

// Los enlaces de tokens ahora desplazan a cada sección; todos los paneles quedan visibles.

// Etapa 3: simulación didáctica de los autómatas del registro completo.
(() => {
  const dataNode = document.getElementById('datos-simulador');
  if (!dataNode) return;
  const datos = JSON.parse(dataNode.textContent);
  const entrada = document.getElementById('cadena-simulacion');
  const modo = document.getElementById('modo-simulacion');
  const iniciar = document.getElementById('sim-iniciar');
  const paso = document.getElementById('sim-paso');
  const todo = document.getElementById('sim-todo');
  const estado = document.getElementById('sim-estado');
  const historial = document.getElementById('sim-historial');
  const barra = document.getElementById('sim-progreso-barra');
  let maquina, cadena = '', posicion = 0, configuracion = [], filas = [], terminado = false;

  const ordenar = xs => [...xs].sort((a, b) => a - b);
  const cierre = estados => {
    const vistos = new Set(estados), pila = [...estados];
    while (pila.length) {
      const actual = pila.pop();
      for (const t of maquina.transiciones) {
        if (t.origen === actual && t.epsilon && !vistos.has(t.destino)) {
          vistos.add(t.destino); pila.push(t.destino);
        }
      }
    }
    return ordenar(vistos);
  };
  const aceptacion = () => configuracion.some(q => maquina.finales.includes(q));
  const mostrarConfiguracion = () => maquina === datos.afnd
    ? `{${configuracion.map(q => 'p' + q).join(', ')}}`
    : (configuracion.length ? 'q' + configuracion[0] : '∅');

  function dibujar() {
    historial.replaceChildren();
    filas.forEach((f, i) => {
      const tr = document.createElement('tr');
      if (i === filas.length - 1) tr.className = 'actual';
      [String(i), f.caracter, `${f.posicion}/${cadena.length}`, f.configuracion, f.nota].forEach(valor => {
        const td = document.createElement('td'); td.textContent = valor; tr.appendChild(td);
      });
      historial.appendChild(tr);
    });
    barra.style.width = `${cadena.length ? posicion / cadena.length * 100 : 100}%`;
    paso.disabled = terminado;
    todo.disabled = terminado;
  }

  function actualizarEstado() {
    estado.className = 'sim-estado';
    if (!terminado) {
      estado.textContent = `Procesando: ${posicion} de ${cadena.length} caracteres consumidos. Configuración: ${mostrarConfiguracion()}`;
      return;
    }
    const acepta = aceptacion();
    estado.classList.add(acepta ? 'acepta' : 'rechaza');
    estado.textContent = acepta
      ? `✓ Cadena ACEPTADA. Se alcanzó un estado final: ${mostrarConfiguracion()}`
      : `✕ Cadena RECHAZADA. La configuración final no contiene ningún estado de aceptación: ${mostrarConfiguracion()}`;
  }

  function registrar(caracter, nota) {
    filas.push({caracter, posicion, configuracion: mostrarConfiguracion(), nota});
    dibujar(); actualizarEstado();
  }

  function comenzar() {
    maquina = datos[modo.value]; cadena = entrada.value; posicion = 0; terminado = false;
    configuracion = modo.value === 'afnd' ? cierre([maquina.inicio]) : [maquina.inicio];
    filas = [];
    registrar('—', modo.value === 'afnd' ? 'Estado inicial y cierre-ε' : 'Estado inicial');
    if (!cadena.length) { terminado = true; actualizarEstado(); dibujar(); }
  }

  function avanzar() {
    if (terminado) return;
    const caracter = cadena[posicion];
    if (modo.value === 'afnd') {
      const destinos = new Set();
      for (const q of configuracion) for (const t of maquina.transiciones) {
        if (t.origen === q && !t.epsilon && t.simbolos.includes(caracter)) destinos.add(t.destino);
      }
      configuracion = cierre([...destinos]);
    } else {
      const q = configuracion[0];
      const t = maquina.transiciones.find(x => x.origen === q && x.simbolos.includes(caracter));
      configuracion = t ? [t.destino] : [];
    }
    posicion++;
    const nota = configuracion.length
      ? (modo.value === 'afnd' ? 'Movimiento y cierre-ε' : 'Transición determinista')
      : 'No existe transición para este carácter';
    registrar(caracter, nota);
    if (posicion >= cadena.length || !configuracion.length) {
      terminado = true; actualizarEstado(); dibujar();
    }
  }

  iniciar.addEventListener('click', comenzar);
  paso.addEventListener('click', avanzar);
  todo.addEventListener('click', () => { while (!terminado) avanzar(); });
  modo.addEventListener('change', comenzar);
  entrada.addEventListener('keydown', e => { if (e.key === 'Enter') comenzar(); });
  comenzar();
})();
