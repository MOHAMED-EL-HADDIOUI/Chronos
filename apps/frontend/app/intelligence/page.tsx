"use client";import{useEffect,useState}from"react";import{events}from"../../lib/api";import Nav from"../../components/Nav";
import{LineChart,Line,XAxis,YAxis,Tooltip,ResponsiveContainer}from"recharts";
export default function P(){const[ev,setEv]=useState<any[]>([]);useEffect(()=>{events().then(d=>setEv(d.events||[])).catch(()=>{})},[]);
const top=[...ev].sort((a,b)=>(b.risk||0)-(a.risk||0)).slice(0,10);
return(<div><Nav/><h2>Intelligence</h2><div className="card"><h3>Anomaly trend</h3><ResponsiveContainer width="100%" height={200}><LineChart data={ev.slice(-40).map((e,i)=>({i,a:+(e.anomaly||0).toFixed(2)}))}><XAxis dataKey="i"/><YAxis/><Tooltip/><Line dataKey="a" dot={false}/></LineChart></ResponsiveContainer></div>
<div className="card" style={{marginTop:12}}><h3>Top risky entities</h3>{top.map((e:any)=>(<div key={e.event_id} style={{fontSize:12}}>{e.entity_id} — {+((e.risk||0)).toFixed(2)} ({e.decision})</div>))}</div></div>)}