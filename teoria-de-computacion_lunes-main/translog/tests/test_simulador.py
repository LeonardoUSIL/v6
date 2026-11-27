import json
import unittest

from compilador import AUTOMATA_GUIA_COMPLETA


class PruebasDatosSimulador(unittest.TestCase):
    def setUp(self):
        self.datos = AUTOMATA_GUIA_COMPLETA["simulador"]

    def test_datos_se_pueden_serializar_a_json(self):
        json.dumps(self.datos, ensure_ascii=False)

    def test_afnd_incluye_transiciones_epsilon(self):
        transiciones = self.datos["afnd"]["transiciones"]
        self.assertTrue(any(t["epsilon"] for t in transiciones))
        self.assertTrue(all(t["simbolos"] == [] for t in transiciones if t["epsilon"]))

    def test_destinos_y_origenes_estan_en_el_conjunto_de_estados(self):
        for nombre in ("afnd", "afd"):
            automata = self.datos[nombre]
            estados = set(range(automata["n"]))
            self.assertIn(automata["inicio"], estados)
            self.assertTrue(set(automata["finales"]).issubset(estados))
            for t in automata["transiciones"]:
                self.assertIn(t["origen"], estados)
                self.assertIn(t["destino"], estados)

    def test_afd_no_tiene_transiciones_epsilon_y_es_determinista(self):
        vistos = set()
        for t in self.datos["afd"]["transiciones"]:
            self.assertTrue(t["simbolos"])
            clave = (t["origen"], tuple(t["simbolos"]))
            self.assertNotIn(clave, vistos)
            vistos.add(clave)


if __name__ == "__main__":
    unittest.main()
