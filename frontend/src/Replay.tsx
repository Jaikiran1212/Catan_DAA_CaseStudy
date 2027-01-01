import React,{useEffect,useMemo,useRef,useState} from 'react'
import {ChevronLeft,ChevronRight,Pause,Play,RotateCcw,Trophy,X,GitFork} from 'lucide-react'
import {GameState} from './types/game'
import {HexBoardSVG} from './components/HexBoardSVG'
import {searchReplay} from './searchReplay'
import './replay.css'

import {Trace,label,headline} from './Trace'
const last=(path:string[])=>path[path.length-1]
const resource=['WOOD','BRICK','WOOL','GRAIN']
function locationOf(s:GameState,move:string){
 const [kind,key]=move.split('-'),id=Number(key),b=s.board
 const a=b.vertices[kind==='Link'?b.edges[id].v1:id]
 const z=kind==='Link'?b.vertices[b.edges[id].v2]:a
 return [(a.x+z.x)*29,(a.y+z.y)*29]
}
export function Replay({live,close}:{live:GameState;close:()=>void}){
 const [s,snapshot]=useState(live)
 const [roads,goal]=useState(false)
 const [practice,demo]=useState(()=>!live.players[0].hand.WOOD||!live.players[0].hand.BRICK)
 const [depth,limit]=useState(practice?3:4)
 const [index,jump]=useState(0),[playing,run]=useState(false),[speed,pace]=useState(650)
 const ref=useRef<HTMLDialogElement>(null)
 useEffect(()=>{const el=ref.current!;el.showModal();return()=>el.close()},[])
 const {nodes,frames,seed,stock}=useMemo(()=>searchReplay(s,roads,depth,practice),[s,roads,depth,practice])
 const end=frames.length-1
 const frame=frames[index],node=nodes[frame.node],best=nodes[frame.best],removed=nodes[frame.undo]
 const finished=index===end,stale=s!==live
 const action=removed?last(removed.path):last(node.path)
 const title=headline(frame,nodes)
 const rejected=Object.entries(node.rejected)
 const checks=frame.kind==='Check'||frame.kind==='Dead end'
 const cost=action?.startsWith('Outpost')?'one wood, brick, wool and grain':'one wood and brick'
 const equation=node.value+' × '+(roads?2:10)+' + '+node.reachable+' × '+(roads?5:1)+' − '+node.path.length+' = '+node.score
 const note={
  Start:'Start with an empty path. Score each position before going deeper, since stopping early is allowed.',
  Choose:'Spend '+cost+'. Push the move onto the path and enter depth '+node.path.length+'.',
  Score:index===1?'The root is the baseline. A build must improve on it.':'This path does not beat the best plan. A later build may still improve it.',
  Best:'Save a copy of this path. Its score survives when the search undoes this move.',
  Check:'Check settlements first, then roads. Skip illegal moves and search each legal branch in order.',
  Limit:'Stop at the chosen depth. Return to the previous call to try another branch.',
  'Dead end':'No candidate passes the checks below. Return without changing the best plan.',
  Undo:'Remove the marked piece and restore '+cost+'. Return to depth '+node.path.length+' with the best score intact.',
  Finish:'All legal paths within the limit have been scored. The board shows the best plan. No real cards were spent.'
 }[frame.kind]
 function nextUndo(){
  let i=index+1
  while(i<end&&frames[i].kind!=='Undo')i++
  seek(i)
 }
 function nextImprovement(){
  for(let i=index+1;i<end;i++){
   if(frames[i].best!==frame.best){seek(i);return}
  }
  seek(end)
 }
 const choices=node.children
 const settlements=node.path.filter(x=>x.startsWith('Outpost')).length
 function seek(i:number){run(false);jump(Math.max(0,Math.min(end,i)))}
 useEffect(()=>{
  if(!playing)return
  if(index>=end){run(false);return}
  const id=setTimeout(()=>jump(index+1),speed)
  return()=>clearTimeout(id)
 },[playing,index,end,speed])
 const board=useMemo(()=>seed===undefined?s:{...s,board:{...s.board,vertices:s.board.vertices.map(v=>v.id===seed?{...v,owner_id:0}:v)}},[s,seed])
 const chain:number[]=[]
 for(let k=frame.node;k>=0;k=nodes[k].parent)chain.unshift(k)
 return <dialog onKeyDown={e=>{
  if(e.target instanceof HTMLInputElement||e.target instanceof HTMLSelectElement)return
  if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();seek(index+(e.key==='ArrowLeft'?-1:1))}
 }} ref={ref} className="replay" aria-label="Backtracking visualization" onCancel={e=>{e.preventDefault();close()}}>
 <div className="replayBody">
 <div className="replayTop"><GitFork/><h2>HexDominion · Backtracking</h2>
 <div className="seg">{['Settlement','Road'].map((t,i)=><button key={t} aria-pressed={roads===!!i} onClick={()=>{goal(!!i);seek(0)}}>{t}</button>)}</div>
 <select aria-label="Board source" value={practice?'demo':'live'} onChange={e=>{demo(e.target.value==='demo');seek(0)}}>
 <option value="live">My hand</option><option value="demo">Practice hand</option></select>
 <select aria-label="Maximum depth" value={depth} onChange={e=>{limit(+e.target.value);seek(0)}}>{[1,2,3,4].map(x=><option key={x} value={x}>Depth {x}</option>)}</select>
 <button aria-label="Close visualization" onClick={close}><X/></button></div>
 <div className="replayMain">
 <section className="replayBoard">
 <div className="reviewMap">
 <HexBoardSVG state={board} buildMode="NONE" selectedTrace={null} onClickEdge={()=>{}} onClickVertex={()=>{}}>
 <g className="reviewMarkers">
 {frame.kind==='Check'&&choices.map(id=>{
  const move=last(nodes[id].path),[x,y]=locationOf(s,move)
  return <g key={id} className="candidatePin" transform={'translate('+x+' '+y+')'}
    onClick={()=>seek(nodes[id].start)}>
   <title>{'Explore '+label(move)}</title>
   <circle r="13" fill="#fff6c7" stroke="#593916" strokeWidth="3"/>
   <text textAnchor="middle" y="5" fill="#432810" fontSize="14" fontWeight="bold">{move.split('-')[1]}</text>
  </g>
 })}

 {[...node.path,...(removed?[action]:[])].map((move,i)=>{
  const [x,y]=locationOf(s,move),undo=i===node.path.length
  return <g key={move} className="replayPin" transform={'translate('+x+' '+y+')'}><circle r="14" stroke="white" strokeWidth="3" fill={undo?'#bf472d':'#064c5d'}/><text fill="white" textAnchor="middle" y="6" fontSize="17" fontWeight="bold">{undo?'×':i+1}</text></g>
 })}
 </g></HexBoardSVG></div>
 <div className="replayBanner">{practice?'Practice · extra cards'+(seed!==undefined?' and a sample settlement':''):'Snapshot · round '+s.round_num}
 {stale?<button onClick={()=>{snapshot(live);seek(0)}}>Refresh board</button>:<small>{'No moves are placed'}</small>}</div>
 <div className="budget">{resource.map((r,i)=><span key={r}>{r} {stock[i]-(i<2?node.path.length:settlements)}</span>)}</div>
 </section>
 <section className="replayInfo" key={frame.kind}>
 <div className="metrics">{[['Visited',frame.visited.toLocaleString()],['Depth',node.path.length],['Score',node.score],['Best',best.score]].map(([k,v])=><div key={k}>{k}<strong>{v}</strong></div>)}</div>
 <div className={'stepNote '+(removed?'undo':'')}>
 <small>{frame.kind} · Step {index+1}</small><h3>{title}</h3><p>{note}</p>
 {checks&&<details open><summary>{rejected.reduce((sum,[,n])=>sum+n,0)} rejected candidates</summary>
 {rejected.map(([reason,n])=><div className="rejectReason" key={reason}>{reason}<b>{n}</b></div>)}</details>}
 </div>
 <div className="equation">{equation}</div>
 <small>Built value × {roads?2:10} + new site value × {roads?5:1} − moves</small>
 <h4>{finished?'Best path':'Call stack'} · {chain.length} {chain.length===1?'level':'levels'}</h4>
 <div className="chain">{chain.map((id,i)=><button key={id} aria-current={id===frame.node} onClick={()=>seek(nodes[id].start)} style={{marginLeft:i*13}}><span>{i}</span>{id?label(last(nodes[id].path)):'Starting board'}<b>{nodes[id].score}</b></button>)}</div>
 {choices.length>0&&!finished&&<><h4>Branches · {choices.length}</h4>
 <div className="branches">{choices.map(id=><button className={nodes[id].end<=index?'seen':''} key={id} onClick={()=>seek(nodes[id].start)}>{nodes[id].end<=index?'✓ ':''}{label(last(nodes[id].path))}</button>)}</div></>}
 <div className="bestRoute"><Trophy size={16}/> {best.path.map(label).join(' → ')||'Keep current board'}</div>
 <details><summary>How is the score calculated?</summary><p>Each site is worth 5 plus its adjacent production dots. Multiply the total value of new settlements by {roads?2:10} and the total value of newly reachable open sites by {roads?5:1}. Subtract one per move. Shorter paths win ties.</p></details>
 </section>
 <Trace {...{frames,nodes,index,seek,stock,roads,depth}}/>
 </div>
 <div className="playbar">
 <button aria-label="Restart" onClick={()=>seek(0)}><RotateCcw size={17}/></button>
 <button title="Previous step (←)" aria-label="Previous step" disabled={!index} onClick={()=>seek(index-1)}><ChevronLeft/></button>
 <button className="startReplay" onClick={()=>{if(finished)jump(0);run(!playing)}}>{playing?<Pause size={16}/>:<Play size={16}/>}{playing?'Pause':'Play'}</button>
 <button title="Next step (→)" aria-label="Next step" disabled={finished} onClick={()=>seek(index+1)}><ChevronRight/></button>
 <input type="range" aria-label="Search step" min="0" max={end} value={index} onChange={e=>seek(+e.target.value)}/>
 <small>{index+1} / {frames.length}</small>
 <select aria-label="Playback speed" value={speed} onChange={e=>pace(+e.target.value)}>{[1300,650,325,65].map((n,i)=><option key={n} value={n}>{[.5,1,2,10][i]}×</option>)}</select>
 <button disabled={finished} onClick={nextUndo}>Next undo</button>
 <button disabled={finished} onClick={nextImprovement}>Next best</button>
 <button onClick={()=>seek(end)}>Best plan</button>
 </div></div></dialog>
}
