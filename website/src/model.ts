export const decisions = [
  ['Jan 10','Jan 10','MongoDB selected','The prototype stores variable checkout forms as documents.','architecture','Codex'],
  ['Feb 05','Feb 05','Migration approved','The team needs relational constraints for linked orders and payments. The live store is unchanged.','decision','Gemini'],
  ['Feb 20','Feb 23','PostgreSQL cutover','Order writes switched on February 20. The team logged the completed migration three days later.','decision','Codex'],
  ['Mar 12','Mar 12','Redis introduced','Receipt delivery moved to a background queue. Orders still live in PostgreSQL.','handoff','Claude Code'],
  ['Apr 08','Apr 09','Read replicas added','Reports use replicas so analytics no longer compete with writes on the primary.','architecture','Codex'],
  ['May 15','May 15','Pooling enabled','A shared pool limits concurrent database connections during checkout spikes.','bug_fix','Gemini'],
].map(([date,logged,title,content,kind,agent],index)=>({date,logged,title,content,kind,agent,index}));

export function snapshot(effective:number, recorded:number) {
  const events = decisions.slice(0,Math.min(effective,recorded)+1);
  return {events,database:events.length>=3?'PostgreSQL':'MongoDB'};
}

const id='00000000-0000-4000-8000-000000000003';
const project='checkout-api';
const summary={episode_id:id,title:decisions[2].title,memory_type:'decision',source_agent:'Codex',
  created_at:'2026-02-23T10:00:00Z',status:'indexed'};
const record={project,title:summary.title,content:decisions[2].content,memory_type:'decision',source_agent:'Codex'};
const stamp='2026-03-01T00:00:00Z';
export interface Tool {
  name:string; scope:string; description:string;
  fields:Record<string,string>; args:Record<string,unknown>; response:Record<string,unknown>;
  note:string;
}
const slug='Required string · 1–63 lowercase letters, digits or hyphens. Start with a letter or digit.';
const kinds='decision, bug_fix, architecture, handoff, command or preference';
export const tools:Tool[]=[
  {name:'record_memory',scope:'write',description:'Save a short engineering decision and queue graph extraction.',
    fields:{project:slug,title:'Required string · 1–140 characters',content:'Required summary · 1–12,000 characters',memory_type:'Required enum · '+kinds,source_agent:'String · defaults to unknown',tags:'Array of up to 10 strings',idempotency_key:'String · up to 128 characters. Reuse for retries.'},
    args:record,response:{episode_id:id,status:'queued',redactions_applied:0},
    note:'A queued receipt confirms a durable episode. Extraction runs later. Matching retries can return duplicate with the original ID. Keep the same payload and key if delivery is uncertain.'},
  {name:'get_episode',scope:'read',description:'Read the redacted source behind a decision.',
    fields:{episode_id:'Required UUID string · use the receipt or a timeline entry.'},
    args:{episode_id:id},response:{...summary,project,tags:[],content:record.content,processed_at:'2026-02-23T10:00:15Z',truncated:false},
    note:'Check truncated before quoting the entry. Long results can be shortened to fit the response budget. An unavailable ID returns NOT_FOUND. Verify access through the project timeline.'},
  {name:'get_project_timeline',scope:'read',description:'Browse recent episodes in reverse order of recording.',
    fields:{project:slug,since:'RFC 3339 timestamp · defaults to 14 days ago',until:'RFC 3339 timestamp · defaults to now',memory_types:'Optional array · '+kinds,limit:'Integer · 1–30, default 15'},
    args:{project,since:'2026-02-20T00:00:00Z',until:stamp,limit:5},response:{episodes:[summary]},
    note:'Use a timezone on both bounds and keep since at or before until. Widen the range if the list is empty. Fetch detailed content separately with get_episode.'},
  {name:'search_memory',scope:'read',description:'Find relevant facts at a point in time.',
    fields:{query:'Required natural-language string',project:'Optional project slug. Omit for all your projects.',memory_types:'Optional array · '+kinds,as_of:'RFC 3339 timestamp · defaults to current facts',limit:'Integer · 1–15, default 5'},
    args:{project,query:'Which database stores orders?',as_of:stamp},
    response:{results:[{fact_id:'checkout-api/00000000-0000-4000-8000-000000000013',fact:'Orders use PostgreSQL',project,memory_type:'decision',valid_from:'2026-02-20T00:00:00Z',invalid_at:null,source_agent:'Codex',episode_id:id,relevance_score:0.93}],total_matched:1,truncated:false,next_hint:'Read the source episode.'},
    note:'Results fit a 2,500-token estimate. Scores are illustrative. Follow episode_id to inspect the redacted source. For queued memories, check the timeline while indexing finishes.'},
  {name:'invalidate_fact',scope:'write',description:'Mark a fact as superseded while keeping its history.',
    fields:{fact_id:'Required fact identifier',reason:'Required string · up to 500 characters',invalid_at:'RFC 3339 timestamp · defaults to current UTC time'},
    args:{fact_id:'checkout-api/00000000-0000-4000-8000-000000000011',reason:'Order storage migrated',invalid_at:'2026-02-20T00:00:00Z'},
    response:{fact_id:'checkout-api/00000000-0000-4000-8000-000000000011',status:'invalidated',invalid_at:'2026-02-20T00:00:00Z'},
    note:'Use a fact ID from a search result. An episode ID identifies an entire entry and cannot stand in for the fact ID. The first correction keeps its reason and cutoff on retry. Future cutoffs are rejected. This example is simulated.'},
];

function validTimestamp(value:string){
  const match=/^(\d{4}-\d\d-\d\d)T([01]\d|2[0-3]):[0-5]\d:[0-5]\d(?:\.\d+)?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)$/.exec(value);
  if(!match || match[1].startsWith('0000') || !Number.isFinite(Date.parse(value))) return false;
  // Parse the calendar portion separately so offsets cannot shift the date.
  return new Date(match[1]).toISOString().slice(0,10)===match[1];
}

function invalid(hint:string){
  return {error_code:'INVALID_ARGUMENT',message:'Invalid tool input.',recovery_hint:hint};
}
export function simulate(tool:Tool,input:unknown):Record<string,unknown>{
  if(!input || typeof input!=='object' || Array.isArray(input)) return invalid('Supply a JSON object.');
  const values=input as Record<string,unknown>;
  for(const key of Object.keys(values)){
    if(!Object.hasOwn(tool.fields,key)) return invalid('Remove the unexpected field '+key);
  }
  for(const [key,rule] of Object.entries(tool.fields)){
    const value=values[key];
    if(value===undefined && !rule.startsWith('Required')) continue;
    if(key==='limit'){
      if(typeof value!=='number'||!Number.isInteger(value)||value<1||value>(tool.name==='search_memory'?15:30)) return invalid(rule);
    }else if(key==='tags'||key==='memory_types'){
      if(!Array.isArray(value)||value.some(item=>typeof item!=='string'||(key==='memory_types'&&!validKind(item)))||(key==='tags'&&value.length>10)) return invalid(rule);
    }else {
      if(typeof value!=='string'||(!value && rule.startsWith('Required'))) return invalid(key+' — '+rule);
      if((key==='query'||key==='reason')&&!value.trim()) return invalid('Enter a nonblank '+key+'.');
      if(key==='fact_id'&&!/^[a-z0-9][a-z0-9-]{0,62}\/[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(value)) return invalid('Use the fact ID returned by search_memory.');
      if(key==='invalid_at'&&Date.parse(value)>Date.now()) return invalid('Choose a cutoff at or before now.');
      const max:Record<string,number>={title:140,content:12000,reason:500,idempotency_key:128};
      if([...value].length>max[key] || (key==='project'&&!/^[a-z0-9][a-z0-9-]{0,62}$/.test(value)) ||
         (key==='memory_type'&&!validKind(value)) || (rule.startsWith('RFC')&&!validTimestamp(value)) ||
         (key==='episode_id'&&!/^[a-f\d]{8}(-[a-f\d]{4}){3}-[a-f\d]{12}$/i.test(value))) return invalid(key+' — '+rule);
    }
  }
  if(Date.parse(String(values.since))>Date.parse(String(values.until))) return invalid('Move since before until.');
  if(tool.name==='get_episode' && values.episode_id!==id) return {error_code:'NOT_FOUND',message:'Episode unavailable.',recovery_hint:'Reset to the sample ID.'};
  if(tool.name==='invalidate_fact') return {...tool.response,fact_id:values.fact_id,invalid_at:values.invalid_at??stamp};
  if(tool.name==='get_project_timeline'){
    const time=Date.parse(summary.created_at);
    if(values.project!==project||Date.parse(String(values.since))>time||Date.parse(String(values.until))<time||
      (Array.isArray(values.memory_types)&&!values.memory_types.includes('decision'))) return {episodes:[]};
  }
  return tool.response;
}
function validKind(value:string){return kinds.replace(' or ',', ').split(', ').includes(value)}
