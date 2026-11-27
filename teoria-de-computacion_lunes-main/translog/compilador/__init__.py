"""Minicompilador de guías de remisión (TransLog Perú S.A.C.)."""
import time
from datetime import datetime

from .automatas import construir, fmt, a_afd, minimizar_afd
from .equivalencia import comparar_afd
from .graficos import svg_automata, svg_arbol
from .lexico import tokenizar
from .sintactico import analizar
from .tokens import TOKENS, POR_NOMBRE, PRODUCCIONES, SEDES

PRIORIDAD = [t.nombre for t in TOKENS]


def _datos_afnd(afnd):
    """Prepara definición formal y tabla de transiciones del AFND."""
    alfabeto = sorted({c for _, simbolo, _ in afnd.arcos if simbolo for c in simbolo})
    filas = []
    for origen, simbolo, destino in afnd.arcos:
        etiqueta = "ε" if simbolo is None else fmt(simbolo)
        filas.append((f"p{origen}", etiqueta, f"p{destino}"))
    filas.sort(key=lambda x: (int(x[0][1:]), x[1], int(x[2][1:])))
    return {
        "Q": "{" + ", ".join(f"p{i}" for i in range(afnd.n)) + "}",
        "S": "{" + ", ".join(alfabeto) + "}",
        "q0": f"p{afnd.inicio}",
        "F": "{" + f"p{afnd.final}" + "}",
        "filas": filas,
        "n_transiciones": len(afnd.arcos),
        "alfabeto": alfabeto,
    }


def _datos_afd(afd):
    """Prepara definición formal y tabla δ del AFD."""
    cab, filas = afd.tabla()
    return {
        "Q": "{" + ", ".join(f"q{i}" for i in range(afd.n)) + "}",
        "S": "{" + ", ".join(sorted(afd.alfabeto)) + "}",
        "q0": f"q{afd.inicio}",
        "F": "{" + ", ".join(f"q{i}" for i in sorted(afd.finales)) + "}",
        "cab": cab,
        "filas": filas,
    }



def _datos_simulador(afnd, afd):
    """Serializa las transiciones para el simulador interactivo del navegador."""
    return {
        "afnd": {
            "n": afnd.n, "inicio": afnd.inicio, "finales": [afnd.final],
            "transiciones": [
                {"origen": a, "simbolos": [] if simbolo is None else sorted(simbolo), "destino": b, "epsilon": simbolo is None}
                for a, simbolo, b in afnd.arcos
            ],
        },
        "afd": {
            "n": afd.n, "inicio": afd.inicio, "finales": sorted(afd.finales),
            "transiciones": [
                {"origen": estado, "simbolos": sorted(afd.atomos[k]), "destino": destino}
                for (estado, k), destino in sorted(afd.delta.items())
            ],
        },
    }

def _preparar():
    """Se ejecuta una sola vez: ER -> AFND -> AFD y sus gráficos para cada token."""
    res = {}
    for t in TOKENS:
        afnd, afd = construir(t.er)
        cab, filas = afd.tabla()
        afd_min, estadisticas_min = minimizar_afd(afd)
        res[t.nombre] = {
            "def": t, "afnd": afnd, "afd": afd,
            "svg_afnd": svg_automata(afnd.n, afnd.arcos and [(a, fmt(s) if s else "", b) for a, s, b in afnd.arcos],
                                     afnd.inicio, {afnd.final}, f"AFND de {t.nombre}", "p"),
            "svg_afd": svg_automata(afd.n, afd.arcos(), afd.inicio, afd.finales, f"AFD de {t.nombre}"),
            "tabla_cab": cab, "tabla_filas": filas,
            "formal_afnd": _datos_afnd(afnd),
            "formal_afd": _datos_afd(afd),
            "quintupla": {
                "Q": "{" + ", ".join(f"q{i}" for i in range(afd.n)) + "}",
                "S": "{" + fmt(afd.alfabeto) + "}",
                "q0": f"q{afd.inicio}",
                "F": "{" + ", ".join(f"q{i}" for i in sorted(afd.finales)) + "}",
            },
            "subconjuntos": [(f"q{i}", "{" + ", ".join(f"p{s}" for s in sub) + "}") for i, sub in enumerate(afd.subconjuntos)],
            "n_afnd": afnd.n, "n_afd": afd.n,
            "equivalencia": comparar_afd(a_afd(afnd), afd),
            "afd_min": afd_min, "estadisticas_min": estadisticas_min,
            "svg_afd_min": svg_automata(afd_min.n, afd_min.arcos(), afd_min.inicio, afd_min.finales, f"AFD minimizado de {t.nombre}"),
            "formal_afd_min": _datos_afd(afd_min),
            "equivalencia_min": comparar_afd(afd, afd_min),
            "simulador": _datos_simulador(afnd, afd),
        }
    return res


AUTOMATAS = _preparar()

def _preparar_guia_completa():
    """Automata para reconocer el registro completo Guia: GR-SEDE-20xx-######."""
    er = f"Guia: ?GR-({'|'.join(SEDES)})-20[0-9]{{2}}-[0-9]{{6}}"
    afnd, afd = construir(er)
    cab, filas = afd.tabla()
    afd_min, estadisticas_min = minimizar_afd(afd)
    return {
        "er": er, "afnd": afnd, "afd": afd,
        "formal_afnd": _datos_afnd(afnd),
        "formal_afd": _datos_afd(afd),
        "svg_afnd": svg_automata(afnd.n, [(a, fmt(s) if s else "", b) for a, s, b in afnd.arcos], afnd.inicio, {afnd.final}, "AFND completo de una guía", "p"),
        "svg_afd": svg_automata(afd.n, afd.arcos(), afd.inicio, afd.finales, "AFD completo de una guía"),
        "n_afnd": afnd.n, "n_afd": afd.n, "tabla_cab": cab, "tabla_filas": filas,
        "subconjuntos": [(f"q{i}", "{" + ", ".join(f"p{s}" for s in sub) + "}") for i, sub in enumerate(afd.subconjuntos)],
        "equivalencia": comparar_afd(a_afd(afnd), afd),
        "afd_min": afd_min, "estadisticas_min": estadisticas_min,
        "svg_afd_min": svg_automata(afd_min.n, afd_min.arcos(), afd_min.inicio, afd_min.finales, "AFD minimizado de guía completa"),
        "formal_afd_min": _datos_afd(afd_min),
        "equivalencia_min": comparar_afd(afd, afd_min),
        "simulador": _datos_simulador(afnd, afd),
    }

AUTOMATA_GUIA_COMPLETA = _preparar_guia_completa()

AFDS = {n: a["afd"] for n, a in AUTOMATAS.items()}


def compilar(texto):
    t0 = time.perf_counter()
    lineas, usados, lexemas = [], set(), []
    for nro, crudo in enumerate(texto.splitlines(), 1):
        linea = crudo.strip()
        if not linea or linea.startswith("#"):
            continue
        toks = tokenizar(linea, AFDS, PRIORIDAD)
        arbol, fase, motivo = analizar(toks)
        for tk in toks:
            if tk.tipo != "ERROR":
                usados.add(tk.tipo)
                lexemas.append({"nro": nro, "token": tk.tipo, "lexema": tk.lexema, "col": tk.col})
        # Cada guía recibe su propio SVG (con identificadores internos únicos),
        # aunque la definición del lenguaje y sus transiciones sean compartidas.
        afnd_guia = AUTOMATA_GUIA_COMPLETA["afnd"]
        afd_guia = AUTOMATA_GUIA_COMPLETA["afd"]
        lineas.append({"nro": nro, "texto": linea, "tokens": toks, "valida": arbol is not None,
                       "fase": fase, "motivo": motivo,
                       "svg_arbol": svg_arbol(arbol) if arbol else None,
                       "svg_afnd": svg_automata(afnd_guia.n,
                           [(a, fmt(simbolo) if simbolo else "", b) for a, simbolo, b in afnd_guia.arcos],
                           afnd_guia.inicio, {afnd_guia.final}, f"AFND de guía {nro}", "p"),
                       "svg_afd": svg_automata(afd_guia.n, afd_guia.arcos(), afd_guia.inicio,
                           afd_guia.finales, f"AFD de guía {nro}")})
    validas = sum(l["valida"] for l in lineas)
    return {
        "lineas": lineas, "lexemas": lexemas,
        "usados": [n for n in PRIORIDAD if n in usados],
        "total": len(lineas), "validas": validas, "invalidas": len(lineas) - validas,
        "ms": (time.perf_counter() - t0) * 1000,
        "fecha": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
    }
