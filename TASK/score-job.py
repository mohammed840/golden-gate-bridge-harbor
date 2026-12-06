"""Score each collected trial under the same rubric and preserve model identity."""
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'tests'))
from grade import grade

job=Path(sys.argv[1]).resolve()
rows=[]
for path in sorted(job.glob('*/result.json')):
    result=json.loads(path.read_text())
    trial=path.parent
    failure=result.get('exception_info')
    if failure:
        rows.append({'trial':trial.name,'status':'trial_error','error':failure.get('exception_type')})
        continue
    out=trial/'astra'
    grade(trial/'artifacts/bridge.dxf',out,True)
    record=json.loads((out/'score.json').read_text())
    agent=result.get('agent_info') or {}
    rows.append({'trial':trial.name,'agent':agent.get('name'),'solver':result['config']['agent'].get('model_name') or agent.get('model_info'),
                 'status':record['status'],'reward':record['reward'],
                 'geometry_points':record.get('geometry_points',0),'visual_points':record.get('visual_points',0)})
if not rows:
    raise SystemExit('No Harbor trial results found.')
(job/'bridge-scores.json').write_text(json.dumps(rows,indent=2))
print(job/'bridge-scores.json')
