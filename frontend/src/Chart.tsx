import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
export default function Chart({data, kind='bar'}:{data:{name:string; value:number}[]; kind?:'bar'|'line'}) {
 if (!data.length) return <p className="empty">Nenhum dado disponível para este período.</p>
 const ChartType=kind==='bar'?BarChart:LineChart
 return <div className="chart" role="img" aria-label={`Gráfico de progresso: ${data.map(p=>`${p.name}: ${p.value}%`).join('; ')}`}><ResponsiveContainer width="100%" height="100%"><ChartType data={data} margin={{top:10,right:18,left:0,bottom:5}}><CartesianGrid stroke="var(--border)" vertical={false}/><XAxis dataKey="name" tick={{fontSize:11,fill:'var(--muted)'}}/><YAxis tick={{fontSize:11,fill:'var(--muted)'}} width={55} domain={['auto','auto']}/><Tooltip contentStyle={{background:'var(--surface)',border:'1px solid var(--border)',borderRadius:8}}/>{kind==='bar'?<Bar dataKey="value" name="Progresso (%)" fill="#7745DB" radius={[4,4,0,0]}/>:<Line dataKey="value" name="Progresso (%)" stroke="#9564EB" strokeWidth={3} />}</ChartType></ResponsiveContainer></div>
}
