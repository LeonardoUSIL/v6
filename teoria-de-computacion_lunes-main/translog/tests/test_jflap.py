import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).parent.parent))

from compilador import AUTOMATAS, AUTOMATA_GUIA_COMPLETA
from compilador.jflap import acepta_jff, analizar_jff, exportar_afd, exportar_afnd


class PruebasExportacionJFLAP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.afnd = exportar_afnd(AUTOMATA_GUIA_COMPLETA["afnd"], "AFND completo")
        cls.afd = exportar_afd(AUTOMATA_GUIA_COMPLETA["afd"], "AFD completo")
        cls.maquina_afnd = analizar_jff(cls.afnd)
        cls.maquina_afd = analizar_jff(cls.afd)

    def test_formato_xml_jflap_71(self):
        for contenido in (self.afnd, self.afd):
            raiz = ET.fromstring(contenido)
            self.assertEqual(raiz.tag, "structure")
            self.assertEqual(raiz.findtext("type"), "fa")
            self.assertIsNotNone(raiz.find("automaton"))

    def test_un_estado_inicial_y_estados_finales(self):
        for maquina in (self.maquina_afnd, self.maquina_afd):
            self.assertIn(maquina["inicial"], maquina["estados"])
            self.assertTrue(maquina["finales"])
            self.assertTrue(maquina["finales"].issubset(maquina["estados"]))

    def test_afnd_conserva_transiciones_epsilon(self):
        self.assertTrue(any(simbolo is None for _, simbolo, _ in self.maquina_afnd["transiciones"]))
        self.assertTrue(any(simbolo is not None for _, simbolo, _ in self.maquina_afnd["transiciones"]))

    def test_transiciones_son_simbolos_individuales(self):
        for maquina in (self.maquina_afnd, self.maquina_afd):
            for _, simbolo, _ in maquina["transiciones"]:
                self.assertTrue(simbolo is None or len(simbolo) == 1)

    def test_afd_es_determinista_y_completo(self):
        salidas = {}
        for origen, simbolo, destino in self.maquina_afd["transiciones"]:
            self.assertIsNotNone(simbolo, "El AFD no debe tener transiciones epsilon")
            clave = (origen, simbolo)
            self.assertNotIn(clave, salidas, f"Más de una transición para {clave}")
            salidas[clave] = destino

        alfabeto = self.maquina_afd["alfabeto"]
        for estado in self.maquina_afd["estados"]:
            for simbolo in alfabeto:
                self.assertIn((estado, simbolo), salidas,
                              f"Falta delta({estado}, {simbolo!r})")

    def test_afnd_y_afd_aceptan_y_rechazan_las_mismas_cadenas(self):
        validas = [
            "Guia: GR-LIM-2026-000123",
            "Guia: GR-CAL-2027-999999",
            "Guia: GR-ATE-2000-000001",
            "Guia: GR-SJL-2099-123456",
            "Guia:GR-SMP-2026-000123",
            "Guia: GR-VES-2026-000123",
        ]
        invalidas = [
            "Guia: GR-LMA-2026-000123",
            "Guia: GR-LIM-1999-000123",
            "Guia: GR-LIM-2100-000123",
            "Guia: GR-LIM-2026-00012",
            "Guia: GR-LIM-2026-00012A",
            "Guia: GR-LIM-2026-000123X",
            "Guia: GR-LIM-202-000123",
            "Guia: GR-LIM-2026-",
            "GR-LIM-2026-000123",
        ]
        for cadena in validas:
            with self.subTest(cadena=cadena):
                self.assertTrue(acepta_jff(self.afnd, cadena))
                self.assertTrue(acepta_jff(self.afd, cadena))
        for cadena in invalidas:
            with self.subTest(cadena=cadena):
                self.assertFalse(acepta_jff(self.afnd, cadena))
                self.assertFalse(acepta_jff(self.afd, cadena))

    def test_exportaciones_por_token(self):
        for nombre, datos in AUTOMATAS.items():
            with self.subTest(token=nombre):
                afnd = analizar_jff(exportar_afnd(datos["afnd"], f"AFND {nombre}"))
                afd = analizar_jff(exportar_afd(datos["afd"], f"AFD {nombre}"))
                self.assertTrue(afnd["finales"])
                self.assertTrue(afd["finales"])


if __name__ == "__main__":
    unittest.main()
