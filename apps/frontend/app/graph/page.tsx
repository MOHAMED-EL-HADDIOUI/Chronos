"use client";import{useEffect,useState}from"react";import Nav from"../../components/Nav";
export default function P(){const[e,setE]=useState("acc-123");const[d,setD]=useState<any>({});
const go=()=>fetch(`http://localhost:8000/api/v1/graph/${e}?rel=USES`,{headers:{"X-API-Key":"chronos-dev-key"}}).then(r=>r.json()).then(setD).catch(()=>{});
useEffect(()=>{go()},[]);
return(<div><Nav/><h2>Graph (USES·OWNS·CONNECTED_TO·TRANSACTED_WITH·LOCATED_AT)</h2><input value={e} onChange={x=>setE(x.target.value)}/><button onClick={go}>inspect</button><pre style={{fontSize:12}}>{JSON.stringify(d,null,2)}</pre></div>)}