import sqlite3
import tempfile
import unittest
from contextlib import closing
from decimal import Decimal
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import okr
from okr_core import OKRCore


class TestCheckins(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.addCleanup(self.pasta.cleanup)
        self.caminho = Path(self.pasta.name) / "teste.db"
        self.banco = OKRCore(self.caminho)
        area = self.banco.cadastrar_area("Área")
        ciclo = self.banco.cadastrar_ciclo(2027, 2)
        objetivo = self.banco.cadastrar_objetivo("Objetivo", area, ciclo)
        self.kr = self.banco.cadastrar_kr("Aumentar", objetivo, 10, 20, "%", "aumentar")
        self.reducao = self.banco.cadastrar_kr("Reduzir", objetivo, 45, 30, "dias", "diminuir")

    def test_historico_persistente_ordenado_e_independente(self):
        self.banco.registrar_checkin(self.kr, 2027, 6, 25, "  superou  ")
        self.banco.registrar_checkin(self.kr, 2027, 4, 5)
        self.banco.registrar_checkin(self.reducao, 2027, 4, 30, "")
        reaberto = OKRCore(self.caminho)
        historico = reaberto.historico_checkins(self.kr)
        self.assertEqual([r["mes"] for r in historico], [4, 6])
        self.assertEqual([r["progresso"] for r in historico], [-50, 150])
        self.assertEqual(historico[1]["observacao"], "superou")
        self.assertTrue(historico[0]["data_registro"])
        self.assertEqual(reaberto.historico_checkins(self.reducao)[0]["progresso"], 100)
        self.assertIsNone(reaberto.historico_checkins(self.reducao)[0]["observacao"])
        self.assertEqual(len(reaberto.listar("krs")), 2)

    def test_duplicidade_e_chave_estrangeira(self):
        self.banco.registrar_checkin(self.kr, 2027, 4, 15)
        with self.assertRaises(sqlite3.IntegrityError):
            self.banco.registrar_checkin(self.kr, 2027, 4, 16)
        with self.assertRaises(sqlite3.IntegrityError):
            with self.banco.conectar() as conexao:
                conexao.execute("INSERT INTO checkins (kr_id, ano, mes, valor_realizado) VALUES (999, 2027, 4, 1)")
        self.assertEqual(len(self.banco.historico_checkins(self.kr)), 1)

    def test_validacao(self):
        for ano, mes in [(2026, 4), (2027, 3), (2027, 7), (2027, 0), (2027, 13), (2027, 4.0), (True, 4)]:
            with self.subTest(ano=ano, mes=mes), self.assertRaises(ValueError):
                self.banco.registrar_checkin(self.kr, ano, mes, 10)
        for valor in [float('nan'), float('inf'), float('-inf'), 'abc', None]:
            with self.subTest(valor=valor), self.assertRaises(ValueError):
                self.banco.registrar_checkin(self.kr, 2027, 4, valor)
        with self.assertRaises(ValueError):
            self.banco.registrar_checkin(999, 2027, 4, 10)
        with self.assertRaises(ValueError):
            self.banco.historico_checkins(999)
        self.assertEqual(self.banco.historico_checkins(self.kr), [])

    def test_progresso_aumento_e_reducao(self):
        for inicial, meta, valores in [(10, 20, (5, 10, 15, 20, 25)), (45, 30, (50, 45, 37.5, 30, 25))]:
            resultados = [self.banco.calcular_progresso(inicial, meta, v) for v in valores]
            for atual, esperado in zip(resultados, (-50 if inicial == 10 else -100 / 3, 0, 50, 100, 150 if inicial == 10 else 400 / 3)):
                self.assertAlmostEqual(float(atual), esperado)

    def test_progresso_valores_extremos(self):
        self.assertEqual(self.banco.calcular_progresso(-1e308, 1e308, 1e308), 100)
        self.assertGreater(self.banco.calcular_progresso(0, 5e-324, 1e308), Decimal('1e600'))

    def test_menu_checkins_e_entradas_invalidas(self):
        entradas = iter([
            '7', str(self.kr), '2027', '4', '15,5', 'nota',
            '7', str(self.kr), '2027', '4', '16', '',
            '7', str(self.kr), '2027', '7', '16', '',
            '7', str(self.kr), '2027', '5', 'nan', '',
            '8', str(self.kr), '0',
        ])
        saida = StringIO()
        with patch.object(okr, 'ARQUIVO', self.caminho), patch('builtins.input', side_effect=entradas), patch('sys.stdout', saida):
            okr.executar()
        texto = saida.getvalue()
        self.assertIn('Já existe um check-in', texto)
        self.assertIn('período deve pertencer', texto)
        self.assertIn('número finito', texto)
        self.assertIn('2027-04: 15.5 | progresso: 55.00%', texto)
        self.assertIn('nota', texto)
        self.assertEqual(len(self.banco.historico_checkins(self.kr)), 1)

    def test_banco_anterior_preservado(self):
        caminho = Path(self.pasta.name) / 'legado.db'
        with closing(sqlite3.connect(caminho)) as conexao, conexao:
            conexao.executescript('''
                CREATE TABLE areas (id INTEGER PRIMARY KEY, nome TEXT NOT NULL UNIQUE COLLATE NOCASE);
                INSERT INTO areas VALUES (42, 'LEGADO');
                CREATE TABLE ciclos (id INTEGER PRIMARY KEY, ano INTEGER NOT NULL, trimestre INTEGER NOT NULL);
                INSERT INTO ciclos VALUES (17, 2027, 2);
                CREATE TABLE objetivos (id INTEGER PRIMARY KEY, titulo TEXT NOT NULL, area_id INTEGER NOT NULL, ciclo_id INTEGER NOT NULL, responsavel_id INTEGER);
                INSERT INTO objetivos VALUES (23, 'Objetivo legado', 42, 17, NULL);
                CREATE TABLE krs (id INTEGER PRIMARY KEY, descricao TEXT NOT NULL, objetivo_id INTEGER NOT NULL, valor_inicial REAL NOT NULL, meta REAL NOT NULL, unidade TEXT NOT NULL, direcao TEXT NOT NULL, responsavel_id INTEGER);
                INSERT INTO krs VALUES (9, 'KR legado', 23, 10, 20, '%', 'aumentar', NULL);
            ''')
        legado = OKRCore(caminho)
        self.assertEqual(legado.listar('areas')[0]['nome'], 'LEGADO')
        self.assertEqual(legado.listar('krs')[0]['id'], 9)
        legado.registrar_checkin(9, 2027, 5, 15)
        self.assertEqual(OKRCore(caminho).historico_checkins(9)[0]['progresso'], 50)
        with legado.conectar() as conexao:
            self.assertEqual(conexao.execute('PRAGMA integrity_check').fetchone()[0], 'ok')
            self.assertEqual(conexao.execute('PRAGMA foreign_key_check').fetchall(), [])


if __name__ == "__main__":
    unittest.main()
