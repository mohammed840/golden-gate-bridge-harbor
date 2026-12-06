import argparse
import json
from pathlib import Path
from geometry import InvalidDrawing, measure, read
from judge import MODEL, judge
from render import evidence


def grade(path, logs, local):
    logs.mkdir(parents=True,exist_ok=True)
    for name in ('reward.txt','reward.json','score.json','astra.json','candidate.png'):
        (logs/name).unlink(missing_ok=True)
    try:
        doc,parts=read(path)
    except InvalidDrawing as exc:
        report={'status':'invalid_submission','reason':str(exc),'reward':0}
    else:
        checks=measure(doc,parts)
        picture=logs/'candidate.png'
        evidence(doc,parts,picture)
        (logs/'geometry.json').write_text(json.dumps(checks,indent=2))
        visual=judge(picture,logs,local)
        det=sum(checks.values())
        vis=sum(v['points'] for v in visual.values())
        report={'status':'graded','model':MODEL,'deterministic':checks,'visual':visual,
                'geometry_points':det,'visual_points':vis,'reward':(det+vis)/100}
    (logs/'score.json').write_text(json.dumps(report,indent=2))
    (logs/'reward.txt').write_text(str(report['reward'])+'\n')
    print(json.dumps(report))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('drawing',type=Path)
    parser.add_argument('logs',type=Path)
    parser.add_argument('--local-codex',action='store_true',help='Use the signed-in host Codex CLI for Astra.')
    args=parser.parse_args()
    grade(args.drawing,args.logs.resolve(),args.local_codex)
