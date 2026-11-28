"""Collect JaCoCo source lines and branches from the seven Java libraries."""
import csv
from pathlib import Path
from xml.etree import ElementTree as XML

here=Path(__file__).resolve().parent
repo=here.parents[4]
summary=[]
for pom in sorted(repo.glob('*/*/java/pom.xml')):
    leaf=pom.parents[1]
    cls=next(leaf.glob('*.lean')).stem
    doc=XML.parse(pom.parent/'target/site/jacoco/jacoco.xml')
    package,=doc.getroot().findall('package')
    src=package.find(f"sourcefile[@name='{cls}.java']")
    start_of_main=[int(m.get('line')) for m in package.findall(f"class[@name='{package.get('name')}/{cls}']/method") if m.get('name')=='main']
    # These source files end with their demonstration main, where one is present.
    if start_of_main:
        text=(pom.parent/f'{cls}.java').read_text().splitlines()
        closing=next(i for i in range(start_of_main[0],len(text)) if text[i]=='  }')
        assert all(line.strip() in ('','}') for line in text[closing+1:])
    lines=[r for r in src.findall('line') if not start_of_main or int(r.get('nr'))<start_of_main[0]]
    c=sum(int(line.get('ci'))>0 for line in lines);b=sum(int(line.get('cb')) for line in lines)
    total_b=b+sum(int(line.get('mb')) for line in lines)
    summary.append(dict(algorithm=leaf.name,covered_lines=c,total_lines=len(lines),line_pct=round(100*c/len(lines),2),
                        covered_branches=b,total_branches=total_b,branch_pct=round(100*b/total_b,2),
                        missed_lines=' '.join(l.get('nr') for l in lines if int(l.get('ci'))==0),
                        partial_branch_lines=' '.join(l.get('nr') for l in lines if int(l.get('mb')))))
with (here/'production-coverage.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,summary[0].keys());w.writeheader();w.writerows(summary)
