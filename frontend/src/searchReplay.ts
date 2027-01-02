import type {GameState} from './types/game'

export type Node = {
 path:string[], score:number, parent:number, children:number[], start:number, end:number, value:number, reachable:number, rejected:Record<string,number>
}
export type Frame={kind:'Start'|'Choose'|'Score'|'Best'|'Check'|'Limit'|'Dead end'|'Undo'|'Finish',node:number,undo:number,best:number,visited:number}

export function searchReplay(s:GameState,roads:boolean,depth:number,practice:boolean){
 // Mirror planning.cpp and the two depth-first C++ planners. All writes are local.
 const {vertices,edges,hexes}=s.board, pid=0
 const sites=vertices.map(v=>v.owner_id)
 const links=edges.map(e=>e.owner_id??(e.is_blocked?-2:-1))
 const incident=vertices.map(()=>[] as number[])
 for(const e of edges){incident[e.v1].push(e.id);incident[e.v2].push(e.id)}
 const neighbours=incident.map((list,v)=>list.map(id=>edges[id].v1===v?edges[id].v2:edges[id].v1))
 const pip=vertices.map(()=>5)
 for(const h of hexes)if(h.dice_number&&!h.has_saboteur){
  for(const v of h.vertex_ids)pip[v]+=6-Math.abs(7-h.dice_number)
 }
 if(practice&&!sites.includes(pid)&&!links.includes(pid)){
  const first=sites.map((_,i)=>i).filter(v=>sites[v]===null&&neighbours[v].every(n=>sites[n]===null)&&incident[v].some(e=>links[e]===-1))
    .sort((a,b)=>pip[b]-pip[a])[0]
  if(first!==undefined)sites[first]=pid
 }
 const seed=vertices.find(v=>v.owner_id===null&&sites[v.id]===pid)?.id
 const hand=s.players[pid].hand
 const stock=practice?[4,4,2,2]:[hand.WOOD,hand.BRICK,hand.WOOL,hand.GRAIN]
 const touches=(v:number)=>incident[v].some(e=>links[e]===pid)
 const open=(v:number)=>sites[v]===null&&touches(v)&&neighbours[v].every(w=>sites[w]===null)
 const canStart=(v:number)=>sites[v]===pid||(sites[v]===null&&touches(v))
 const initial=sites.map((_,v)=>open(v))
 const nodes:Node[]=[],frames:Frame[]=[]
 let best=0
 let houses=sites.filter(p=>p===pid).length
 let built=links.filter(p=>p===pid).length
 function visit(parent:number,path:string[],value:number,placed:number){
  const index=nodes.length
  let reachable=0
  for(let i=0;i<sites.length;i++)if(!initial[i]&&open(i))reachable+=pip[i]
  const score=value*(roads?2:10)+reachable*(roads?5:1)-path.length
  const node:Node={path,score,parent,children:[],start:frames.length,end:0,value,reachable,rejected:{}}
  nodes.push(node)
  const log=(kind:Frame['kind'],undo=-1)=>frames.push({kind,node:index,undo,best,visited:nodes.length})
  if(parent>=0)nodes[parent].children.push(index)
  log(parent<0?'Start':'Choose')
  // Compare every prefix, including plans shorter than the horizon.
  const leader=nodes[best]
  if(score>leader.score||(score===leader.score&&path.length<leader.path.length)){
   best=index
   log('Best')
  }else log('Score')

  if(path.length===depth)log('Limit')
  else{
   // Group failed checks per state for the lecture. Recurse in C++ candidate order.
   const moves:{site:boolean;id:number}[]=[]
   const reject=(reason:string)=>{node.rejected[reason]=(node.rejected[reason]||0)+1}
   const materials=path.length<Math.min(stock[0],stock[1])
   for(let v=0;v<sites.length;v++){
    if(!materials||placed>=Math.min(stock[2],stock[3]))reject('Missing settlement cards')
    else if(sites[v]!==null)reject('Occupied vertex')
    else if(neighbours[v].some(n=>sites[n]!==null))reject('Adjacent building')
    else if(!touches(v))reject('No connecting road')
    else if(houses>=5)reject('Settlement limit')
    else moves.push({site:true,id:v})
   }
   for(const e of edges){
    if(!materials)reject('Missing road cards')
    else if(links[e.id]!==-1)reject('Occupied or blocked edge')
    else if(built>=15)reject('Road limit')
    else if(!canStart(e.v1)&&!canStart(e.v2))reject('Disconnected edge')
    else moves.push({site:false,id:e.id})
   }
   log(moves.length?'Check':'Dead end')
   for(const {site,id} of moves){
    const move=(site?'Outpost-':'Link-')+id
    if(site){sites[id]=pid;houses++}else{links[id]=pid;built++}
    const child=nodes.length
    visit(index,[...path,move],value+(site?pip[id]:0),placed+Number(site))
    if(site){sites[id]=null;houses--}else{links[id]=-1;built--}
    log('Undo',child)
   }
  }
  node.end=frames.length
 }
 visit(-1,[],0,0)
 frames.push({kind:'Finish',node:best,best,undo:-1,visited:nodes.length})
 return {nodes,frames,seed,stock}
}
