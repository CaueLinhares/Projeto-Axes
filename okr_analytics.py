"""Análises determinísticas do OKR Core, sem alterar o banco de dados."""

from datetime import date, datetime
from decimal import Decimal, localcontext
import sqlite3
import re


class OKRAnalytics:
    def __init__(self, core):
        self.core = core

    @staticmethod
    def _data(referencia):
        if referencia is None:
            return date.today()
        if isinstance(referencia, datetime):
            return referencia.date()
        if isinstance(referencia, date):
            return referencia
        if isinstance(referencia, str):
            if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', referencia):
                raise ValueError("Data de referência inválida (use AAAA-MM-DD).")
            try:
                return date.fromisoformat(referencia)
            except ValueError as erro:
                raise ValueError("Data de referência inválida (use AAAA-MM-DD).") from erro
        raise ValueError("Data de referência inválida (use AAAA-MM-DD).")

    def analisar(self, referencia=None):
        """Retorna análises por KR, resumo e comparações por área e ciclo."""
        data = self._data(referencia)
        with self.core.conectar() as banco:
            banco.row_factory = sqlite3.Row
            areas = [dict(x) for x in banco.execute('SELECT id, nome FROM areas ORDER BY id')]
            ciclos = [dict(x) for x in banco.execute('SELECT id, ano, trimestre FROM ciclos ORDER BY ano, trimestre')]
            krs = [dict(x) for x in banco.execute('''SELECT k.*, o.area_id, o.ciclo_id,
                    c.ano, c.trimestre FROM krs k JOIN objetivos o ON o.id=k.objetivo_id
                    JOIN ciclos c ON c.id=o.ciclo_id ORDER BY k.id''')]
            checkins = [dict(x) for x in banco.execute('''SELECT kr_id, ano, mes, valor_realizado
                    FROM checkins WHERE ano < ? OR (ano = ? AND mes < ?)
                    ORDER BY ano, mes''', (data.year, data.year, data.month))]
        por_kr = {}
        for checkin in checkins:
            por_kr.setdefault(checkin['kr_id'], []).append(checkin)
        resultados = []
        for kr in krs:
            primeiro = (kr['trimestre'] - 1) * 3 + 1
            meses = [(kr['ano'], mes) for mes in range(primeiro, primeiro + 3)
                     if (kr['ano'], mes) < (data.year, data.month)]
            historico = por_kr.get(kr['id'], [])
            valores = [self.core.calcular_progresso(kr['valor_inicial'], kr['meta'], c['valor_realizado'])
                       for c in historico]
            with localcontext() as contexto:
                contexto.prec = 50
                esperado = Decimal(len(meses)) * 100 / 3
            atual = valores[-1] if valores else None
            variacao = valores[-1] - valores[-2] if len(valores) >= 2 else None
            tendencia = (None if variacao is None else 'evolução positiva' if variacao > 0
                         else 'regressão' if variacao < 0 else 'estagnação')
            presentes = {(c['ano'], c['mes']) for c in historico}
            atrasados = [f'{ano:04d}-{mes:02d}' for ano, mes in meses if (ano, mes) not in presentes]
            alertas = []
            if tendencia == 'regressão':
                alertas.append({'tipo': 'regressão', 'gravidade': 'alta', 'motivo': 'Progresso caiu entre os dois últimos check-ins.'})
            elif tendencia == 'estagnação':
                alertas.append({'tipo': 'estagnação', 'gravidade': 'média', 'motivo': 'Progresso igual nos dois últimos check-ins.'})
            if atual is not None and atual < esperado:
                alertas.append({'tipo': 'abaixo do esperado', 'gravidade': 'média',
                                'motivo': f'Progresso {atual:.2f}% abaixo do esperado {esperado:.2f}%.'})
            if atrasados:
                alertas.append({'tipo': 'check-in atrasado', 'gravidade': 'alta' if len(atrasados) >= 2 else 'média',
                                'motivo': 'Meses encerrados sem check-in: ' + ', '.join(atrasados) + '.'})
            resultados.append({'kr_id': kr['id'], 'descricao': kr['descricao'], 'area_id': kr['area_id'],
                               'ciclo_id': kr['ciclo_id'], 'progresso': atual, 'progresso_esperado': esperado,
                               'meses_encerrados': len(meses), 'variacao': variacao, 'tendencia': tendencia,
                               'checkins_atrasados': atrasados, 'alertas': alertas})
        return {'referencia': data, 'krs': resultados, 'resumo': self._resumo(resultados),
                'areas': [{**a, **self._resumo([k for k in resultados if k['area_id'] == a['id']])} for a in areas],
                'ciclos': [{**c, **self._resumo([k for k in resultados if k['ciclo_id'] == c['id']])} for c in ciclos]}

    @staticmethod
    def _resumo(krs):
        valores = [k['progresso'] for k in krs if k['progresso'] is not None]
        with localcontext() as contexto:
            contexto.prec = 50
            media = sum(valores, Decimal(0)) / len(valores) if valores else None
        alertas = [{'kr_id': k['kr_id'], **a} for k in krs for a in k['alertas']]
        return {'krs_total': len(krs), 'krs_com_checkin': len(valores),
                'krs_sem_checkin': len(krs) - len(valores), 'progresso_medio': media,
                'metas_atingidas': sum(v >= 100 for v in valores), 'total_alertas': len(alertas),
                'alertas_por_gravidade': {g: sum(a['gravidade'] == g for a in alertas)
                                           for g in ('alta', 'média')}, 'alertas': alertas}
