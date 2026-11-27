"""Minicompilador de guías de remisión - TransLog Perú S.A.C. (Flask, sin base de datos)."""
from pathlib import Path

from flask import Flask, abort, make_response, render_template, request, send_from_directory

from compilador import AUTOMATAS, AUTOMATA_GUIA_COMPLETA, PRODUCCIONES, TOKENS, compilar
from compilador.jflap import exportar_afd, exportar_afnd

BASE = Path(__file__).parent
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024          # 1 MB
EJEMPLO = (BASE / "ejemplos" / "guias_ejemplo.txt").read_text(encoding="utf-8")


def leer_texto(form, files):
    texto = form.get("contenido", "")
    archivo = files.get("archivo")
    if not texto.strip() and archivo and archivo.filename:
        datos = archivo.read()
        for cod in ("utf-8-sig", "latin-1"):
            try:
                return datos.decode(cod)
            except UnicodeDecodeError:
                continue
    return texto


@app.route("/", methods=["GET", "POST"])
def index():
    texto, resultado = EJEMPLO, None
    if request.method == "POST":
        texto = leer_texto(request.form, request.files)
        resultado = compilar(texto)
    return render_template("index.html", texto=texto, r=resultado, tokens=TOKENS,
                           automatas=AUTOMATAS, automata_guia=AUTOMATA_GUIA_COMPLETA, producciones=PRODUCCIONES)


@app.route("/ejemplo.txt")
def ejemplo():
    return send_from_directory(BASE / "ejemplos", "guias_ejemplo.txt", as_attachment=True)


def _respuesta_jflap(contenido, nombre):
    respuesta = make_response(contenido)
    respuesta.headers["Content-Type"] = "application/xml; charset=utf-8"
    respuesta.headers["Content-Disposition"] = f'attachment; filename="{nombre}"'
    respuesta.headers["X-Content-Type-Options"] = "nosniff"
    return respuesta


@app.route("/jflap/guia/<tipo>.jff")
def descargar_jflap_guia(tipo):
    if tipo == "afnd":
        contenido = exportar_afnd(AUTOMATA_GUIA_COMPLETA["afnd"], "AFND completo de guía")
    elif tipo == "afd":
        contenido = exportar_afd(AUTOMATA_GUIA_COMPLETA["afd"], "AFD completo de guía")
    else:
        abort(404)
    return _respuesta_jflap(contenido, f"guia_completa_{tipo}.jff")


@app.route("/jflap/guia/minimizado.jff")
def descargar_jflap_guia_minimizado():
    contenido = exportar_afd(AUTOMATA_GUIA_COMPLETA["afd_min"], "AFD minimizado de guía completa")
    return _respuesta_jflap(contenido, "guia_completa_afd_minimizado.jff")


@app.route("/jflap/token/<nombre>/afd-minimizado.jff")
def descargar_jflap_token_minimizado(nombre):
    automata = AUTOMATAS.get(nombre.upper())
    if automata is None:
        abort(404)
    contenido = exportar_afd(automata["afd_min"], f"AFD minimizado del token {nombre.upper()}")
    return _respuesta_jflap(contenido, f"token_{nombre.lower()}_afd_minimizado.jff")


@app.route("/jflap/token/<nombre>/<tipo>.jff")
def descargar_jflap_token(nombre, tipo):
    automata = AUTOMATAS.get(nombre.upper())
    if automata is None or tipo not in ("afnd", "afd"):
        abort(404)
    if tipo == "afnd":
        contenido = exportar_afnd(automata["afnd"], f"AFND del token {nombre.upper()}")
    else:
        contenido = exportar_afd(automata["afd"], f"AFD del token {nombre.upper()}")
    return _respuesta_jflap(contenido, f"token_{nombre.lower()}_{tipo}.jff")


if __name__ == "__main__":
    app.run(debug=False)
