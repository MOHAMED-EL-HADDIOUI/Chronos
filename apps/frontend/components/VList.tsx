"use client";import{useState}from"react";
export default function VList({rows}:{rows:any[]}){const[N,setN]=useState(50);
const vis=rows.slice(-N).reverse();
return(<div><div style={{maxHeight:400,overflow:"auto",fontSize:12}}>{vis.map((e:any,i:number)=>(<div key={i}>{e.event_type} · {e.entity_id} · {e.decision}</div>))}</div><button onClick={()=>setN(N+50)}>more ({rows.length})</button></div>)}