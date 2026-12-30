import re,io,os
from math import isfinite
def n(x):return type(x) in (int,float) and isfinite(x)
def audit(r,b):
 out=[]
 def flag(level,topic,detail):out.append('【'+level+' · '+topic+'】'+detail)
 for k,base,reason,test in [
 ('应收账款','营业收入','客户账期变化','收入截止、应收计价。抽查期末签收、函证及期后回款'),
 ('存货','营业成本','备货或滞销','存货计价。核对库龄、盘点表与期后销售价格'),
 ('在建工程','营业收入','扩产尚未投产','固定资产分类。检查验收单、转固时间和折旧起点')]:
  if all(n(row.get(key)) for row in [r,b] for key in [k,base]) and min(b[k],b[base])>0:
   u=r[k]/b[k]-1;v=r[base]/b[base]-1
   if u-v>=.1 and u>0:flag('优先' if u-v>=.25 else '关注',k,f'{k}增长 {u:.1%}，{base}变化 {v:+.1%}，增速差 {(u-v)*100:.1f} 个百分点，达到 10 点筛查线。可能系{reason}。核验{test}。')
 p,c='净利润','经营活动现金净流量'
 if all(n(row.get(k)) for k in [p,c] for row in (r,b)) and r[p]>b[p] and r[c]<b[c]:
  flag('优先','现金背离',f'利润增加 {r[p]-b[p]:.2f} 亿元，经营现金下降 {b[c]-r[c]:.2f} 亿元。核对营运资金变化及大额回款的分类和截止。')
 if n(r.get('资本开支')) and n(r.get(c)) and r['资本开支']>0 and r[c]<r['资本开支']:
  flag('关注','投资支出',f"资本开支超过经营现金 {r['资本开支']-r[c]:.2f} 亿元。核对工程合同、投资付款及借款流水，检查资本化和现金流分类。")
 return out
def report(rows,q,notes,risks):
 a=rows[-1]
 k='综合经营'
 if re.search('审计|异常|风险|核查',q):k='审计风险'
 elif re.search('现金|盈利质量|背离|回款',q):k='盈利质量'
 elif re.search('偿债|杠杆|负债|融资',q):k='偿债能力'
 elif re.search('营运|周转|应收|存货',q):k='营运效率'
 elif re.search('资本|投资|工程',q):k='投资支出'
 elif re.search('利润|杜邦|回报|ROE',q,re.I):k='盈利与回报'
 groups={'综合经营':['营业收入','净利润','经营活动现金净流量'],'盈利质量':['净利润','经营活动现金净流量','自由现金流'],'偿债能力':['流动比率','速动比率','利息保障倍数'],'营运效率':['应收账款','存货','应付账款'],'投资支出':['资本开支','经营活动现金净流量','在建工程'],'盈利与回报':['毛利率','净利率','杜邦ROE'],'审计风险':['净利润','经营活动现金净流量','应收账款']}
 focus=groups[k]
 main=[]
 for key in focus:
  v=[(r['年度'],r[key]) for r in rows if n(r.get(key))]
  if not v:continue
  def fmt(x):return f'{x:.2%}' if key in ['毛利率','净利率','杜邦ROE'] else f'{x:.2f}'+(' 倍' if k=='偿债能力' else ' 亿元')
  lo=min(v,key=lambda t:t[1]);hi=max(v,key=lambda t:t[1])
  main.append(f'{key}  '+(f'{lo[0]} 年 {fmt(lo[1])}' if len(v)==1 else f'最低 {fmt(lo[1])}（{lo[0]}），最高 {fmt(hi[1])}（{hi[0]}）'))
 if k in ['盈利质量','审计风险','综合经营']:
  dif=[(r['年度'],r['经营活动现金净流量']-r['净利润']) for r in rows if all(n(r.get(x)) for x in ['经营活动现金净流量','净利润'])]
  if dif:
   y,v=min(dif,key=lambda t:t[1]);main.insert(0,f'经营现金净额减净利润在 {y} 年最低，为 {v:+.2f} 亿元。共 {sum(v<0 for _,v in dif)} 期经营现金低于利润。')
 if k=='审计风险':main.insert(0,'优先复核经营现金、应收、存货和资本化。筛查结果需与原始凭证交叉验证。')
 if not main:main.append('当前数据缺少本专题的有效指标，请调整筛选。')
 missing=[s for s in focus if not n(a.get(s))]
 if missing:main.append('最新一期缺少 '+'、'.join(missing)+'，不将历史值当作当期。')
 return k,focus,main
def graphic(rows,focus):
 from PIL import Image,ImageDraw,ImageFont
 im=Image.new('RGB',(1250,500),'#f0f6f9');d=ImageDraw.Draw(im);font=lambda s:ImageFont.truetype(os.environ['WINDIR']+'/Fonts/msyh.ttc',s)
 for j,key in enumerate(focus):
  x=25+j*410;vs=[r.get(key) for r in rows];v=[t for t in vs if n(t)]
  d.text((x,27),key,font=font(27),fill='#11324b')
  if not v:d.text((x,130),'暂无数据',font=font(23),fill='#57687a');continue
  pct=key in ['毛利率','净利率','杜邦ROE']
  unit='%' if pct else '倍' if re.search('比率|倍数',key) else '亿元'
  d.text((x,75),unit,font=font(22),fill='#57687a')
  lo=min(v+[0]);hi=max(v+[0]);y=lambda a:385-247*(a-lo)/(hi-lo or 1)
  d.line((x,y(0),x+368,y(0)),fill='#9abaca',width=2)
  for i,r in enumerate(rows):
   cx=x+(i+.5)*368/len(rows);val=vs[i];w=110/len(rows)
   if n(val):
    d.rectangle((cx-w,min(y(val),y(0)),cx+w,max(y(val),y(0))),fill='#087e7c' if val>=0 else '#c56833')
    if len(rows)<=7:d.text((cx,y(val)-17 if val>=0 else y(val)+17),f'{val*(100 if pct else 1):.1f}',anchor='mm',fill='#11324b',font=font(18))
   if i%max(1,len(rows)//6)==0:d.text((cx,451),str(r['年度']),font=font(19),anchor='mm',fill='#315877')
 buf=io.BytesIO();im.save(buf,'PNG');buf.seek(0);return buf
def validate(path):
 from pptx_opc_validation import verify_internal_relationships
 import tempfile,zipfile
 from pathlib import Path
 with tempfile.TemporaryDirectory() as tmp,zipfile.ZipFile(path) as z:
  z.extractall(tmp)
  errors=verify_internal_relationships(Path(tmp))
  if errors:raise ValueError(str(errors[:2]))
