import { describe, it, expect, vi, afterEach } from 'vitest'
import { render, screen, waitFor, cleanup, fireEvent } from '@testing-library/react'
import App from './App'
import { applicable, format } from './api'
afterEach(()=>{cleanup();vi.restoreAllMocks();window.history.replaceState({},'', '/')})
describe('dados e interface',()=>{
 it('preserva ausência, negativos e valores acima da meta',()=>{expect(format(null,'%')).toBe('Sem dados');expect(format('-12.5','%')).toBe('-12,5%');expect(format('125','%')).toBe('125%')})
 it('exclui a competência do mês de referência',()=>{const c=(mes:number)=>({ano:2026,mes,valor_realizado:0,progresso:'0',observacao:null});expect(applicable([c(1),c(2),c(3)],'2026-03-15').map(x=>x.mes)).toEqual([1,2])})
 it('carrega respostas da API e navega',async()=>{const resumo={krs_total:0,krs_com_checkin:0,krs_sem_checkin:0,progresso_medio:null,metas_atingidas:0,total_alertas:0,alertas_por_gravidade:{alta:0,'média':0},alertas:[]};vi.spyOn(globalThis,'fetch').mockImplementation(async input=>{const url=String(input);return new Response(JSON.stringify(url.includes('/analytics')?{referencia:'2026-03-01',resumo,krs:[],areas:[],ciclos:[]}:url.includes('/alertas')?{alertas:[]}:url.includes('/saude')?{status:'ok'}:[]),{status:200})});render(<App/>);await waitFor(()=>expect(screen.getByText('Progresso médio')).toBeInTheDocument());fireEvent.click(screen.getAllByRole('link',{name:'Indicadores'})[0]);expect(screen.getByText('Nenhum indicador cadastrado.')).toBeInTheDocument()})
 it('informa indisponibilidade da API',async()=>{vi.spyOn(globalThis,'fetch').mockRejectedValue(new Error('offline'));render(<App/>);expect(await screen.findByText('Não foi possível carregar os dados')).toBeInTheDocument()})
})
