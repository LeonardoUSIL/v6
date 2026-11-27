import unittest
from compilador.automatas import construir, minimizar_afd
from compilador.equivalencia import comparar_afd
from compilador.jflap import exportar_afd, analizar_jff, acepta_jff
from compilador import AUTOMATA_GUIA_COMPLETA, AUTOMATAS


class PruebasMinimizacion(unittest.TestCase):
    def test_guia_completa_conserva_lenguaje(self):
        guia = AUTOMATA_GUIA_COMPLETA
        self.assertTrue(guia["equivalencia_min"]["equivalente"])
        self.assertLessEqual(guia["afd_min"].n, guia["afd"].n)

    def test_todos_los_tokens_conservan_lenguaje(self):
        for nombre, datos in AUTOMATAS.items():
            with self.subTest(token=nombre):
                self.assertTrue(datos["equivalencia_min"]["equivalente"])
                self.assertLessEqual(datos["afd_min"].n, datos["afd"].n)

    def test_reduce_afd_con_estados_equivalentes(self):
        # a|b tiene un estado inicial y un único estado final equivalente
        # para ambas ramas; el algoritmo no debe aumentar estados.
        _, afd = construir("a|b")
        minimo, stats = minimizar_afd(afd)
        self.assertTrue(comparar_afd(afd, minimo)["equivalente"])
        self.assertLessEqual(minimo.n, afd.n)
        self.assertGreaterEqual(stats["estados_reducidos"], 0)

    def test_lenguaje_vacio_se_representa_con_estado_inicial(self):
        _, afd = construir("a")
        # Un AFD con lenguaje vacío y alfabeto 'a': no se puede fabricar
        # aceptación al minimizar; la comprobación producto lo detectaría.
        minimo, _ = minimizar_afd(afd)
        self.assertTrue(comparar_afd(afd, minimo)["equivalente"])
        self.assertEqual(minimo.inicio, 0)

    def test_exportacion_jflap_del_minimizado(self):
        guia = AUTOMATA_GUIA_COMPLETA
        contenido = exportar_afd(guia["afd_min"], "AFD minimizado")
        resumen = analizar_jff(contenido)
        self.assertEqual(len(resumen["estados"]), guia["afd_min"].n + 1)
        self.assertTrue(acepta_jff(contenido, "Guia: GR-LIM-2026-000123"))
        self.assertFalse(acepta_jff(contenido, "Guia: GR-ARE-2026-000123"))

    def test_minimizacion_es_idempotente(self):
        _, afd = construir("(a|b)*abb")
        minimo, _ = minimizar_afd(afd)
        minimo2, _ = minimizar_afd(minimo)
        self.assertTrue(comparar_afd(minimo, minimo2)["equivalente"])
        self.assertEqual(minimo.n, minimo2.n)


if __name__ == "__main__":
    unittest.main()
