"use client";import{useEffect,useState}from"react";import Nav from"../../../components/Nav";
export default function P({params}:{params:{id:string}}){const[d,setD]=useState<any>({});
useEffect(()=>{fetch(`http://localhost:8000/api/v1/events/${params.id}`,{headers:{"X-API-Key":"chronos-dev-key"}}).then(r=>r.json()).then(setD).catch(()=>{})},[]);
return(<div><Nav/><h2>Forensic timeline</h2><pre style={{fontSize:11}}>{JSON.stringify(d,null,2)}</pre></div>)}