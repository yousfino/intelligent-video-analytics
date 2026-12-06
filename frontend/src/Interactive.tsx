import {useEffect,useState} from 'react';
import Evidence from './Evidence';
const base='/api/interactive';
async function request(path:string,init?:RequestInit){const r=await fetch(base+path,init);if(!r.ok)throw Error(await r.text());return r.json()}
type Job={id:string;name:string;status:string;frames:number;total:number;intrusions:number;event_ids:string[]};
export function Jobs(){
 const [jobs,J]=useState<Job[]>([]),[message,M]=useState(''),[busy,B]=useState(false);
 const refresh=()=>request('/jobs').then(J).catch(e=>M(String(e)));
 useEffect(()=>{void refresh();const t=setInterval(refresh,2000);return()=>clearInterval(t)},[]);
 const upload=async(f:File)=>{B(true);try{await request('/jobs?name='+encodeURIComponent(f.name),{method:'POST',body:f});M('Video queued');await refresh()}catch(e){M(String(e))}finally{B(false)}};
 const action=async(j:Job,remove:boolean)=>{try{await request('/jobs/'+j.id+(remove?'':'/cancel'),{method:remove?'DELETE':'POST'});await refresh()}catch(e){M(String(e))}};
 return <section className="panel"><h2>Server video analysis jobs</h2><p>Upload up to 100 MiB. Jobs run sequentially and temporarily take priority over live inference. You can leave this page.</p><input type="file" accept="video/*" disabled={busy} onChange={e=>{const f=e.target.files?.[0];if(f)void upload(f);e.target.value=''}}/><p role="status">{message}</p>{jobs.map(j=><div className="panel" key={j.id}><strong>{j.name}</strong><p>{j.status} · {j.frames}/{j.total||'?'} frames · {j.intrusions} intrusions</p>{j.total>0&&<progress max={j.total} value={j.frames}/>}<button onClick={()=>void action(j,!['queued','running','cancelling'].includes(j.status))}>{['queued','running','cancelling'].includes(j.status)?'Cancel':'Delete history'}</button><details><summary>Event evidence ({j.event_ids.length})</summary>{j.event_ids.map(id=><Evidence key={id} id={id}/>)}</details></div>)}</section>
}
type Settings={entry_frames:number;exit_frames:number;retention_days:number;storage_mib:number};
export function SettingsPanel(){
 const [s,S]=useState<Settings>(),[message,M]=useState('');
 useEffect(()=>{request('/settings').then(S).catch(e=>M(String(e)))},[]);
 const save=async()=>{try{S(await request('/settings',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(s)}));M('Saved; applied during processing')}catch(e){M(String(e))}};
 return <section className="panel"><h2>Runtime settings</h2>{s&&<>{([['entry_frames','Entry confirmation frames',1,30],['exit_frames','Exit confirmation frames',1,120],['retention_days','Evidence retention days',1,90],['storage_mib','Evidence storage MiB',64,10240]] as const).map(([k,label,min,max])=><p key={k}><label>{label} <input type="number" min={min} max={max} value={s[k]} onChange={e=>S({...s,[k]:Number(e.target.value)})}/></label></p>)}<button onClick={()=>void save()}>Save settings</button></>}<p role="status">{message}</p></section>
}
type Alert={id:string;zone:string;timestamp:string;track_id:number};
export function Alerts(){
 const [items,I]=useState<Alert[]>([]),[unread,U]=useState(0),[open,O]=useState(false),[connected,C]=useState(false);
 useEffect(()=>{let stopped=false;let socket:WebSocket;let timer:ReturnType<typeof setTimeout>;const connect=()=>{socket=new WebSocket((location.protocol==='https:'?'wss:':'ws:')+'//'+location.host+base+'/alerts');socket.onopen=()=>C(true);socket.onmessage=e=>{const a=JSON.parse(e.data) as Alert;I(old=>[a,...old].slice(0,50));U(n=>n+1)};socket.onclose=()=>{C(false);if(!stopped)timer=setTimeout(connect,2000)}};connect();return()=>{stopped=true;clearTimeout(timer);socket.close()}},[]);
 return <section><button onClick={()=>{O(!open);U(0)}}>Alerts ({unread}) · {connected?'Connected':'Reconnecting'}</button>{open&&<div className="panel"><h2>Recent intrusion alerts</h2><button onClick={()=>U(0)}>Mark read</button>{items.map(a=><div key={a.id}><p>{new Date(a.timestamp).toLocaleTimeString()} · {a.zone} · Track {a.track_id}</p><Evidence id={a.id}/></div>)}</div>}</section>
}
