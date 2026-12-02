export type Decimal = string | null
export type Area = { id:number; nome:string }
export type Pessoa = { id:number; nome:string }
export type Ciclo = { id:number; ano:number; trimestre:number }
export type Objetivo = { id:number; titulo:string; area_id:number; ciclo_id:number; responsavel_id:number|null }
export type KR = { id:number; descricao:string; objetivo_id:number; valor_inicial:number; meta:number; unidade:string; responsavel_id:number|null }
export type Checkin = { ano:number; mes:number; valor_realizado:number; progresso:string; observacao:string|null }
export type Alerta = { kr_id:number; tipo:string; gravidade:string; motivo:string }
export type AnaliseKR = { kr_id:number; progresso:Decimal; progresso_esperado:string; variacao:Decimal; tendencia:string|null; checkins_atrasados:string[]; alertas:Alerta[] }
export type Resumo = { krs_total:number; krs_com_checkin:number; krs_sem_checkin:number; progresso_medio:Decimal; metas_atingidas:number; total_alertas:number; alertas_por_gravidade:Record<string,number>; alertas:Alerta[] }
export type Analytics = { referencia:string; resumo:Resumo; krs:AnaliseKR[]; areas:(Area & Resumo)[]; ciclos:(Ciclo & Resumo)[] }
export type Data = { areas:Area[]; pessoas:Pessoa[]; ciclos:Ciclo[]; objetivos:Objetivo[]; krs:KR[]; analytics:Analytics; alertas:Alerta[]; checkins:Record<number,Checkin[]> }
async function get<T>(path:string, signal:AbortSignal):Promise<T> { const response = await fetch('/api'+path,{signal}); if(!response.ok) throw new Error(`API respondeu ${response.status}`); return response.json() as Promise<T> }
export async function loadData(date:string, signal:AbortSignal):Promise<Data> {
 const query = `?referencia=${encodeURIComponent(date)}`
 const [,areas,pessoas,ciclos,objetivos,krs,analytics,alertas] = await Promise.all([get('/saude',signal),get<Area[]>('/areas',signal),get<Pessoa[]>('/colaboradores',signal),get<Ciclo[]>('/ciclos',signal),get<Objetivo[]>('/objetivos',signal),get<KR[]>('/krs',signal),get<Analytics>('/analytics'+query,signal),get<{alertas:Alerta[]}>('/alertas'+query,signal)])
 const histories = await Promise.all(krs.map(k=>get<Checkin[]>(`/krs/${k.id}/checkins`,signal)))
 return {areas,pessoas,ciclos,objetivos,krs,analytics,alertas:alertas.alertas,checkins:Object.fromEntries(krs.map((k,i)=>[k.id,histories[i]]))}
}
export function applicable(items:Checkin[], date:string) { return items.filter(c=>`${c.ano}-${String(c.mes).padStart(2,'0')}` < date.slice(0,7)) }
export function format(value:string|number|null|undefined, suffix='') { if(value == null) return 'Sem dados'; const n=Number(value); return Number.isFinite(n) ? new Intl.NumberFormat('pt-BR',{maximumFractionDigits:2}).format(n)+suffix : 'Sem dados' }
export function cycle(c:Ciclo|undefined) { return c ? `${c.trimestre}º trimestre · ${c.ano}` : 'Ciclo não informado' }
export function difference(real:string|null|undefined, expected:string|null|undefined):string|null {
 if (real == null || expected == null) return null
 const parse = (s:string) => { const match = /^(-?)(\d+)(?:\.(\d+))?$/.exec(s); if (!match) return null; return {negative:match[1]==='-', integer:match[2], fraction:match[3] ?? ''} }
 const a=parse(real), b=parse(expected); if (!a || !b) return null
 const scale=Math.max(a.fraction.length,b.fraction.length)
 const integer=(x:NonNullable<typeof a>) => BigInt((x.negative?'-':'')+x.integer+x.fraction.padEnd(scale,'0'))
 const result=integer(a)-integer(b), sign=result<0n?'-':'', digits=(result<0n?-result:result).toString().padStart(scale+1,'0')
 return sign+(scale ? digits.slice(0,-scale)+'.'+digits.slice(-scale) : digits)
}
