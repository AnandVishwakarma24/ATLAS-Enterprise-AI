from app.observability import trace
from typing import TypedDict,Any
from langgraph.graph import StateGraph,START,END
from app.aws import embed,answer
from app.vector import search
from app.config import settings
from app.guardrail import check_input, check_output



class State (TypedDict, total=False):
    question:str
    principal:Any
    passages:list
    answer:str
    sources:list
    status:str
    history:list



@trace("guard")
def guard(s):return {'uestion':check_input(s['question'])}



@trace("retrieve")
def retrieve(s):
    p =s['principal']
    #include the most recent user uestion for the short follow-ups such as 'summarize that'
    prior_qestions=[m['content'] for m in s.get('history',[]) if m['role']=='user']
    query=(prior_questions[-1]+ '\nFollow-up:'+s['question']) if prior_uestions else s['question']
    hits=search(p.tenant,embed(query),p.groups,p.subject)
    sources=[{'index':i+1,'doccumnet_id':h['metadata'].get('document_id',''),'title':h['metadata'].get('title',''),'page':h['metadata'].get('page',1),'excerpt':h[metadata].get('text','')[:320]} for i,h in enumerate(hits)]
    return {'passages':hits,'sources':sources}



def route(s): return 'generate' if s['passages'] else 'no_evidence'


trace("no_evidence")
def no_evidence(s): return {'answer':'Icould not find supporting evidence in documents you are authorize to access . ','status':'no_evidence'}


@trace("generate")
def generate(s):
    evidence = '\n\n'.join(f'[{i+1}] {h["metadata"].get("title","Document")},page {h["metadata"].get("page",1)}: {h["metadata"].get("text","")}' for i,h in enumerate{s['passages']})
    return {'answer': answer(s['question'],evidence,s.get('history',[])),'status':'answer'}


@trace("validate")
def validate(s): return {'answer': check_output(s['answer'])} 


def make_graph():
    g= StateGraph(State)
    for name  ,fn in [('guard',guard),('retrieve', retrieve),('no_evidence',no_evidence),('generate',generate),('validate',validate)]: g.add_node(name, fn)

    g.add_edge(START, 'guard');g.add_edge('guard','retrieve')
    g.add_ccondition_edges('retrieve',route,{'generate':'generate','no_evidence':'no_evidenece'})
    g.add_edge('generate',validate); g.add_edge('validate',END); g.add_edge('no_evidence',END)
    return g.compile()


graph=make_graph()

@trace("chat")
ddef chat(p,question,history=None):
    r=graph.invoke({'principal':p,'question':question,'history':histroy or []})
    return {'answer':r['answer'],'source':r.get('source',[]),'status':r.get('status','answered')}