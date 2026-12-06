import {useEffect,useRef,useState} from 'react';
export default function BrowserCapture(){
 const video=useRef<HTMLVideoElement>(null), stream=useRef<MediaStream|null>(null), token=useRef(''), generation=useRef(0), url=useRef(''), [active,A]=useState(false),[message,M]=useState('');
 const stop=()=>{generation.current++;stream.current?.getTracks().forEach(t=>t.stop());stream.current=null;const v=video.current;if(v){v.pause();v.srcObject=null;v.removeAttribute('src');}if(url.current){URL.revokeObjectURL(url.current);url.current=''}const t=token.current;token.current='';if(t)void fetch('/api/surveillance/browser/stop',{method:'POST',headers:{'X-Source-Token':t},keepalive:true}).catch(()=>{});A(false)};
 useEffect(()=>()=>{stop()},[]);
 const start=async(file?:File)=>{
  stop();const g=generation.current;A(true);M('Starting source...');
  try{
   const v=video.current!;if(file){url.current=URL.createObjectURL(file);v.src=url.current;v.loop=false}else{const media=await navigator.mediaDevices.getUserMedia({video:{width:{ideal:1280},height:{ideal:720}},audio:false});if(g!==generation.current){media.getTracks().forEach(t=>t.stop());return}stream.current=media;v.srcObject=media}
   await v.play();if(g!==generation.current)return;
   const r=await fetch('/api/surveillance/browser/start',{method:'POST'});if(!r.ok)throw Error(await r.text());const t=(await r.json()).token as string;
   if(g!==generation.current){void fetch('/api/surveillance/browser/stop',{method:'POST',headers:{'X-Source-Token':t}});return}token.current=t;M(file?'Analyzing selected video':'Webcam active');
   const canvas=document.createElement('canvas'),ctx=canvas.getContext('2d')!;
   while(g===generation.current&&!v.ended){
    if(v.videoWidth){const scale=Math.min(1,1280/v.videoWidth,720/v.videoHeight);canvas.width=Math.round(v.videoWidth*scale);canvas.height=Math.round(v.videoHeight*scale);ctx.drawImage(v,0,0,canvas.width,canvas.height);const blob=await new Promise<Blob|null>(resolve=>canvas.toBlob(resolve,'image/jpeg',.8));if(g!==generation.current)return;if(blob){const res=await fetch('/api/surveillance/browser/frame',{method:'POST',headers:{'X-Source-Token':t,'Content-Type':'image/jpeg'},body:blob});if(!res.ok)throw Error(await res.text())}}
    await new Promise(resolve=>setTimeout(resolve,100));
   }
   if(g===generation.current){stop();M('Source finished; configured source restored')}
  }catch(e){if(g===generation.current){stop();M(String(e))}}
 };
 return <section className="panel"><h2>Browser video source</h2><div className="controls"><button disabled={active} onClick={()=>void start()}>Start webcam</button><label>Analyze video <input disabled={active} type="file" accept="video/*" onChange={e=>{const f=e.target.files?.[0];if(f)void start(f);e.target.value=''}}/></label><button disabled={!active} onClick={()=>{stop();M('Configured source restored')}}>Stop browser source</button></div><p role="status">{message}</p><video ref={video} muted playsInline className="source-preview" style={{display:active?'block':'none'}}/><p>Annotated output appears below. Keep this page open while capturing.</p></section>
}
