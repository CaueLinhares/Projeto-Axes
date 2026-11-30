import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from okr_core import OKRCore
import okr


class Sprint02Test(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.core = OKRCore(Path(self.tmp.name) / "teste.db")
        self.area = self.core.cadastrar_area("Pessoas")
        self.pessoa = self.core.cadastrar_colaborador("Ana", self.area)
        self.ciclo = self.core.cadastrar_ciclo(2027, 1)
        self.obj = self.core.cadastrar_objetivo("Objetivo", self.area, self.ciclo, self.pessoa)
        self.kr = self.core.cadastrar_kr("KR", self.obj, 0, 10, "un", "aumentar", self.pessoa)

    def test_edicoes_e_responsaveis(self):
        self.core.editar_area(self.area, "Tecnologia")
        self.core.editar_colaborador(self.pessoa, "Bia", self.area)
        self.core.editar_objetivo(self.obj, "Novo", self.area, self.ciclo, None)
        self.core.editar_kr(self.kr, "Novo KR", self.obj, 10, 0, "dias", "diminuir", self.pessoa)
        self.assertEqual(self.core.listar("areas")[0]["nome"], "TECNOLOGIA")
        self.assertEqual(self.core.listar("colaboradores")[0]["nome"], "Bia")
        self.assertIsNone(self.core.listar("objetivos")[0]["responsavel_id"])
        self.assertEqual(self.core.listar("krs")[0]["responsavel_id"], self.pessoa)
        with self.assertRaises(ValueError):
            self.core.editar_kr(self.kr, "KR", self.obj, 0, 0, "un", "aumentar")

    def test_protecao_e_exclusao(self):
        self.core.registrar_checkin(self.kr, 2027, 1, 0)
        for tabela, id in (("areas", self.area), ("colaboradores", self.pessoa),
                           ("objetivos", self.obj), ("krs", self.kr)):
            with self.assertRaises(ValueError):
                self.core.excluir(tabela, id)
        for inicial, meta, direcao in ((1, 10, "aumentar"), (0, 20, "aumentar"), (10, 0, "diminuir")):
            with self.assertRaises(ValueError):
                self.core.editar_kr(self.kr, "KR", self.obj, inicial, meta, "un", direcao)
        outro_ciclo = self.core.cadastrar_ciclo(2027, 2)
        with self.assertRaises(ValueError):
            self.core.editar_objetivo(self.obj, "O", self.area, outro_ciclo)
        self.core.editar_kr(self.kr, "Renomeado", self.obj, 0, 10, "un", "aumentar")
        self.assertEqual(len(self.core.historico_checkins(self.kr)), 1)
        livre = self.core.cadastrar_area("Livre")
        self.core.excluir("areas", livre)
        self.assertEqual(len(self.core.listar("areas")), 1)

    def test_progresso_ultimo_checkin_e_status(self):
        outro = self.core.cadastrar_kr("Redução", self.obj, 10, 0, "un", "diminuir")
        self.assertEqual(self.core.progresso("objetivos", self.obj)["status"], "sem check-in")
        self.core.registrar_checkin(self.kr, 2027, 2, 10)
        self.core.registrar_checkin(self.kr, 2027, 1, 5)
        self.assertEqual(self.core.progresso("krs", self.kr)["status"], "meta atingida")
        self.core.registrar_checkin(outro, 2027, 1, 10)
        for tabela, id in (("objetivos", self.obj), ("areas", self.area), ("ciclos", self.ciclo)):
            resultado = self.core.progresso(tabela, id)
            self.assertEqual(resultado["progresso"], 50)
            self.assertEqual(resultado["krs_com_checkin"], 2)
        self.assertEqual(self.core.progresso("krs", outro)["progresso"], 0)
        self.assertEqual(self.core.progresso("krs", outro)["status"], "em andamento")
        self.core.registrar_checkin(outro, 2027, 2, -1)
        self.assertEqual(self.core.progresso("krs", outro)["status"], "meta superada")

    def test_menu_cancelamento_exclusao(self):
        with patch.object(okr, "ARQUIVO", self.core.caminho), patch("builtins.input", side_effect=["10", "areas", str(self.area), "N", "0"]), patch("builtins.print"):
            okr.executar()
        self.assertEqual(len(self.core.listar("areas")), 1)

    def test_responsaveis_e_mudancas_de_area(self):
        outra = self.core.cadastrar_area("Outra")
        pessoa = self.core.cadastrar_colaborador("Outra pessoa", outra)
        with self.assertRaises(ValueError):
            self.core.cadastrar_objetivo("Inválido", self.area, self.ciclo, pessoa)
        with self.assertRaises(ValueError):
            self.core.cadastrar_kr("Inválido", self.obj, 0, 1, "un", "aumentar", pessoa)
        with self.assertRaises(ValueError):
            self.core.editar_objetivo(self.obj, "O", self.area, self.ciclo, 99999)
        with self.assertRaises(ValueError):
            self.core.editar_kr(self.kr, "K", self.obj, 0, 10, "un", "aumentar", pessoa)
        with self.assertRaises(ValueError):
            self.core.editar_colaborador(self.pessoa, "Ana", outra)
        with self.assertRaises(ValueError):
            self.core.editar_objetivo(self.obj, "O", outra, self.ciclo, pessoa)
        self.assertEqual(self.core.listar("objetivos")[0]["area_id"], self.area)

    def test_unidade_area_e_transferencia_com_historico(self):
        outra = self.core.cadastrar_area("Outra")
        outro_obj = self.core.cadastrar_objetivo("Outro", self.area, self.ciclo)
        self.core.registrar_checkin(self.kr, 2027, 1, 5)
        with self.assertRaises(ValueError):
            self.core.editar_kr(self.kr, "KR", self.obj, 0, 10, "%", "aumentar")
        with self.assertRaises(ValueError):
            self.core.editar_kr(self.kr, "KR", outro_obj, 0, 10, "un", "aumentar")
        with self.assertRaises(ValueError):
            self.core.editar_objetivo(self.obj, "O", outra, self.ciclo)
        self.assertEqual(self.core.historico_checkins(self.kr)[0]["valor_realizado"], 5)

    def test_consolidacao_regressao_ausencia_e_pesos(self):
        vazio = self.core.cadastrar_kr("Vazio", self.obj, 0, 10, "un", "aumentar")
        outro_obj = self.core.cadastrar_objetivo("Segundo", self.area, self.ciclo)
        outro = self.core.cadastrar_kr("Outro", outro_obj, 0, 10, "un", "aumentar")
        self.core.registrar_checkin(self.kr, 2027, 1, -10)
        self.core.registrar_checkin(outro, 2027, 1, 30)
        self.assertEqual(self.core.progresso("krs", self.kr)["progresso"], -100)
        self.assertEqual(self.core.progresso("krs", vazio)["status"], "sem check-in")
        for tabela, id in (("areas", self.area), ("ciclos", self.ciclo)):
            resultado = self.core.progresso(tabela, id)
            self.assertEqual(resultado["progresso"], 100)
            self.assertEqual((resultado["krs_com_checkin"], resultado["krs_sem_checkin"]), (2, 1))

    def test_menu_entradas_invalidas_e_contagem(self):
        entradas = ["9", "krs", "abc", "10", "invalido", "11", "objetivos", "abc",
                    "11", "objetivos", str(self.obj), "0"]
        with patch.object(okr, "ARQUIVO", self.core.caminho), patch("builtins.input", side_effect=entradas), patch("builtins.print") as saida:
            okr.executar()
        texto = "\n".join(str(c.args[0]) for c in saida.call_args_list if c.args)
        self.assertGreaterEqual(texto.count("ERRO:"), 3)
        self.assertIn("KRs sem check-in: 1", texto)

    def test_banco_anterior_com_responsavel_de_outra_area_preservado(self):
        outra = self.core.cadastrar_area("Outra")
        with self.core.conectar() as banco:
            banco.execute("UPDATE colaboradores SET area_id=? WHERE id=?", (outra, self.pessoa))
        reaberto = OKRCore(self.core.caminho)
        self.assertEqual(reaberto.listar("objetivos")[0]["responsavel_id"], self.pessoa)
        with self.assertRaises(ValueError):
            reaberto.editar_objetivo(self.obj, "O", self.area, self.ciclo, self.pessoa)
        reaberto.editar_objetivo(self.obj, "O", self.area, self.ciclo, None)


if __name__ == "__main__":
    unittest.main()
