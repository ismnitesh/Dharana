import {tools,decisions,snapshot,simulate} from './model';

const byId=<T extends HTMLElement=HTMLElement>(id:string)=>document.getElementById(id) as T;
const select=(id:string)=>byId<HTMLSelectElement>(id);
const text=(id:string,value:string)=>byId(id).textContent=value;
const json=(obj:unknown)=>JSON.stringify(obj,null,2);
const tabs=document.querySelectorAll<HTMLButtonElement>('[data-tab]');
function show(index:number){
  stop();
  tabs.forEach((btn,i)=>btn.setAttribute('aria-pressed',String(i===index)));
  document.querySelectorAll<HTMLElement>('[data-view]').forEach((panel,i)=>panel.hidden=i!==index);
}
tabs.forEach((btn,i)=>btn.onclick=()=>show(i));

const script=[
 ['Codex','Order writes now use PostgreSQL. I’ll save the cutover date.',0,'A durable entry is queued. A new session can reference its ID.'],
 ['Gemini','New session. Which database should the checkout tests use?',2,'Look for recent decisions under the same user and project. The timeline returns summaries.'],
 ['Gemini','I found a cutover entry. Let me check the source.',1,'Follow the episode ID to read the full redacted entry.'],
 ['Gemini','Use PostgreSQL. The team switched on February 20 and recorded it on February 23.',1,'The answer comes from the recorded migration. Real client onboarding is planned.'],
] as const;
let position=0;
let timer:number|undefined;
function stop(){
  window.clearInterval(timer);
  timer=undefined;
  text('play','Play scenario');
}
function replay(){
  const [, ,index,hint]=script[position];
  const tool=tools[index];
  document.querySelector('.journey')!.setAttribute('data-position',String(position));
  text('step','Step '+(position+1)+' / 4');
  text('tool',tool.name);
  text('explain',hint);
  text('trace',json({name:tool.name,arguments:tool.args,result:tool.response}));
  byId('chat').replaceChildren(...script.slice(0,position+1).map(([agent,line])=>{
    const p=document.createElement('p');
    const name=document.createElement('strong');
    name.textContent=agent;
    p.append(name,line);
    return p;
  }));
  if(position===3)stop();
}
byId('next').onclick=()=>{position=(position+1)%4;replay()};
byId('reset').onclick=()=>{stop();position=0;replay()};
byId('play').onclick=()=>{
  if(timer!==undefined)return stop();
  if(position===3){position=0;replay()}
  text('play','Pause');
  timer=window.setInterval(()=>{position++;replay()},3200);
};
replay();

function history(){
  const {database,events}=snapshot(+select('effective').value,+select('recorded').value);
  const n=events.length;
  const answers=[
    database,
    n>1?events[1].content:'No migration proposal recorded yet.',
    n>3?'March 12, for receipt delivery.':'No Redis entry yet.',
    n>2?'PostgreSQL replaced MongoDB.':'The original database decision still stands.',
    [database,...events.slice(3).map(d=>d.title)].join(' · '),
  ];
  const q=select('question').selectedIndex;
  const source=events[[n>2?2:0,1,3,2,n-1][q]];
  text('answer',answers[q]);
  text('evidence',source?source.title+' · '+source.agent+' · logged '+source.logged:'No supporting episode within both cutoffs.');
  text('mini','Checkout API → '+database+(n>3?' + Redis':''));
  byId('history').replaceChildren(...events.toReversed().map(d=>{
    const entry=document.createElement('details');
    const title=document.createElement('summary');
    title.textContent=d.date+' · '+d.title;
    entry.append(title,d.content+' Recorded '+d.logged+' by '+d.agent+'.');
    entry.open=d===source;
    return entry;
  }));
}
for(const id of ['effective','recorded','question']) select(id).onchange=history;
history();

const stages=[
  ['Incoming text','A developer pasted a fictional assignment into a payment note. Avoid including credentials in any memory.'],
  ['Pattern match','The example highlights a secret-shaped value. Real detection uses patterns and entropy and may miss some values.'],
  ['Redacted episode','PostgreSQL receives the masked note. The queue points to the entry by ID.'],
  ['Worker input','The worker reads the masked note for extraction. A configured external model can receive this text.'],
];
const masks=document.querySelectorAll<HTMLButtonElement>('[data-mask]');
masks.forEach((btn,i)=>btn.onclick=()=>{
  masks.forEach((b,j)=>b.setAttribute('aria-pressed',String(i===j)));
  text('secret','Updated payment integration.\nAPI_KEY = '+['FAKE_DEMO_VALUE','⟦ FAKE_DEMO_VALUE ⟧','[REDACTED:CREDENTIAL]','[REDACTED:CREDENTIAL]'][i]);
  text('stage',stages[i][0]);text('privacy',stages[i][1]);
});
masks[0].click();

const map=byId('map').querySelector('svg')!;
const nodes=['MongoDB','Approval','PostgreSQL','Redis','Replicas','Pool'];
const links=['stores','proposes','stores','queues','reports','limits'];
let focus=2;
let x=0,y=0,zoom=1;
function view(){map.setAttribute('viewBox',[x,y,560/zoom,390/zoom].join(' '))}
function magnify(factor:number){
  const next=Math.max(.7,Math.min(2.5,zoom*factor));
  x+=280/zoom-280/next;y+=195/zoom-195/next;zoom=next;view();
}
byId('zoomIn').onclick=()=>magnify(1.2);
byId('zoomOut').onclick=()=>magnify(1/1.2);
byId('center').onclick=()=>{x=y=0;zoom=1;view()};
map.onpointerdown=e=>{
  if((e.target as Element).closest('g'))return;
  map.setPointerCapture(e.pointerId);
};
map.onpointermove=e=>{
  if(!map.hasPointerCapture(e.pointerId))return;
  const scale=map.getScreenCTM()?.a||1;
  x-=e.movementX/scale;y-=e.movementY/scale;view();
};
function graph(){
  const at=Number(select('graphDate').value);
  const filter=select('kind').value;
  const visible=decisions.filter(d=>d.index<=at&&(!filter||d.kind===filter));
  if(!visible.some(d=>d.index===focus))focus=visible.at(-1)?.index??-1;
  // Only the static scenario labels and coordinates enter the SVG.
  let edges='',points='';
  for(const {index:i} of visible){
    const a=i*Math.PI/3;
    const cx=280+207*Math.cos(a),cy=195+162*Math.sin(a);
    const old=i===0&&at>=2;
    edges+=`<line x1="280" y1="195" x2="${cx}" y2="${cy}" stroke="${i===focus?'var(--accent)':'var(--muted)'}" stroke-dasharray="${old?'5 5':'none'}"/>`;
    points+=`<g transform="translate(${cx} ${cy})" tabindex="0" role="button" aria-label="${nodes[i]}" data-node="${i}">
      <rect x="-66" y="-26" width="132" height="52" rx="14" fill="var(--surface)" stroke="${i===focus?'var(--accent)':'var(--line)'}"/>
      <text y="-2">${nodes[i]}</text><text y="17" class="edge">${old?'superseded':links[i]}</text></g>`;
  }
  map.innerHTML=edges+points+'<rect x="210" y="170" width="140" height="50" rx="24" fill="#5846bb"/><text y="201" x="280" style="fill:white">Checkout API</text>';
  map.querySelectorAll<SVGGElement>('g').forEach(node=>{
    function inspect(){
      focus=Number(node.dataset.node);graph();
      map.querySelector<SVGGElement>('[data-node="'+focus+'"]')?.focus({preventScroll:true});
    }
    node.onclick=inspect;
    node.onkeydown=e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();inspect()}};
  });
  const d=decisions[focus];
  text('source',d?d.title+' · '+d.kind+'\n'+d.date+' · '+d.agent+'\n\n'+d.content+(focus===0&&at>=2?' Superseded on Feb 20.':''):'No matching episodes yet. Choose a later date or another type.');
}
select('graphDate').onchange=select('kind').onchange=graph;
graph();

const picker=select('tools');
const args=byId<HTMLTextAreaElement>('args');
byId('copyArgs').onclick=async()=>{
  try{await navigator.clipboard.writeText(args.value);text('copyArgs','Copied')}
  catch{args.select();text('copyArgs','Text selected')}
  setTimeout(()=>text('copyArgs','Copy JSON'),2000);
};
function run(){
  try{text('response',json(simulate(tools[picker.selectedIndex],JSON.parse(args.value))))}
  catch{text('response','Invalid JSON. Check commas and double quotes, or reset the sample.')}
}
function resetTool(){
  const tool=tools[picker.selectedIndex];
  text('scope',(tool.planned?'Planned · ':'Implemented · ')+'dharana:'+tool.scope);
  text('description',tool.description);
  byId<HTMLAnchorElement>('reference').href='/docs/'+tool.name+'.html';
  args.value=json(tool.args);
  run();
}
picker.onchange=resetTool;
byId('restore').onclick=resetTool;
byId('run').onclick=run;
const requested=new URLSearchParams(location.search).get('tool');
if(tools.some(t=>t.name===requested))picker.value=requested!;
resetTool();
show(requested?4:0);
