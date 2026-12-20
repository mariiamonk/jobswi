import { useState } from 'react'
import { request, messageOf } from '../api/client'
import './operations.css'

type Info = {
  enabled: Record<string, boolean>
  blocked: {id:number,email:string,until:number}[]
  logs: {source:string,at:string,result:string}[]
  batches: {source:string,at:number,error:string|null,scanned:number,returned:number,excluded:Record<string,number>}[]
}
const when = (v:number|string) => new Date(typeof v === 'number' ? v*1000 : v).toLocaleString('ru-RU')

export function Diagnostics() {
  const [data,set] = useState<Info>()
  const [busy,wait] = useState(false)
  const [error,fail] = useState('')
  async function run(path?:string) {
    wait(true)
    fail('')
    try {
      if (path) await request('/admin/'+path,{method:'POST'})
      set(await request<Info>('/admin/diagnostics'))
    } catch(e) {fail(messageOf(e))} finally {wait(false)}
  }
  function download() {
    const blob = new Blob([JSON.stringify({checks:data?.logs,feed:data?.batches},null,2)],{type:'application/json'})
    const link=document.createElement('a')
    link.href=URL.createObjectURL(blob)
    link.download='jobswi-diagnostics.json'
    link.click()
    setTimeout(()=>URL.revokeObjectURL(link.href),1000)
  }
  return <details className="js-ops" onToggle={e=>{if(e.currentTarget.open)void run()}}>
    <summary>Проверка площадок и временные блокировки</summary>
    {error && <p role="alert">{error}</p>}
    <button disabled={busy} onClick={()=>run()}>{busy?'Проверяем…':'Обновить журнал'}</button>
    {data && <>
      <button onClick={download}>Скачать журнал JSON</button>
      <h3>Контрольный запрос</h3>
      {Object.entries(data.enabled).map(([name,on])=><div key={name}>
        <button disabled={!on||busy} onClick={()=>run('diagnostics/'+name)}>{name}</button>
        {on ? data.logs.find(l=>l.source===name)?.result || 'Нет проверок' : 'Отключено'}
      </div>)}
      <h3>Временная блокировка входа</h3>
      {!data.blocked.length && <p>Нет заблокированных входов</p>}
      {data.blocked.map(u=><div key={u.id}>{u.email} до {when(u.until)}
        <button disabled={busy} onClick={()=>run('users/'+u.id+'/unlock')}>Снять ограничение входа</button></div>)}
      <details><summary>Последние проверки</summary>
        {data.logs.map((l,i)=><p key={i}>{when(l.at)} · {l.source} · {l.result}</p>)}</details>
      <details><summary>Последние запросы ленты и причины исключения</summary>
        {data.batches.map((r,i)=><p key={i}>{when(r.at)} · {r.source} · проверено {r.scanned}, в выдаче {r.returned} · {r.error || ''} {Object.entries(r.excluded).map(([k,v])=>k+' '+v).join(', ')}</p>)}</details>
    </>}
  </details>
}

type Session = {id:string,current:boolean,expires:string}
export function Sessions() {
  const [items,set] = useState<Session[]>([])
  const [error,fail] = useState('')
  async function load(id?:string) {
    fail('')
    try {
      if(id) await request('/auth/sessions/'+encodeURIComponent(id),{method:'DELETE'})
      set(await request<Session[]>('/auth/sessions'))
    } catch(e){fail(messageOf(e))}
  }
  return <details className="js-ops" onToggle={e=>{if(e.currentTarget.open)void load()}}>
    <summary>Активные сеансы</summary>
    {error && <p role="alert">{error}</p>}
    {items.map(s=><div key={s.id}>{s.current?'Этот браузер':'Сеанс '+s.id.slice(0,6)} · до {when(s.expires)}
      {!s.current && <button onClick={()=>{if(window.confirm('Завершить этот сеанс?'))void load(s.id)}}>Завершить</button>}</div>)}
  </details>
}
