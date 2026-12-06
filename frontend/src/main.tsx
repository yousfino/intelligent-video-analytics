import {Jobs,SettingsPanel,Alerts} from './Interactive';
import AuthGate from './AuthGate';
import Evidence from './Evidence';
import ZoneEditor from './ZoneEditor';
import BrowserCapture from './BrowserCapture';
import React, {useEffect,useState} from 'react';
import {createRoot} from 'react-dom/client';
import './style.css';
type Point=[number,number];
type Zone={name:string;points:Point[];pending?:boolean};
type Status={status:string;model:string;source:string;frames_processed:number;intrusion_events:number;throughput_fps:number;stream_connected:boolean};
type EventRow={id:string;timestamp:string;zone:string;track_id:number;model:string;frame_number:number};
async function api<T>(path:string,init?:RequestInit):Promise<T>{
 const r=await fetch('/api'+path,init); if(!r.ok)throw new Error(await r.text());return r.json();
}
const pages=['Overview','Live monitoring','Restricted zone','Intrusion events','Video analysis','System settings'];
function App(){
 const [page,setPage]=useState(0),[status,S]=useState<Status>(),[error,E]=useState(''),[zone,Z]=useState<Zone>(),[stamp,T]=useState(Date.now()),[events,V]=useState<EventRow[]>([]),[total,N]=useState(0),[offset,O]=useState(0),[model,M]=useState(''),[filter,F]=useState(''),[message,Q]=useState(''),[drawing,D]=useState(false);
 useEffect(()=>{let alive=true;const poll=()=>api<Status>('/status').then(v=>{if(alive){S(v);E('')}}).catch(e=>{if(alive)E(String(e))});poll();const id=setInterval(poll,2000);return()=>{alive=false;clearInterval(id)}},[]);
 useEffect(()=>{if(page!==0&&page!==3)return;let alive=true;const load=()=>api<{items:EventRow[];total:number}>('/events?'+new URLSearchParams({limit:page===0?'5':'20',offset:String(page===0?0:offset),...(page===3&&model?{model}:{}),...(page===3&&filter?{zone:filter}:{})})).then(r=>{if(alive){V(r.items);N(r.total)}}).catch(e=>{if(alive)Q(String(e))});load();const id=setInterval(load,5000);return()=>{alive=false;clearInterval(id)}},[page,offset,model,filter]);
 const save=async()=>{if(!zone)return;try{const v=await api<Zone>('/surveillance/zone',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(zone)});Z(v);D(false);Q('Zone queued for next frame. Runtime only; restart restores JSON configuration.')}catch(e){Q(String(e))}};
 const table=<div className="panel"><h2>Intrusion events</h2><div className="scroll"><table><thead><tr><th>Time</th><th>Zone</th><th>Track</th><th>Model</th><th>Frame</th><th>Evidence</th></tr></thead><tbody>{events.map(e=><tr key={e.id}><td>{new Date(e.timestamp).toLocaleString()}</td><td>{e.zone}</td><td>{e.track_id}</td><td>{e.model}</td><td>{e.frame_number}</td><td><Evidence id={e.id}/></td></tr>)}</tbody></table></div>{!events.length&&<p>No events returned.</p>}</div>;
 return <div className="shell"><aside><h1>IVA</h1><p>Surveillance platform</p>{pages.map((p,i)=><button key={p} className={page===i?'selected':''} onClick={()=>{setPage(i);Q('')}}>{p}</button>)}<small>{status?.status??'Connecting'}</small></aside><main><header><h1>{pages[page]}</h1><span>Local deployment</span></header><Alerts/>{error&&<p role="alert" className="error">{error}</p>}{message&&<p role="status">{message}</p>}
 {page===0&&<><div className="cards">{[['FPS',status?.throughput_fps],['Session intrusions',status?.intrusion_events],['Frames',status?.frames_processed],['Worker',status?.status]].map(([k,v])=><div className="panel" key={k}><small>{k}</small><h2>{v??'—'}</h2></div>)}</div><img className="video" src="/api/surveillance/stream" alt="Live annotated feed"/>{table}</>}
 <div hidden={page!==1&&page!==4}><BrowserCapture/></div>
 {page===1&&<><div className="panel"><img key={stamp} className="video" src="/api/surveillance/stream" alt="Live annotated feed"/><p>{status?.model} · {status?.throughput_fps} FPS · {status?.stream_connected?'Connected':'Disconnected'}</p><button onClick={()=>T(Date.now())}>Reconnect preview</button></div></>}
 {page===2&&<ZoneEditor/>}
 {page===3&&<><div className="controls"><select value={model} onChange={e=>{M(e.target.value);O(0)}}><option value="">All models</option><option value="yolo">YOLO</option><option value="rfdetr">RF-DETR</option></select><input placeholder="Exact zone name" value={filter} onChange={e=>{F(e.target.value);O(0)}}/></div>{table}<div className="controls"><button disabled={!offset} onClick={()=>O(Math.max(0,offset-20))}>Previous</button><span>{offset+1}–{Math.min(offset+20,total)} / {total}</span><button disabled={offset+20>=total} onClick={()=>O(offset+20)}>Next</button></div></>}
 {page===4&&<><Jobs/><img className="video" src="/api/surveillance/stream" alt="Annotated analysis"/><div className="panel"><h2>Prerecorded video analysis</h2><p>The existing worker analyzes the configured video source. Select a local video above to analyze it at playback speed. Server jobs above run independently of browser playback.</p><p>Current source: {status?.source}</p><button onClick={()=>setPage(1)}>View current analysis</button></div></>}
 {page===5&&<><SettingsPanel/><div className="panel"><h2>Current configuration</h2><p>Model: {status?.model}</p><p>Source: {status?.source}</p><p>Worker: {status?.status}</p><p>Model and source changes require deployment configuration and restart.</p><a href="http://localhost:3000" target="_blank" rel="noreferrer">Open Grafana</a></div></>}
 </main></div>
}
createRoot(document.getElementById('root')!).render(<AuthGate><App/></AuthGate>);
