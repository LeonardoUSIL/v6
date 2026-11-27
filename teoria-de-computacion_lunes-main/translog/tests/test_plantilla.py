"""Pruebas de renderizado de la plantilla principal sin levantar el servidor."""
import json
import unittest
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, select_autoescape

from compilador import AUTOMATAS, AUTOMATA_GUIA_COMPLETA, PRODUCCIONES, TOKENS, compilar


class PruebasPlantilla(unittest.TestCase):
    def setUp(self):
        base = Path(__file__).resolve().parent.parent
        self.env = Environment(
            loader=FileSystemLoader(base / "templates"),
            autoescape=select_autoescape(["html"]),
        )
        self.env.filters["tojson"] = lambda value: json.dumps(value, ensure_ascii=False)
        self.env.globals["url_for"] = lambda endpoint, **kwargs: "/test/" + endpoint
        self.plantilla = self.env.get_template("index.html")

    def renderizar(self, contenido):
        resultado = compilar(contenido) if contenido is not None else None
        return self.plantilla.render(
            texto=contenido or "",
            r=resultado,
            tokens=TOKENS,
            automatas=AUTOMATAS,
            automata_guia=AUTOMATA_GUIA_COMPLETA,
            producciones=PRODUCCIONES,
        )

    def test_renderiza_compilacion_valida(self):
        html = self.renderizar("Guia: GR-LIM-2026-000123")
        self.assertIn("Resultado de la validación", html)
        self.assertIn("AFD minimizado", html)

    def test_muestra_todos_los_tokens_en_paneles_visibles(self):
        html = self.renderizar("Guia: GR-LIM-2026-000123")
        for nombre in ("GUIA", "DOS_PUNTOS", "PREFIJO", "GUION", "SEDE", "ANIO", "CORRELATIVO"):
            self.assertIn(f'id="panel-{nombre}"', html)
        self.assertNotIn('id="panel-DOS_PUNTOS" hidden', html)
        self.assertIn("Lexemas encontrados:", html)

    def test_muestra_afnd_y_afd_para_cada_guia_ingresada(self):
        contenido = "Guia: GR-LIM-2026-000123\nGuia: GR-CAL-2026-000124\nGuia: GR-SJL-2026-000125"
        html = self.renderizar(contenido)
        for nro in (1, 2, 3):
            self.assertIn(f'id="automata-guia-{nro}"', html)
        self.assertEqual(html.count("Autómata no determinista"), 3)
        self.assertEqual(html.count("Autómata determinista"), 3)
        self.assertIn("Guia: GR-CAL-2026-000124", html)

    def test_muestra_autómatas_también_para_guías_rechazadas(self):
        contenido = "Guia: GR-LIM-2026-000123\nGuia: GR-LMA-2026-000126"
        html = self.renderizar(contenido)
        self.assertIn('id="automata-guia-1"', html)
        self.assertIn('id="automata-guia-2"', html)
        self.assertIn("La cadena es rechazada", html)

    def test_renderiza_compilacion_invalida(self):
        html = self.renderizar("Guia: GR-LMA-2026-000126")
        self.assertIn("Inválida", html)

    def test_renderiza_pagina_inicial(self):
        html = self.renderizar(None)
        self.assertIn("Minicompilador de guías de remisión", html)


if __name__ == "__main__":
    unittest.main()
