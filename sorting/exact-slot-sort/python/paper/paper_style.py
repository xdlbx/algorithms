"""Shared typography, page furniture and paired comparison plots for the collection."""
import math
import json
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph

LANGUAGE_ORDER = ('python','java','rust','ruby','cpp')
DISPLAY = dict(python='Python', java='Java', rust='Rust', ruby='Ruby', cpp='C++')
TEAL=HexColor('#08786E');INK=HexColor('#17303A');MUTED=HexColor('#4E656E');LIGHT=HexColor('#D9E5E5');GREY=HexColor('#F1F6F5');ORANGE=HexColor('#B05D2F')
def text(c,x,y,msg,size=10,font='Helvetica',color=INK):
    c.setFont(font,size);c.setFillColor(color);c.drawString(x,y,str(msg))
def right(c,x,y,msg,size=10,font='Helvetica',color=INK):
    c.setFont(font,size);c.setFillColor(color);c.drawRightString(x,y,str(msg))
def para(c,x,top,width,msg,size=11,leading=15,font='Times-Roman',color=INK):
    s=ParagraphStyle('p',fontName=font,fontSize=size,leading=leading,textColor=color)
    q=Paragraph(escape(msg),s);_,h=q.wrap(width,9999);q.drawOn(c,x,top-h);return top-h
def section(c,y,label,msg,width=500):
    text(c,54,y,label,13.5,'Helvetica-Bold');return para(c,54,y-9,width,msg)-18
def rule(c,y,x1=54,x2=558,color=LIGHT):
    c.setStrokeColor(color);c.setLineWidth(.55);c.line(x1,y,x2,y)
def header(c,group,title,sub=None):
    text(c,54,742,group.upper(),8.4,'Helvetica-Bold',TEAL)
    y=para(c,54,719,510,title,28,32,'Times-Bold')
    if sub:y=para(c,54,y-7,510,sub,14,18,'Times-Italic',MUTED)
    return y-24
def footer(c,title,pg):
    rule(c,41)
    text(c,54,26,title,8,'Helvetica',MUTED)
    if pg == 1:
        slug = title.lower().replace(' ', '-')
        repo = Path(__file__).resolve().parents[4]
        decisions = list(repo.glob(f'*/{slug}/python/paper/eligibility.json'))
        if decisions:
            decision, = decisions
            qualified = json.loads(decision.read_text())['qualified']
            status = 'SPEED  /  SCOPED LANGUAGE RELEASES' if qualified else 'SPEED  /  RESEARCH ONLY'
            right(c,558,742,status,8.4,'Helvetica-Bold',TEAL if qualified else ORANGE)
            c.linkURL('https://github.com/xdlbx/algorithms/blob/main/sorting/exact-slot-sort/python/release/alternatives.md#'+slug,
                      (558-c.stringWidth(status,'Helvetica-Bold',8.4),739,558,751))
        label = 'Original work: CC0 1.0 Universal'
        right(c,535,26,label,8,color=TEAL)
        c.linkURL('https://github.com/xdlbx/algorithms#reuse', (535-c.stringWidth(label,'Helvetica',8),23,535,35))
    right(c,558,26,str(pg),8,color=MUTED)
    c.showPage()
def source(c,x,y,label,url):
    text(c,x,y,label,8.5,'Helvetica',TEAL);c.linkURL(url,(x,y-2,x+c.stringWidth(label,'Helvetica',8.5),y+9),relative=0)

def comparison_plot(c, y, rows, unit, row_height=17, masked_label="Timer limit"):
    """Each row has (input label, paired ratio or None, control label, absolute time)."""
    finite = [math.log2(ratio) for _,ratio,_,_ in rows if ratio is not None and ratio > 0]
    a, b = min(-2,math.floor(min(finite))), max(2,math.ceil(max(finite)))
    def pos(log_value):
        return 177+(log_value-a)/(b-a)*164
    top=y-23
    bottom=top-row_height*(len(rows)-1)-6
    text(c,54,y,'Input',8.2,'Helvetica-Bold',MUTED)
    text(c,360,y,'Fastest baseline',8.2,'Helvetica-Bold',MUTED)
    right(c,558,y,unit,8.2,'Helvetica-Bold',MUTED)
    for exponent in sorted({a,0,b,*[i for i in range(a+1,b) if i%2==0]}):
        xx=pos(exponent)
        c.setStrokeColor(TEAL if exponent==0 else LIGHT)
        c.setLineWidth(.9 if exponent==0 else .45)
        c.line(xx,bottom,xx,y-7)
        label=f'{2**exponent:g}x' if exponent>=0 else f'1/{2**(-exponent)}'
        right(c,xx+5,y,label,7,color=MUTED)
    for i,(name,ratio,baseline,cost) in enumerate(rows):
        yy=top-i*row_height
        text(c,54,yy-2,name,8.15)
        if ratio is None:
            text(c,181,yy-2,masked_label,8,'Helvetica-Oblique',MUTED)
        else:
            xx=pos(math.log2(ratio))
            zero=pos(0)
            c.setFillColor(TEAL if ratio>=1 else ORANGE)
            c.rect(min(xx,zero),yy-1,max(.8,abs(zero-xx)),3.1,stroke=0,fill=1)
            c.circle(xx,yy+.5,2.3,stroke=0,fill=1)
        text(c,360,yy-2,baseline,8.1)
        right(c,558,yy-2,cost,8.3)
    return bottom-20
