import tempfile
import unittest
from pathlib import Path
from datetime import date
from decimal import Decimal
from unittest.mock import patch
from contextlib import closing

from okr_core import OKRCore
from okr_analytics import OKRAnalytics
import okr


class AnalyticsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.core = OKRCore(Path(self.tmp.name) / 'dados.db')
        self.area = self.core.cadastrar_area('A')
        self.ciclo = self.core.cadastrar_ciclo(2027, 1)
        obj = self.core.cadastrar_objetivo('Objetivo', self.area, self.ciclo)
        self.kr = self.core.cadastrar_kr('KR', obj, 100, 0, 'dias', 'diminuir')
        self.analytics = OKRAnalytics(self.core)

    def test_limites_ausencia_e_atrasos(self):
        antes = self.analytics.analisar('2026-12-31')['krs'][0]
        self.assertEqual(antes['meses_encerrados'], 0)
        self.assertIsNone(antes['progresso'])
        self.assertIsNone(antes['tendencia'])
        self.assertEqual(antes['alertas'], [])
        fim_janeiro = self.analytics.analisar('2027-01-31')['krs'][0]
        self.assertEqual(fim_janeiro['meses_encerrados'], 0)
        fevereiro = self.analytics.analisar('2027-02-01')['krs'][0]
        self.assertEqual(fevereiro['checkins_atrasados'], ['2027-01'])
        self.assertEqual(fevereiro['alertas'][0]['gravidade'], 'média')
        abril = self.analytics.analisar('2027-04-01')['krs'][0]
        self.assertEqual(abril['progresso_esperado'], 100)
        self.assertEqual(len(abril['checkins_atrasados']), 3)
        self.assertEqual(abril['alertas'][0]['gravidade'], 'alta')

    def test_historico_futuro_zero_e_tendencias(self):
        self.core.registrar_checkin(self.kr, 2027, 1, 100)
        self.core.registrar_checkin(self.kr, 2027, 2, 80)
        self.core.registrar_checkin(self.kr, 2027, 3, 90)
        jan = self.analytics.analisar(date(2027, 1, 15))['krs'][0]
        self.assertIsNone(jan['progresso'])
        self.assertIsNone(jan['tendencia'])
        fev = self.analytics.analisar('2027-02-01')['krs'][0]
        self.assertEqual(fev['progresso'], 0)
        self.assertIsNone(fev['tendencia'])
        marco = self.analytics.analisar('2027-03-01')['krs'][0]
        self.assertEqual(marco['tendencia'], 'evolução positiva')
        self.assertEqual(marco['variacao'], 20)
        abril = self.analytics.analisar('2027-04-01')['krs'][0]
        self.assertEqual(abril['tendencia'], 'regressão')
        self.assertIn('alta', [a['gravidade'] for a in abril['alertas']])
        self.assertIn('abaixo do esperado', [a['tipo'] for a in abril['alertas']])

    def test_estagnacao_e_resumos(self):
        area2 = self.core.cadastrar_area('B')
        ciclo2 = self.core.cadastrar_ciclo(2027, 2)
        obj2 = self.core.cadastrar_objetivo('Outro', area2, ciclo2)
        outro = self.core.cadastrar_kr('Outro', obj2, 0, 10, 'un', 'aumentar')
        self.core.registrar_checkin(self.kr, 2027, 1, 100)
        self.core.registrar_checkin(self.kr, 2027, 2, 100)
        self.core.registrar_checkin(outro, 2027, 4, 12)
        analise = self.analytics.analisar('2027-03-01')
        self.assertEqual(analise['krs'][0]['tendencia'], 'estagnação')
        self.assertEqual(analise['resumo']['progresso_medio'], Decimal(0))
        self.assertEqual(analise['resumo']['krs_sem_checkin'], 1)
        self.assertEqual(analise['resumo']['total_alertas'], 2)
        self.assertEqual(analise['resumo']['alertas_por_gravidade']['média'], 2)
        self.assertIsNone(analise['areas'][1]['progresso_medio'])
        self.assertIsNone(analise['ciclos'][1]['progresso_medio'])
        posterior = self.analytics.analisar('2027-05-01')
        self.assertEqual(posterior['resumo']['metas_atingidas'], 1)
        self.assertEqual(posterior['resumo']['progresso_medio'], 60)

    def test_competencias_fechadas_em_transicao_de_trimestre(self):
        ciclo2 = self.core.cadastrar_ciclo(2027, 2)
        obj = self.core.cadastrar_objetivo('Próximo', self.area, ciclo2)
        proximo = self.core.cadastrar_kr('Próximo KR', obj, 0, 10, 'un', 'aumentar')
        self.core.registrar_checkin(self.kr, 2027, 3, 0)
        self.core.registrar_checkin(proximo, 2027, 4, 10)
        for data in ('2027-03-01', '2027-03-31'):
            with self.subTest(data=data):
                analise = self.analytics.analisar(data)
                self.assertIsNone(analise['krs'][0]['progresso'])
                self.assertEqual(analise['resumo']['krs_com_checkin'], 0)
                self.assertEqual(analise['krs'][0]['checkins_atrasados'], ['2027-01', '2027-02'])
        for data in ('2027-04-01', '2027-04-30'):
            with self.subTest(data=data):
                analise = self.analytics.analisar(data)
                self.assertEqual(analise['krs'][0]['progresso'], 100)
                self.assertIsNone(analise['krs'][1]['progresso'])
                self.assertEqual(analise['resumo']['progresso_medio'], 100)
                self.assertIsNone(analise['ciclos'][1]['progresso_medio'])
                self.assertEqual(analise['krs'][1]['alertas'], [])
        maio = self.analytics.analisar('2027-05-01')
        self.assertEqual(maio['krs'][1]['progresso'], 100)
        self.assertEqual(maio['resumo']['metas_atingidas'], 2)
        self.assertEqual(maio['krs'][1]['checkins_atrasados'], [])

    def test_fronteiras_e_expectativa_exata(self):
        for data, meses in [('2026-12-31', 0), ('2027-01-31', 0),
                            ('2027-02-01', 1), ('2027-03-01', 2),
                            ('2027-04-01', 3), ('2028-01-01', 3)]:
            with self.subTest(data=data):
                kr = self.analytics.analisar(data)['krs'][0]
                self.assertEqual(kr['meses_encerrados'], meses)
                self.assertAlmostEqual(float(kr['progresso_esperado']), meses * 100 / 3)
        obj = self.core.listar('objetivos')[0]['id']
        kr_id = self.core.cadastrar_kr('Terço', obj, 0, 3, 'un', 'aumentar')
        self.core.registrar_checkin(kr_id, 2027, 1, 1)
        kr = self.analytics.analisar('2027-02-01')['krs'][1]
        self.assertEqual(kr['progresso'], kr['progresso_esperado'])
        self.assertNotIn('abaixo do esperado', [a['tipo'] for a in kr['alertas']])

    def test_lacuna_e_contagem_alertas(self):
        self.core.registrar_checkin(self.kr, 2027, 1, 40)
        self.core.registrar_checkin(self.kr, 2027, 3, 80)
        resultado = self.analytics.analisar('2027-04-01')
        self.assertEqual(resultado['krs'][0]['checkins_atrasados'], ['2027-02'])
        self.assertEqual(resultado['krs'][0]['tendencia'], 'regressão')
        self.assertEqual(resultado['resumo']['total_alertas'], 3)
        self.assertEqual(resultado['resumo']['alertas_por_gravidade'], {'alta': 1, 'média': 2})
        self.assertEqual(resultado['areas'][0]['total_alertas'], 3)
        self.assertEqual(resultado['ciclos'][0]['total_alertas'], 3)

    def test_banco_legado_sem_mutacao(self):
        import sqlite3
        caminho = Path(self.tmp.name) / 'legado.db'
        with closing(sqlite3.connect(caminho)) as banco, banco:
            banco.executescript('''
                CREATE TABLE areas (id INTEGER PRIMARY KEY, nome TEXT NOT NULL);
                INSERT INTO areas VALUES (42, 'LEGADO');
                CREATE TABLE ciclos (id INTEGER PRIMARY KEY, ano INTEGER NOT NULL, trimestre INTEGER NOT NULL);
                INSERT INTO ciclos VALUES (17, 2027, 1);
                CREATE TABLE objetivos (id INTEGER PRIMARY KEY, titulo TEXT NOT NULL, area_id INTEGER NOT NULL, ciclo_id INTEGER NOT NULL, responsavel_id INTEGER);
                INSERT INTO objetivos VALUES (23, 'Legado', 42, 17, NULL);
                CREATE TABLE krs (id INTEGER PRIMARY KEY, descricao TEXT NOT NULL, objetivo_id INTEGER NOT NULL, valor_inicial REAL NOT NULL, meta REAL NOT NULL, unidade TEXT NOT NULL, direcao TEXT NOT NULL, responsavel_id INTEGER);
                INSERT INTO krs VALUES (31, 'KR legado', 23, 0, 10, 'un', 'aumentar', NULL);
            ''')
        legado = OKRCore(caminho)
        with closing(sqlite3.connect(caminho)) as banco:
            antes = list(banco.iterdump())
        resultado = OKRAnalytics(legado).analisar('2027-02-01')
        with closing(sqlite3.connect(caminho)) as banco:
            self.assertEqual(antes, list(banco.iterdump()))
        self.assertEqual(resultado['krs'][0]['kr_id'], 31)
        self.assertIsNone(resultado['resumo']['progresso_medio'])

    def test_menu_e_data_invalida(self):
        with self.assertRaises(ValueError):
            self.analytics.analisar('2027-02-30')
        for valor in ('20270201', '2027-W05-1', 'texto'):
            with self.subTest(valor=valor), self.assertRaises(ValueError):
                self.analytics.analisar(valor)
        with patch.object(okr, 'ARQUIVO', Path(self.tmp.name) / 'dados.db'), \
             patch('builtins.input', side_effect=['12', '2027-02-30', '12', '2027-02-01', '0']), \
             patch('builtins.print') as saida:
            okr.executar()
        self.assertTrue(any('Data de referência inválida' in str(c) for c in saida.call_args_list))
        self.assertTrue(any('Resumo executivo:' in str(c) for c in saida.call_args_list))


if __name__ == '__main__':
    unittest.main()
