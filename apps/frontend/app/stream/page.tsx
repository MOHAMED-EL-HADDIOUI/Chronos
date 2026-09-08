"use client";import{useEffect,useState}from"react";import Nav from"../../components/Nav";import VList from"../../components/VList";
export default function P(){const[ev,setEv]=useState<any[]>([]);const[obs,setObs]=useState<any>({status:"connecting",fresh:null as any,lag:0});
useEffect(()=>{let ok=true;const ws=new WebSocket("ws://localhost:8000/ws/live");
ws.onopen=()=>ok&&setObs((o:any)=>({...o,status:"live"}));ws.onmessage=e=>{if(!ok)return;try{const d=JSON.parse(e.data);setEv(p=>[...p,{event_type:"decision",entity_id:d.decision_id||"",decision:d.recommendation}].slice(-500));setObs((o:any)=>({...o,fresh:new Date().toISOString()}))}catch{setObs((o:any)=>({...o,lag:o.lag+1}))}};
ws.onerror=()=>ok&&setObs((o:any)=>({...o,status:"error"}));return()=>{ok=false;ws.close()}},[]);
return(<div><Nav/><h2>Live Stream (buffered, sampled)</h2><div style={{fontSize:12}}>status:{obs.status} fresh:{obs.fresh} dropped:{obs.lag}</div><VList rows={ev}/></div>)}