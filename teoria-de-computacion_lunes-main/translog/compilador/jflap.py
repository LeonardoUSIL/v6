"""Exportación de autómatas finitos al formato XML .jff de JFLAP 7.1."""
from __future__ import annotations

from xml.etree import ElementTree as ET


def _posicion(estado: int, columnas: int = 6) -> tuple[float, float]:
    """Distribución serpenteante compacta para facilitar la edición en JFLAP."""
    fila, indice = divmod(estado, columnas)
    columna = indice if fila % 2 == 0 else columnas - 1 - indice
    return 110.0 + columna * 175.0, 110.0 + fila * 150.0


def _crear_documento(estados, inicial: int, finales: set[int], transiciones,
                     nombres: list[str], descripcion: str) -> bytes:
    """Construye un .jff estándar: structure/type/automaton/state/transition."""
    raiz = ET.Element("structure")
    ET.SubElement(raiz, "type").text = "fa"
    automaton = ET.SubElement(raiz, "automaton")
    automaton.append(ET.Comment("The list of states."))

    for estado in estados:
        x, y = _posicion(estado)
        nodo = ET.SubElement(automaton, "state", {
            "id": str(estado),
            "name": nombres[estado],
        })
        ET.SubElement(nodo, "x").text = f"{x:.1f}"
        ET.SubElement(nodo, "y").text = f"{y:.1f}"
        if estado == inicial:
            ET.SubElement(nodo, "initial")
        if estado in finales:
            ET.SubElement(nodo, "final")

    automaton.append(ET.Comment("The list of transitions."))
    for origen, simbolo, destino in sorted(
        transiciones,
        key=lambda t: (t[0], "" if t[1] is None else t[1], t[2]),
    ):
        trans = ET.SubElement(automaton, "transition")
        ET.SubElement(trans, "from").text = str(origen)
        ET.SubElement(trans, "to").text = str(destino)
        # En JFLAP, omitir <read> representa lambda/epsilon.
        if simbolo is not None:
            ET.SubElement(trans, "read").text = simbolo

    ET.indent(raiz, space="  ")
    cuerpo = ET.tostring(raiz, encoding="unicode")
    encabezado = '<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n'
    comentario = f"<!--Created with JFLAP 7.1. Exportación: {descripcion}-->\n"
    return (encabezado + comentario + cuerpo + "\n").encode("utf-8")


def exportar_afnd(afnd, descripcion: str = "AFND") -> bytes:
    """Exporta un AFND: expande clases de caracteres y conserva transiciones epsilon."""
    transiciones = []
    for origen, simbolo, destino in afnd.arcos:
        if simbolo is None:
            transiciones.append((origen, None, destino))
        else:
            # JFLAP recibe una transición por símbolo, no una clase compactada
            # como [0-9] ni una cadena de símbolos como "0,1,2".
            for caracter in sorted(simbolo):
                transiciones.append((origen, caracter, destino))

    estados = range(afnd.n)
    nombres = [f"p{i}" for i in estados]
    return _crear_documento(
        estados, afnd.inicio, {afnd.final}, transiciones, nombres, descripcion
    )


def exportar_afd(afd, descripcion: str = "AFD") -> bytes:
    """Exporta un AFD completo, expandiendo particiones y agregando estado trampa."""
    alfabeto = sorted(afd.alfabeto)
    indice_simbolo = {
        simbolo: indice
        for indice, atom in enumerate(afd.atomos)
        for simbolo in atom
    }

    falta_transicion = any(
        (estado, indice_simbolo[simbolo]) not in afd.delta
        for estado in range(afd.n)
        for simbolo in alfabeto
    )
    trampa = afd.n if falta_transicion else None
    total_estados = afd.n + (1 if falta_transicion else 0)

    transiciones = []
    for estado in range(afd.n):
        for simbolo in alfabeto:
            indice = indice_simbolo[simbolo]
            destino = afd.delta.get((estado, indice), trampa)
            # Si no hay transición, se dirige al estado trampa añadido.
            transiciones.append((estado, simbolo, destino))

    if trampa is not None:
        for simbolo in alfabeto:
            transiciones.append((trampa, simbolo, trampa))

    estados = range(total_estados)
    nombres = [f"q{i}" for i in estados]
    return _crear_documento(
        estados, afd.inicio, set(afd.finales), transiciones, nombres, descripcion
    )


def analizar_jff(contenido: bytes) -> dict:
    """Lee lo exportado y entrega un resumen útil para pruebas automáticas."""
    raiz = ET.fromstring(contenido)
    if raiz.tag != "structure" or raiz.findtext("type") != "fa":
        raise ValueError("El archivo no contiene una estructura JFLAP de tipo fa")
    automaton = raiz.find("automaton")
    if automaton is None:
        raise ValueError("Falta el elemento <automaton>")

    estados = automaton.findall("state")
    transiciones = automaton.findall("transition")
    ids = {estado.get("id") for estado in estados}
    iniciales = [e.get("id") for e in estados if e.find("initial") is not None]
    finales = {e.get("id") for e in estados if e.find("final") is not None}
    if len(ids) != len(estados) or None in ids:
        raise ValueError("Los identificadores de estado no son únicos o están ausentes")
    if len(iniciales) != 1:
        raise ValueError("El autómata debe tener exactamente un estado inicial")

    arcos = []
    for trans in transiciones:
        origen, destino = trans.findtext("from"), trans.findtext("to")
        read = trans.find("read")
        simbolo = None if read is None or read.text in (None, "") else read.text
        if origen not in ids or destino not in ids:
            raise ValueError("Una transición referencia un estado inexistente")
        if simbolo is not None and len(simbolo) != 1:
            raise ValueError("Cada transición debe leer un solo carácter")
        arcos.append((origen, simbolo, destino))

    return {
        "estados": ids,
        "inicial": iniciales[0],
        "finales": finales,
        "transiciones": arcos,
        "alfabeto": {s for _, s, _ in arcos if s is not None},
    }


def acepta_jff(contenido: bytes, cadena: str) -> bool:
    """Simula un AFND/AFD .jff, incluyendo el cierre de epsilon."""
    maquina = analizar_jff(contenido)
    salidas: dict[str, list[tuple[str | None, str]]] = {
        estado: [] for estado in maquina["estados"]
    }
    for origen, simbolo, destino in maquina["transiciones"]:
        salidas[origen].append((simbolo, destino))

    def cierre_epsilon(conjunto):
        cierre = set(conjunto)
        pila = list(conjunto)
        while pila:
            actual = pila.pop()
            for simbolo, destino in salidas[actual]:
                if simbolo is None and destino not in cierre:
                    cierre.add(destino)
                    pila.append(destino)
        return cierre

    activos = cierre_epsilon({maquina["inicial"]})
    for caracter in cadena:
        siguientes = {
            destino
            for estado in activos
            for simbolo, destino in salidas[estado]
            if simbolo == caracter
        }
        activos = cierre_epsilon(siguientes)
        if not activos:
            return False
    return bool(activos & maquina["finales"])
