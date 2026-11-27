import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from compilador.automatas import construir
from compilador.equivalencia import comparar_afd
from compilador import AUTOMATA_GUIA_COMPLETA, AUTOMATAS


class PruebasEquivalencia(unittest.TestCase):
    def test_guia_completa_equivalente(self):
        r = AUTOMATA_GUIA_COMPLETA["equivalencia"]
        self.assertTrue(r["equivalente"])
        self.assertGreater(r["pares_explorados"], 0)

    def test_tokens_equivalentes(self):
        for nombre, a in AUTOMATAS.items():
            with self.subTest(token=nombre):
                self.assertTrue(a["equivalencia"]["equivalente"])

    def test_detecta_diferencia_y_da_contraejemplo(self):
        _, a = construir("a")
        _, b = construir("b")
        r = comparar_afd(a, b)
        self.assertFalse(r["equivalente"])
        self.assertIn(r["contraejemplo"], ("a", "b"))

    def test_equivalencia_no_depende_de_estados_trampa_explicitos(self):
        _, a = construir("a")
        _, b = construir("a|b")
        self.assertFalse(comparar_afd(a, b)["equivalente"])


if __name__ == "__main__":
    unittest.main()
