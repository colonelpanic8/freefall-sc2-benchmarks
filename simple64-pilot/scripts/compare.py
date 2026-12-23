from pathlib import Path
import json,os,sys
os.umask(0o077)
def details(name,mode):
    p=Path(name)
    s=json.loads((p/'summary.json').read_text())
    m=json.loads((p/'metrics.json').read_text())
    events=[json.loads(line) for line in (p/'trace.jsonl').read_text().splitlines()]
    origin=min(r['ts']-r['event']['results'][-1]['timestamp']/1e6 for r in events if r['event'].get('type')=='computer.command.results' and r['event']['results'])
    acks={r['event']['client_event_id']:r['ts'] for r in events if r['event'].get('type')=='input.accepted'}
    commands={u['command_id']:u['command'] for r in events if r['event'].get('type')=='computer.commands' for u in r['event']['updates'] if u['op']=='ready'}
    sent={r['event']['event_id']:r for r in events if r['event'].get('type')=='input.text.append'}
    messages=[]
    for r in events:
        e=r['event']
        if e.get('type')=='planner.review':
            k=e['sent_event_id']
            label={'set_plan':'Opening orders' if not messages else 'New orders','update_queue':'Updated priorities','message_skydive':'Message','set_directive':'Directive','wait_for_update':'Silent review'}.get(e['tool'],e['tool'])
            label+=f" · {e['elapsed_ms']/1000:.1f}s review"
            message=''
            if k:
                wire=sent[k]
                label+=' · '+(f"received in {max(0,round((acks[k]-wire['ts'])*1000))} ms" if k in acks else "no receipt")
                message=wire['event']['text']
                if e.get('queue'):
                    head=message.split(' Queue: ',1)[0]
                    formatted=[f'{i}. {s}' for i,s in enumerate(e['queue'],1)]
                    assert head+' Queue: '+' '.join(formatted)==message
                    if e['tool']=='update_queue': head='Same standing orders'
                    message=head.removeprefix('[Planner] Directive: ')+'\n'+'\n'.join(formatted)
            elif not e.get('applied',True):
                label+=' · skipped'
            elif e['tool']!='wait_for_update':
                message=e.get('text','')
            messages.append([round(r['ts']-origin,2),'Parent',label,message])
        if e.get('type')=='computer.label.updated':
            text=e.get('title') or e.get('text') or e.get('label','')
            if text.startswith('[To Planner]'):
                messages.append([round(r['ts']-origin,2),'Skydive','Report',text.removeprefix('[To Planner]').strip()])
        if e.get('type')=='computer.command.results':
            for result in e['results']:
                command=commands[result['command_id']]
                text=command.get('text','').strip()
                if command['type']=='computer.ink' and result['status']=='succeeded' and text.startswith('[To Planner]'):
                    messages.append([round(result['timestamp']/1e6,2),'Skydive','Report',text.removeprefix('[To Planner]').strip()])
    w=m['window']
    lines=dict(marines=m['trained'].get('Marine',[]),orders=m['orders'],inputs=[round(t,2) for t in s['times'] if t<=w['cutoff']],kills=sorted(t for times in m['killed'].values() for t in times),barracks=m['finished'].get('Barracks',[]),scvs=m['trained'].get('SCV',[]))
    return dict(name=mode,apm=w['apm'],gap=w['maxgap'],duration=w['seconds'],game=m['seconds'],total=m['totals'],check=m['checkpoints'],lines=lines,result=m['result'],messages=sorted(messages),overlap=w['overlap'],sent=s['sent'],accepted=s['accepted'])
def pair(first,second):
    names=[(first,'Tandem'),(second,'Solo')]
    for filename in ['task.txt','binary.txt','seed.txt']:
        assert Path(first,filename).read_bytes()==Path(second,filename).read_bytes()
    m,n=[json.loads(Path(name,'metrics.json').read_text()) for name,label in names]
    assert m['settings']==n['settings'] and m['version']==n['version'], "Mismatched replays"
    runs=[details(*item) for item in names]
    assert runs[0]['messages'] and not runs[1]['messages']
    order='tandem' if Path(first,'trace.jsonl').stat().st_mtime < Path(second,'trace.jsonl').stat().st_mtime else 'solo'
    return dict(runs=runs,seed=Path(first,'seed.txt').read_text().strip(),order=order)
def compare(*args):
    output=args[-1]
    directories=args[:-1]
    assert len(directories)>=2 and not len(directories)%2
    pairs=[pair(*directories[i:i+2]) for i in range(0,len(directories),2)]
    for filename in ['task.txt','binary.txt']:
        assert len({Path(d,filename).read_bytes() for d in directories})==1
    opening=Path(directories[0],'task.txt').read_text().split('Pregame strategy brief (advisory, adjust to the screen):\n')[1].split('**Sources**')[0].replace('**','').strip()
    data=dict(pairs=pairs,opening=opening)
    html=Path('sc2.template').read_text().replace('__DATA__',json.dumps(data,ensure_ascii=False).replace('<','\\u003c'))
    Path(output).write_text(html)
    print(output)
if __name__=='__main__':
    compare(*sys.argv[1:])
