import {useEffect,useState,type ReactNode} from 'react';
export default function AuthGate({children}:{children:ReactNode}){
 const [ready,R]=useState(false),[authenticated,A]=useState(false),[enabled,E]=useState(true),[password,P]=useState(''),[message,M]=useState('');
 const check=async()=>{try{const r=await fetch('/api/auth/session');if(!r.ok)throw Error('Session check failed');const s=await r.json();A(s.authenticated);E(s.enabled);R(true)}catch(e){M(String(e))}};
 useEffect(()=>{void check();const t=setInterval(check,15000);return()=>clearInterval(t)},[]);
 const login=async()=>{try{const r=await fetch('/api/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({password})});if(!r.ok)throw Error(await r.text());P('');M('');await check()}catch(e){M(String(e))}};
 const logout=async()=>{try{const r=await fetch('/api/auth/logout',{method:'POST'});if(!r.ok)throw Error('Logout failed');A(false)}catch(e){M(String(e))}};
 if(!ready)return <main><p>{message||'Checking session...'}</p></main>;
 if(!authenticated)return <main><section className="panel"><h1>IVA operator sign in</h1><form onSubmit={e=>{e.preventDefault();void login()}}><label>Operator password <input type="password" autoComplete="current-password" value={password} onChange={e=>P(e.target.value)} required/></label><button type="submit">Sign in</button></form><p role="alert">{message}</p></section></main>;
 return <>{enabled&&<div className="controls"><button onClick={()=>void logout()}>Sign out</button><span>{message}</span></div>}{children}</>
}
