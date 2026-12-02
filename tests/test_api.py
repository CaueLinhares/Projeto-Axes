import tempfile
import unittest
from pathlib import Path
from decimal import Decimal
import sqlite3
from contextlib import closing

from fastapi.testclient import TestClient

from api.main import criar_app
from okr_core import OKRCore


class APITest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        caminho = Path(self.tmp.name) / 'isolado.db'
        core = self.core = OKRCore(caminho)
        self.caminho = caminho
        self.area = core.cadastrar_area('Área fictícia')
        self.colaborador = core.cadastrar_colaborador('Pessoa fictícia', self.area)
        self.ciclo = core.cadastrar_ciclo(2027, 1)
        self.objetivo = core.cadastrar_objetivo('Objetivo fictício', self.area, self.ciclo, self.colaborador)
        self.kr = core.cadastrar_kr('KR fictício', self.objetivo, 0, 3, 'un', 'aumentar')
        core.registrar_checkin(self.kr, 2027, 1, 1)
        self.client = TestClient(criar_app(caminho))
        self.addCleanup(self.client.close)

    def test_saude_e_entidades(self):
        self.assertEqual(self.client.get('/saude').json(), {'status': 'ok'})
        for nome, id in [('areas', self.area), ('colaboradores', self.colaborador),
                         ('ciclos', self.ciclo), ('objetivos', self.objetivo), ('krs', self.kr)]:
            with self.subTest(nome=nome):
                self.assertEqual(self.client.get('/' + nome).json()[0]['id'], id)
                self.assertEqual(self.client.get(f'/{nome}/{id}').json()['id'], id)
                self.assertEqual(self.client.get(f'/{nome}/999').status_code, 404)
                self.assertEqual(self.client.get(f'/{nome}/0').status_code, 422)

    def test_historico_e_consolidacoes(self):
        historico = self.client.get(f'/krs/{self.kr}/checkins').json()
        self.assertEqual(historico[0]['progresso'], str(OKRCore.calcular_progresso(0, 3, 1)))
        for nome, id in [('areas', self.area), ('ciclos', self.ciclo),
                         ('objetivos', self.objetivo), ('krs', self.kr)]:
            resposta = self.client.get(f'/{nome}/{id}/progresso')
            self.assertEqual(resposta.status_code, 200)
            self.assertEqual(resposta.json()['progresso'], historico[0]['progresso'])
            self.assertEqual(self.client.get(f'/{nome}/999/progresso').status_code, 404)
        self.assertEqual(self.client.get('/krs/999/checkins').status_code, 404)

    def test_analytics_alertas_e_validacao(self):
        dados = self.client.get('/analytics', params={'referencia': '2027-03-01'}).json()
        self.assertEqual(dados['referencia'], '2027-03-01')
        self.assertIsInstance(dados['krs'][0]['progresso_esperado'], str)
        alertas = self.client.get('/alertas', params={'referencia': '2027-03-01'}).json()
        self.assertEqual(alertas['alertas'], dados['resumo']['alertas'])
        for data in ('2027-02-30', '2027-2-01', ''):
            self.assertEqual(self.client.get('/analytics', params={'referencia': data}).status_code, 422)
        self.assertEqual(self.client.get('/krs/abc').status_code, 422)
        self.assertEqual(self.client.post('/areas', json={'nome': 'X'}).status_code, 405)
        self.assertEqual(self.client.get('/openapi.json').status_code, 200)
        self.assertEqual(self.client.get('/docs').status_code, 200)

    def test_historico_ordenado_e_kr_sem_checkin(self):
        self.core.registrar_checkin(self.kr, 2027, 3, 4, 'superou')
        self.core.registrar_checkin(self.kr, 2027, 2, 0, 'regressão')
        vazio = self.core.cadastrar_kr('Sem check-in', self.objetivo, 10, 0, 'dias', 'diminuir')
        resposta = self.client.get(f'/krs/{self.kr}/checkins').json()
        self.assertEqual([item['mes'] for item in resposta], [1, 2, 3])
        self.assertEqual([Decimal(item['progresso']) for item in resposta],
                         [OKRCore.calcular_progresso(0, 3, 1), Decimal(0), OKRCore.calcular_progresso(0, 3, 4)])
        self.assertEqual(resposta[1]['observacao'], 'regressão')
        self.assertEqual(self.client.get(f'/krs/{vazio}/checkins').json(), [])
        self.assertEqual(self.client.get(f'/krs/{vazio}/progresso').json(),
                         {'progresso': None, 'status': 'sem check-in', 'krs_total': 1,
                          'krs_com_checkin': 0, 'krs_sem_checkin': 1})
        consolidado = self.client.get(f'/objetivos/{self.objetivo}/progresso').json()
        self.assertEqual(consolidado['progresso'], resposta[-1]['progresso'])
        self.assertEqual((consolidado['krs_total'], consolidado['krs_com_checkin'],
                          consolidado['krs_sem_checkin']), (2, 1, 1))
        self.assertEqual(consolidado['status'], 'meta superada')

    def test_analytics_corte_mensal_e_alertas(self):
        self.core.registrar_checkin(self.kr, 2027, 2, 0)
        fevereiro = self.client.get('/analytics?referencia=2027-02-28').json()
        marco = self.client.get('/analytics?referencia=2027-03-01').json()
        self.assertEqual(fevereiro['krs'][0]['progresso'], str(OKRCore.calcular_progresso(0, 3, 1)))
        self.assertEqual(marco['krs'][0]['progresso'], '0')
        self.assertEqual(marco['krs'][0]['tendencia'], 'regressão')
        self.assertIn('regressão', [alerta['tipo'] for alerta in marco['resumo']['alertas']])
        self.assertEqual(self.client.get('/alertas?referencia=2027-03-01').json()['alertas'],
                         marco['resumo']['alertas'])
        anterior = self.client.get('/analytics?referencia=2026-12-31').json()
        self.assertIsNone(anterior['krs'][0]['progresso'])
        self.assertIsNone(anterior['resumo']['progresso_medio'])

    def test_parametros_invalidos_e_metodos_de_escrita(self):
        for rota in ('/analytics', '/alertas'):
            for valor in ('2027-02-29', '2027-13-01', '2027-01-00', '2027-1-01', 'x', ''):
                with self.subTest(rota=rota, valor=valor):
                    self.assertEqual(self.client.get(rota, params={'referencia': valor}).status_code, 422)
        for rota in ('/krs/0/checkins', '/krs/-1/progresso', '/areas/abc/progresso'):
            self.assertEqual(self.client.get(rota).status_code, 422)
        for metodo in ('post', 'put', 'patch', 'delete'):
            for rota in ('/areas', f'/krs/{self.kr}', f'/krs/{self.kr}/checkins', '/analytics'):
                self.assertEqual(getattr(self.client, metodo)(rota).status_code, 405)

    def test_consultas_preservam_banco_existente(self):
        def estado():
            with closing(sqlite3.connect(self.caminho)) as banco:
                return (banco.execute('SELECT * FROM areas').fetchall(),
                        banco.execute('SELECT * FROM krs').fetchall(),
                        banco.execute('SELECT * FROM checkins').fetchall(),
                        banco.execute('PRAGMA integrity_check').fetchone())
        antes = estado()
        for rota in ('/areas', f'/krs/{self.kr}/checkins', f'/areas/{self.area}/progresso',
                     '/analytics?referencia=2027-03-01', '/alertas?referencia=2027-03-01'):
            self.assertEqual(self.client.get(rota).status_code, 200)
        self.assertEqual(estado(), antes)
        self.assertEqual(estado()[-1], ('ok',))


if __name__ == '__main__':
    unittest.main()
