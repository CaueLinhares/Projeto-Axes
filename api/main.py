"""Camada HTTP somente de leitura para o OKR Core."""

from datetime import date
from decimal import Decimal
from functools import lru_cache
from pathlib import Path as FilePath

from fastapi import FastAPI, HTTPException, Path, Query
from fastapi.responses import JSONResponse

from okr_analytics import OKRAnalytics
from okr_core import OKRCore


def json_valores(valor):
    """Preserva os dígitos dos resultados Decimal na representação JSON."""
    if isinstance(valor, Decimal):
        return str(valor)
    if isinstance(valor, date):
        return valor.isoformat()
    if isinstance(valor, dict):
        return {chave: json_valores(item) for chave, item in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [json_valores(item) for item in valor]
    return valor


def criar_app(caminho_banco=None):
    app = FastAPI(
        title="Axes API", version="0.4.1",
        description="API local de consulta. Resultados decimais calculados são strings JSON; dados somente fictícios.",
    )
    caminho = caminho_banco if caminho_banco is not None else FilePath(__file__).resolve().parent.parent / "dados" / "axes_okr.db"
    @lru_cache(maxsize=1)
    def obter_core():
        return OKRCore(caminho)

    @app.get('/saude', tags=['Sistema'])
    def saude():
        return {'status': 'ok'}

    def criar_consultas(tabela):
        def listar():
            return obter_core().listar(tabela)

        def detalhar(id: int = Path(..., gt=0)):
            registro = next((x for x in obter_core().listar(tabela) if x['id'] == id), None)
            if registro is None:
                raise HTTPException(status_code=404, detail='Registro não encontrado.')
            return registro

        app.add_api_route('/' + tabela, listar, methods=['GET'], tags=[tabela], name='listar_' + tabela)
        app.add_api_route('/' + tabela + '/{id}', detalhar, methods=['GET'], tags=[tabela], name='detalhar_' + tabela)

    for tabela in ('areas', 'colaboradores', 'ciclos', 'objetivos', 'krs'):
        criar_consultas(tabela)

    @app.get('/krs/{id}/checkins', tags=['check-ins'])
    def checkins(id: int = Path(..., gt=0)):
        try:
            return JSONResponse(json_valores(obter_core().historico_checkins(id)))
        except ValueError as erro:
            raise HTTPException(status_code=404, detail=str(erro)) from erro

    def criar_progresso(tabela):
        def progresso(id: int = Path(..., gt=0)):
            try:
                return JSONResponse(json_valores(obter_core().progresso(tabela, id)))
            except ValueError as erro:
                raise HTTPException(status_code=404, detail=str(erro)) from erro
        app.add_api_route('/' + tabela + '/{id}/progresso', progresso, methods=['GET'],
                          tags=['progresso'], name='progresso_' + tabela)

    for tabela in ('krs', 'objetivos', 'areas', 'ciclos'):
        criar_progresso(tabela)

    def analisar(referencia):
        try:
            return OKRAnalytics(obter_core()).analisar(referencia)
        except ValueError as erro:
            raise HTTPException(status_code=422, detail=str(erro)) from erro

    @app.get('/analytics', tags=['analytics'])
    def consulta_analytics(referencia: str | None = Query(None, description='Data AAAA-MM-DD; padrão: data local atual')):
        return JSONResponse(json_valores(analisar(referencia)))

    @app.get('/alertas', tags=['analytics'])
    def alertas(referencia: str | None = Query(None, description='Data AAAA-MM-DD; padrão: data local atual')):
        resultado = analisar(referencia)
        return JSONResponse(json_valores({'referencia': resultado['referencia'], 'alertas': resultado['resumo']['alertas']}))

    return app


app = criar_app()
