# Minicompilador de guías de remisión (TransLog Perú S.A.C.)

Flask, sin base de datos. Todo se procesa en memoria.

## Ejecutar
    pip install -r requirements.txt
    python app.py          # http://127.0.0.1:5000
    python -m unittest tests/test_compilador.py

## Estructura
    app.py                  rutas Flask
    compilador/tokens.py    Etapa 1: tokens, lexemas, ER, gramática
    compilador/automatas.py Etapa 2: ER -> AFND (Thompson) -> AFD (subconjuntos)
    compilador/graficos.py  gráficos SVG generados por código
    compilador/lexico.py    analizador léxico (coincidencia más larga con los AFD)
    compilador/sintactico.py analizador sintáctico y árbol de derivación
    templates/ static/      interfaz
    ejemplos/               archivo .txt de prueba

## Cambiar el lenguaje
Edita `compilador/tokens.py` (por ejemplo, agrega una sede a `SEDES`); los autómatas,
tablas y gráficos se regeneran solos.

## Publicar gratis (Vercel)
Sube la carpeta a GitHub e impórtala en Vercel: detecta `app.py` y `requirements.txt`.

## Exportar y verificar autómatas en JFLAP 7.1

Después de compilar al menos una línea en la aplicación, abre la sección
**Traductor integrado: AFND + AFD** y usa los botones de descarga:

- `guia_completa_afnd.jff`: AFND de Thompson para el registro completo.
- `guia_completa_afd.jff`: AFD obtenido por construcción de subconjuntos.
- También se incluyen copias de ejemplo en `ejemplos/jflap/` para abrirlas directamente.
- En cada pestaña de token también se pueden descargar su AFND y su AFD.

Los enlaces de descarga son:

- `/jflap/guia/afnd.jff` y `/jflap/guia/afd.jff` para el registro completo.
- `/jflap/token/GUIA/afnd.jff` y `/jflap/token/GUIA/afd.jff` (cambiando el nombre) para cada token.

### Comprobación manual

1. Descarga JFLAP 7.1 desde la [página oficial](https://www.jflap.org/jflaptmp/).
2. En JFLAP selecciona **File > Open** y abre primero el AFND `.jff`.
3. Usa la simulación de entrada para probar `Guia: GR-LIM-2026-000123`.
4. Repite con el AFD `.jff`. Ambos deben aceptar la cadena válida.
5. Prueba `Guia: GR-LMA-2026-000123`; ambos deben rechazarla.

El exportador escribe XML de tipo `fa` con el contenedor `automaton`, estados
con identificadores únicos, un solo estado inicial y finales explícitos.
Las transiciones epsilon se representan omitiendo el elemento `<read>`,
como define el formato JFLAP. Las clases de caracteres se expanden a una
transición por carácter. El AFD se completa con un estado trampa cuando
alguna pareja estado/símbolo no tiene transición.

Las pruebas automáticas del proyecto validan el XML, la determinización,
la completitud del AFD y que los AFND/AFD exportados coincidan al procesar
casos válidos e inválidos. La comprobación visual final se realiza abriendo
los dos archivos en JFLAP 7.1.

## Etapa 2: vista unificada y formalización

La sección **Traductor integrado: AFND + AFD** presenta ahora ambos diagramas
para el registro completo y, debajo, sus definiciones formales y tablas de
transiciones. También muestra la correspondencia entre cada estado del AFD y
el subconjunto de estados del AFND que lo genera.

En la vista complementaria de cada token se incorporaron los mismos elementos:

- Definición formal del AFND-ε: Q, Σ, estado inicial, estado final y relación δ.
- Tabla de transiciones del AFND con una fila por arco y las transiciones ε visibles.
- Definición formal del AFD y su tabla de transición determinista.
- Correspondencia de subconjuntos AFND → AFD.

Las tablas extensas tienen desplazamiento vertical y horizontal para mantener
la interfaz legible. Esta etapa no modifica los algoritmos de Thompson,
construcción de subconjuntos ni exportación JFLAP de la etapa 1.

## Etapa 3: simulador paso a paso

En la sección **Traductor integrado: AFND + AFD**, el simulador permite escribir
una cadena y escoger el AFND-ε o el AFD del registro completo. Los controles
permiten reiniciar, avanzar un carácter por vez o ejecutar hasta terminar.
El historial muestra el carácter leído, la posición, la configuración actual
y la operación realizada. En el AFND se calcula el cierre-ε al inicio y después
de cada movimiento; en el AFD se sigue una única transición por carácter.
Al terminar, el simulador indica si la cadena fue aceptada o rechazada.

El simulador usa las mismas transiciones generadas por el proyecto, serializadas
como JSON desde Python; no mantiene una segunda definición manual del autómata.
Las transiciones ausentes en el AFD llevan a una configuración vacía y producen
rechazo. Para ver el simulador, compila primero una entrada desde la página.


## Etapa 5: minimización del AFD

El proyecto minimiza el AFD del registro completo y los AFD de cada token mediante refinamiento de particiones. El procedimiento considera un estado trampa implícito para tratar correctamente las transiciones ausentes, agrupa estados indistinguibles y conserva una representación parcial del autómata resultante.

La interfaz muestra el AFD minimizado, la cantidad de estados antes y después, la reducción obtenida y una verificación formal de equivalencia con el AFD original. También permite descargar cada AFD minimizado en formato `.jff` para abrirlo en JFLAP 7.1.

Para ejecutar las pruebas: `python -m unittest discover -s tests -v`.
