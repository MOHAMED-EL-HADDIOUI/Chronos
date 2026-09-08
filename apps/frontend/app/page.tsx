"use client";
import {useEffect,useState} from "react";
import {metrics,events,decisions} from "../lib/api";
import {LineChart,Line,XAxis,YAxis,Tooltip,ResponsiveContainer,BarChart,Bar} from "recharts";
export default function Page(){
 const [m,setM]=useState<any>({});const [ev,setEv]=useState<any[]>([]);const [dc,setDc]=useState<any[]>([]);
 const [live,setLive]=useState<any[]>([]);
 useEffect(()=>{metrics().then(setM).catch(()=>{});events().then(d=>setEv(d.events||[])).catch(()=>{});
  decisions().then(d=>setDc(d.decisions||[])).catch(()=>{});
  const ws=new WebSocket("ws://localhost:8000/ws/live");ws.onmessage=e=>setLive(p=>[...JSON.parse(e.data)?[JSON.parse(e.data)]:[],...p].slice(0,20));
  const t=setInterval(async()=>{try{setM(await metrics());const d=await events();setEv(d.events||[])}catch{}},3000);
  return()=>{clearInterval(t);ws.close()}},[]);
 const cards=[["Events processed",m.processed],["Failed/DLQ",m.failed],["Events/sec",m.events_per_sec],["Pipeline",m.pipeline]];
 return(<div><nav style={{display:"flex",gap:12,margin:"12px 0",fontSize:14}}><a href="/">Overview</a><a href="/stream">Live Stream</a><a href="/intelligence">Intelligence</a><a href="/pipelines">Pipelines</a><a href="/models">Models</a><a href="/decisions">Decisions</a><a href="/incidents">Incidents</a><a href="/admin">Admin</a></nav>
  <div style={{display:"grid",gridTemplateColumns:"repeat(4,1fr)",gap:12,margin:"12px 0"}}>
   {cards.map(([k,v])=>(<div className="card" key={k as string}><div style={{opacity:.6,fontSize:12}}>{k}</div><div style={{fontSize:26,fontWeight:800}}>{String(v??"—")}</div></div>))}
  </div>
  <div className="card"><h3>Risk distribution (live events)</h3>
   <ResponsiveContainer width="100%" height={180}><BarChart data={ev.slice(-20).map((e,i)=>({i,risk:+(e.risk||0).toFixed(2)}))}><XAxis dataKey="i"/><YAxis/><Tooltip/><Bar dataKey="risk"/></BarChart></ResponsiveContainer></div>
  <div style={{display:"grid",gridTemplateColumns:"1fr 1fr",gap:12,marginTop:12}}>
   <div className="card"><h3>Live event stream</h3><div style={{maxHeight:300,overflow:"auto",fontSize:12}}>
    {ev.slice(-15).reverse().map((e:any)=>(<div key={e.event_id}>{e.event_type} · {e.entity_id} · risk {+((e.risk||0)).toFixed(2)} · {e.decision}</div>))}</div></div>
   <div className="card"><h3>Decisions / human review</h3><div style={{maxHeight:300,overflow:"auto",fontSize:12}}>
    {dc.slice(-15).reverse().map((d:any)=>(<div key={d.decision_id}>{d.recommendation} · {d.policy} · {d.human_status}</div>))}</div></div>
  </div>
  <div className="card" style={{marginTop:12}}><h3>Architecture: SOURCE → INGEST → KAFKA → STREAM → FEATURES → ML → LLM → DECISION → ACTION</h3>
   <div style={{fontSize:12,opacity:.7}}>Kafka lag: {JSON.stringify(m.kafka_lag||{})} · live WS pushes: {live.length}</div></div>
 </div>)}