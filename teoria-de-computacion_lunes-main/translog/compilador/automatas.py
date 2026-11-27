"""Etapa 2 - ER -> AFND (Thompson) -> AFD (construcción de subconjuntos)."""
from dataclasses import dataclass


def fmt(chars):
    """{'0',...,'9'} -> '0-9'; {'1','3',...,'9'} -> '1,3-9'."""
    cs = sorted(chars, key=ord)
    partes, i = [], 0
    while i < len(cs):
        j = i
        while j + 1 < len(cs) and ord(cs[j + 1]) == ord(cs[j]) + 1:
            j += 1
        if j - i >= 2:
            partes.append(f"{cs[i]}-{cs[j]}")
        else:
            partes.extend(cs[i:j + 1])
        i = j + 1
    return ",".join(partes)


# ---------- 1. Expresión regular -> árbol sintáctico ----------
def parsear_er(er):
    pos = 0

    def peek():
        return er[pos] if pos < len(er) else None

    def eat():
        nonlocal pos
        c = er[pos]
        pos += 1
        return c

    def alt():
        ramas = [cat()]
        while peek() == "|":
            eat()
            ramas.append(cat())
        return ramas[0] if len(ramas) == 1 else ("alt", ramas)

    def cat():
        n = rep()
        while peek() not in (None, "|", ")"):
            n = ("cat", n, rep())
        return n

    def rep():
        n = atom()
        while peek() in ("*", "+", "?", "{"):
            c = eat()
            if c == "*":
                n = ("star", n)
            elif c == "+":
                n = ("plus", n)
            elif c == "?":
                n = ("opt", n)
            else:
                num = ""
                while peek() != "}":
                    num += eat()
                eat()
                n = ("rep", n, int(num))
        return n

    def atom():
        c = eat()
        if c == "(":
            n = alt()
            eat()
            return n
        if c == "[":
            s = set()
            while peek() != "]":
                a = eat()
                if peek() == "-" and er[pos + 1] != "]":
                    eat()
                    b = eat()
                    s |= {chr(x) for x in range(ord(a), ord(b) + 1)}
                else:
                    s.add(a)
            eat()
            return ("chr", frozenset(s))
        if c == "\\":
            c = eat()
        return ("chr", frozenset(c))

    return alt()


# ---------- 2. Thompson ----------
@dataclass
class AFND:
    n: int
    arcos: list      # (origen, simbolo | None, destino); None = epsilon
    inicio: int
    final: int


def thompson(ast):
    trans, cont = {}, [0]

    def nuevo():
        trans[cont[0]] = []
        cont[0] += 1
        return cont[0] - 1

    def arco(a, sym, b):
        trans[a].append((sym, b))

    def build(nd):
        t = nd[0]
        if t == "chr":
            i, f = nuevo(), nuevo()
            arco(i, nd[1], f)
            return i, f
        if t == "cat":
            i1, f1 = build(nd[1])
            i2, f2 = build(nd[2])
            # Thompson concatena fragmentos con una transición epsilon.
            # No se fusionan estados: así el AFND exportado conserva la
            # construcción estándar y cada fragmento mantiene sus límites.
            arco(f1, None, i2)
            return i1, f2
        if t == "alt":
            i, f = nuevo(), nuevo()
            for r in nd[1]:
                ir, fr = build(r)
                arco(i, None, ir)
                arco(fr, None, f)
            return i, f
        if t == "rep":
            x = nd[1]
            for _ in range(nd[2] - 1):
                x = ("cat", x, nd[1])
            return build(x)
        i, f = nuevo(), nuevo()
        i1, f1 = build(nd[1])
        arco(i, None, i1)
        arco(f1, None, f)
        if t in ("star", "opt"):
            arco(i, None, f)
        if t in ("star", "plus"):
            arco(f1, None, i1)
        return i, f

    ini, fin = build(ast)
    # renumerar en BFS: q0 = inicial
    orden, vistos, cola = {}, {ini}, [ini]
    while cola:
        s = cola.pop(0)
        orden[s] = len(orden)
        for _, t in trans[s]:
            if t not in vistos:
                vistos.add(t)
                cola.append(t)
    arcos = [(orden[s], sym, orden[t]) for s in orden for sym, t in trans[s]]
    return AFND(len(orden), arcos, 0, orden[fin])


# ---------- 3. Subconjuntos ----------
@dataclass
class AFD:
    n: int
    atomos: list         # particiones del alfabeto (frozenset de caracteres)
    delta: dict          # (estado, indice_atomo) -> estado
    inicio: int
    finales: set
    subconjuntos: list   # estados del AFND que forman cada estado del AFD

    def __post_init__(self):
        self.atomo_de = {c: k for k, a in enumerate(self.atomos) for c in a}

    @property
    def alfabeto(self):
        return set().union(*self.atomos)

    def mas_largo(self, texto, pos):
        """Longitud de la cadena más larga aceptada desde pos (-1 si ninguna)."""
        est, mejor, i = self.inicio, -1, pos
        while i < len(texto):
            k = self.atomo_de.get(texto[i])
            if k is None or (est, k) not in self.delta:
                break
            est = self.delta[(est, k)]
            i += 1
            if est in self.finales:
                mejor = i - pos
        return mejor

    def arcos(self):
        """Arcos agrupados por (origen, destino) con la etiqueta fusionada."""
        agr = {}
        for (s, k), t in self.delta.items():
            agr.setdefault((s, t), set()).update(self.atomos[k])
        return [(s, fmt(c), t) for (s, t), c in sorted(agr.items())]

    def tabla(self):
        """Columnas = grupos de símbolos con idéntico comportamiento."""
        cols = {}
        for k, a in enumerate(self.atomos):
            firma = tuple(self.delta.get((s, k)) for s in range(self.n))
            cols.setdefault(firma, set()).update(a)
        orden = sorted(cols.items(), key=lambda kv: min(kv[1], key=ord))
        cab = [fmt(c) for _, c in orden]
        filas = [[firma[s] for firma, _ in orden] for s in range(self.n)]
        return cab, filas


def _cierre(trans, S):
    res, pila = set(S), list(S)
    while pila:
        s = pila.pop()
        for sym, t in trans[s]:
            if sym is None and t not in res:
                res.add(t)
                pila.append(t)
    return frozenset(res)


def a_afd(afnd):
    trans = {s: [] for s in range(afnd.n)}
    for s, sym, t in afnd.arcos:
        trans[s].append((sym, t))
    conjuntos = sorted({sym for l in trans.values() for sym, _ in l if sym}, key=fmt)
    grupos = {}
    for ch in set().union(*conjuntos):
        grupos.setdefault(tuple(ch in c for c in conjuntos), set()).add(ch)
    atomos = sorted((frozenset(g) for g in grupos.values()), key=lambda g: min(g, key=ord))

    ini = _cierre(trans, {afnd.inicio})
    ids, cola, delta = {ini: 0}, [ini], {}
    while cola:
        S = cola.pop(0)
        for k, a in enumerate(atomos):
            rep = next(iter(a))
            mov = {t for s in S for sym, t in trans[s] if sym and rep in sym}
            if not mov:
                continue
            T = _cierre(trans, mov)
            if T not in ids:
                ids[T] = len(ids)
                cola.append(T)
            delta[(ids[S], k)] = ids[T]
    finales = {i for S, i in ids.items() if afnd.final in S}
    subs = [sorted(S) for S, _ in sorted(ids.items(), key=lambda kv: kv[1])]
    return AFD(len(ids), atomos, delta, 0, finales, subs)


def construir(er):
    afnd = thompson(parsear_er(er))
    return afnd, a_afd(afnd)


def minimizar_afd(afd):
    """Minimiza un AFD parcial mediante refinamiento de particiones.

    Internamente completa la función de transición con un estado trampa
    implícito, elimina estados inaccesibles y luego construye el cociente.
    Las transiciones hacia la clase trampa se vuelven a representar como
    transiciones ausentes para conservar la representación parcial del proyecto.
    Devuelve (afd_minimizado, estadisticas).
    """
    n, m = afd.n, len(afd.atomos)
    if n == 0:
        raise ValueError("No se puede minimizar un AFD sin estados")
    sink = n

    # Alcanzables considerando el estado trampa implícito.
    alcanzables = {afd.inicio}
    pila = [afd.inicio]
    while pila:
        estado = pila.pop()
        for k in range(m):
            destino = afd.delta.get((estado, k), sink) if estado != sink else sink
            if destino not in alcanzables:
                alcanzables.add(destino)
                pila.append(destino)
    # El sumidero se incluye siempre en la partición, aunque el AFD ya sea completo.
    estados = sorted(alcanzables | {sink})
    finales = set(afd.finales) & alcanzables

    # Partición inicial: estados finales y no finales.
    bloques = []
    if finales:
        bloques.append(set(finales))
    no_finales = set(estados) - finales
    if no_finales:
        bloques.append(no_finales)

    def destino_completo(q, k):
        if q == sink:
            return sink
        return afd.delta.get((q, k), sink)

    # Refinamiento hasta que ningún estado pueda separarse de su bloque.
    while True:
        bloque_de = {q: i for i, bloque in enumerate(bloques) for q in bloque}
        nuevos = []
        cambio = False
        for bloque in bloques:
            grupos = {}
            for q in sorted(bloque):
                firma = tuple(bloque_de[destino_completo(q, k)] for k in range(m))
                grupos.setdefault(firma, set()).add(q)
            nuevos.extend(grupos.values())
            if len(grupos) > 1:
                cambio = True
        bloques = nuevos
        if not cambio:
            break

    bloque_de = {q: i for i, bloque in enumerate(bloques) for q in bloque}
    bloque_sink = bloque_de[sink]
    bloque_inicio = bloque_de[afd.inicio]

    # Numeración BFS desde el bloque inicial; se omite la clase trampa,
    # salvo que sea también el bloque inicial (lenguaje vacío).
    orden_bloques = [bloque_inicio]
    id_nuevo = {bloque_inicio: 0}
    cola = [bloque_inicio]
    delta_nuevo = {}
    while cola:
        b = cola.pop(0)
        representante = min(bloques[b])
        for k in range(m):
            destino = bloque_de[destino_completo(representante, k)]
            if destino == bloque_sink and bloque_inicio != bloque_sink:
                continue
            if destino not in id_nuevo:
                id_nuevo[destino] = len(id_nuevo)
                orden_bloques.append(destino)
                cola.append(destino)
            delta_nuevo[(id_nuevo[b], k)] = id_nuevo[destino]

    finales_nuevos = {
        id_nuevo[b] for b in orden_bloques
        if any(q in afd.finales for q in bloques[b])
    }
    subconjuntos = []
    for b in orden_bloques:
        originales = sorted(q for q in bloques[b] if q != sink)
        subconjuntos.append(originales)

    minimo = AFD(len(orden_bloques), list(afd.atomos), delta_nuevo, 0,
                 finales_nuevos, subconjuntos)
    estadisticas = {
        "estados_originales": afd.n,
        "estados_alcanzables": len(alcanzables - {sink}),
        "estados_inaccesibles": afd.n - len(alcanzables - {sink}),
        "estados_minimizados": minimo.n,
        "estados_reducidos": afd.n - minimo.n,
        "bloques_equivalencia": len(bloques),
    }
    return minimo, estadisticas
