"""Comprobación formal de equivalencia entre dos AFD sobre su alfabeto finito."""
from collections import deque


def _paso(afd, estado, simbolo):
    if estado is None:
        return None
    k = afd.atomo_de.get(simbolo)
    if k is None:
        return None
    return afd.delta.get((estado, k))


def comparar_afd(a, b):
    """Compara lenguajes con construcción producto y BFS.

    Devuelve equivalente=True si no existe palabra distinguible; si no,
    incluye el contraejemplo más corto (por cantidad de caracteres).
    Los estados None representan estados trampa implícitos.
    """
    alfabeto = sorted(a.alfabeto | b.alfabeto)
    inicial = (a.inicio, b.inicio)
    cola = deque([(inicial, "")])
    vistos = {inicial}
    while cola:
        (sa, sb), palabra = cola.popleft()
        acepta_a = sa is not None and sa in a.finales
        acepta_b = sb is not None and sb in b.finales
        if acepta_a != acepta_b:
            return {"equivalente": False, "contraejemplo": palabra,
                    "acepta_a": acepta_a, "acepta_b": acepta_b,
                    "pares_explorados": len(vistos)}
        for c in alfabeto:
            destino = (_paso(a, sa, c), _paso(b, sb, c))
            if destino not in vistos:
                vistos.add(destino)
                cola.append((destino, palabra + c))
    return {"equivalente": True, "contraejemplo": None,
            "acepta_a": None, "acepta_b": None,
            "pares_explorados": len(vistos)}
