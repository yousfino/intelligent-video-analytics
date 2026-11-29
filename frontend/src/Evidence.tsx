import {useState} from 'react';
export default function Evidence({id}:{id:string}){
 const [state,S]=useState<{snapshot:boolean;clip:boolean}>(),[error,E]=useState(''),[open,O]=useState(false);
 const base='/api/surveillance/evidence/'+encodeURIComponent(id);
 const load=async()=>{try{const r=await fetch(base);if(!r.ok)throw Error(await r.text());S(await r.json());E('');O(true)}catch(e){E(String(e))}};
 return <div><button onClick={()=>void load()}>Evidence</button>{error&&<small>{error}</small>}{open&&<div className="evidence-dialog" role="dialog" aria-label="Intrusion evidence"><div className="panel"><h2>Intrusion evidence</h2>{state?.snapshot?<img className="video" src={base+'/snapshot'} alt="Annotated intrusion screenshot"/>:<p>Screenshot unavailable or expired.</p>}{state?.clip?<a href={base+'/clip'} download>Download AVI clip</a>:<p>Clip unavailable, pending or expired.</p>}<div className="controls"><button onClick={()=>void load()}>Refresh</button><button onClick={()=>O(false)}>Close</button></div></div></div>}</div>
}
