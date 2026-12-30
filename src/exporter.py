import topics
from pathlib import Path
import os,math,re,uuid,html,base64,io,json,datetime,threading
S=Path(__file__).parent/'skills'
def prompt():
 return '\n'.join((S/n/'SKILL.md').read_text('utf8').split('---')[-1] for n in ['three-statements','quality','audit'])
files={}
gate=threading.Lock()
R,P,C,L,M='营业收入','净利润','经营活动现金净流量','资产负债率','净利率'
def num(x):return type(x) in (float,int) and math.isfinite(x)
def unit(k):return '%' if re.search('^(资产负债率|净利率|毛利率)$|同比$|ROE$',k) else '次' if k=='总资产周转率' else '倍' if re.search('倍数|乘数|比率',k) else '亿元'
def fmt(k,x):return '—' if not num(x) else f'{x:.2%}' if unit(k)=='%' else f'{x:,.2f}'+unit(k)
def analyse(rows):
 if not isinstance(rows,list) or not 1<=len(rows)<=60 or any(len(r)>64 or not re.fullmatch(r'\d{4}',str(r['年度'])) for r in rows):raise ValueError()
 rows.sort(key=lambda r:int(r['年度']))
 if len({(r['公司'],r['期间类型']) for r in rows})!=1 or len({str(r['年度']) for r in rows})!=len(rows):raise ValueError()
 a=rows[-1]
 title=f"{a['公司']} · {a['期间类型']}  "+'–'.join(dict.fromkeys(str(r['年度']) for r in (rows[0],a)))
 if len(title)>64:raise ValueError()
 keys=list(dict.fromkeys(k for r in rows for k,v in r.items() if k not in ('公司','年度','期间类型') and num(v) and len(k)<40))
 if not keys:raise ValueError()
 notes=[];risks=[];ratios=[]
 for i,r in enumerate(rows):
  y=int(r['年度']);b=rows[i-1] if i and int(rows[i-1]['年度'])==y-1 else {}
  p,c=r.get(P),r.get(C)
  ratio=c/p if num(p) and p>0 and num(c) else None
  ratios.append(ratio)
  def flag(s):risks.append(str(y)+' 年  '+s)
  for detail in topics.audit(r,b):flag(detail)
  if ratio!=None and ratio<.8:
   repeat=b and ratios[-2]!=None and ratios[-2]<.8
   flag(('连续两期偏低，' if repeat else '')+f'净现比 {ratio:.2f} 倍低于 0.80。利润 {p:.2f} 亿元，经营现金 {c:.2f} 亿元。账期或备货可能影响回款。抽取期末大额销售，核对签收及期后流水，检查收入截止和应收款计价。')
  if num(r.get('流动比率')) and r['流动比率']<1:flag(f"流动比率 {r['流动比率']:.2f} 倍低于 1。可能有集中到期借款，逐笔比对一年内到期合同、函证和续贷资料，检查负债分类。")
  for k in [M,L,'毛利率']:
   if num(r.get(k)) and num(b.get(k)):
    d=(r[k]-b[k])*100
    if abs(d)>=5:
     flag(f'{k}同比变化 {d:+.2f} 个百分点，达到 5 个百分点筛查线。'+('可能由融资节奏变化引起。核对新增借款合同和期后付款，检查负债完整性。' if k==L else '可能由产品结构变化引起。抽查高毛利订单和跨期退货，核对成本结转与收入截止。'))
  if all(num(r.get(k)) for k in ['资产合计','负债合计',L]) and r['资产合计']>0:
   gap=r['负债合计']/r['资产合计']-r[L]
   if abs(gap)>.001:flag(f'负债除以资产与列报负债率差 {gap*100:+.2f} 个百分点，超过 0.1 个百分点。先复核合并范围及舍入，再核对期末总账和映射。')
 for k in [R,P,C,M,L]:
  if num(a.get(k)):
   s=k+'  '+fmt(k,a[k])
   if num(b.get(k)):
    old=b[k];s+=f'，上年同期 {fmt(k,old)}'
    if unit(k)=='%':s+=f'，变化 {(a[k]-old)*100:+.2f} 个百分点'
    elif old>0:s+=f'，同比 {a[k]/old-1:+.2%}'
    else:s+=f'，增减 {a[k]-old:+.2f} 亿元'
   notes.append(s)
 if ratio!=None:notes.append(f'经营现金净流量 ÷ 净利润为 {ratio:.2f} 倍，'+('经营现金流入净额覆盖当期利润。' if ratio>=1 else '现金转化不足一倍，建议复核应收款与存货变动。'))
 else:notes.append('净现比缺少数据或净利润非正，未计算。')
 if not b:notes.append('缺少相邻上年同期，未做同比比较。')
 risks.reverse()
 if not risks:risks.append('可计算项目未触发筛查线。未提供的字段未检查，仍需核实销售截止、回款和负债完整性。')
 risks.append('仅为课堂风险筛查，未取得账簿、合同及函证，不能据此判断错报或形成审计意见。')
 return title,keys,notes,risks
def handle(obj):
 if 'openFile' in obj:
  p=files.get(obj['openFile'])
  if not p or not p.is_file():return '文件已移动或会话已结束'
  os.startfile(p);return '已请求打开文件'
 if not gate.acquire(False):return '正在生成文件，请稍候'
 try:return generate(obj)
 finally:gate.release()
def generate(obj):
 rows=obj['rows'];title,keys,notes,risks=analyse(rows)
 query=str(obj.get('topic',''))[:400]
 scope,focus,summary=topics.report(rows,query,notes,risks)
 title+=' · '+scope
 notes=summary+notes
 if len(rows)<2:risks.insert(0,'仅有单期，未检查跨期变动。')
 if any(not num(r.get(s)) for r in rows for s in ['存货','应收账款','在建工程','资本开支']):risks.insert(0,'部分存货、应收、工程或资本开支缺失，相关期间未完整筛查。')
 ext=obj['export'];token=uuid.uuid4().hex
 years=[str(r['年度']) for r in rows]
 table=[['指标']+years]+[[k]+[fmt(k,r.get(k)) for r in rows] for k in keys]
 result=dict(title=title,notes=notes,risks=risks,table=table)
 if ext=='audit':return result
 if ext not in ('pptx','xlsx','docx','pdf','html','png'):raise ValueError()
 folder=Path.home()/'福耀智析导出';folder.mkdir(exist_ok=True)
 path=folder/(scope+'_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+token[:5]+'.'+ext)
 source='来源  Power BI 财务问答当前筛选 · 金额单位为亿元 · 横线表示缺数'
 sections=[('专题分析与最新表现',notes),('审计风险与核验建议',risks)]
 if ext=='xlsx':
  import xlsxwriter
  with xlsxwriter.Workbook(str(path),{'strings_to_formulas':False,'strings_to_urls':False}) as w:
   sh=w.add_worksheet('财务指标');sh.freeze_panes(2,1);sh.set_column(0,len(keys),22)
   h=w.add_format(dict(bg_color='#123652',font_color='white',bold=True))
   sh.merge_range(0,0,0,len(keys),title+'   '+source,h)
   sh.write_row(1,0,['年度']+[k+' ('+unit(k)+')' for k in keys],h)
   for j,k in enumerate(keys,1):
    form=w.add_format({'num_format':'0.00%' if unit(k)=='%' else '#,##0.00','bg_color':'#EFF6FA' if j%2 else '#FFFFFF'})
    for i,r in enumerate(rows,2):
     sh.write(i,0,years[i-2])
     if num(r.get(k)):sh.write_number(i,j,r[k],form)
   sh.autofilter(1,0,len(rows)+1,len(keys))
   t=w.add_worksheet('分析与核验');t.set_column(0,0,110);wrap=w.add_format({'text_wrap':True,'valign':'vcenter'})
   i=0
   for heading,items in sections:
    t.write(i,0,heading,h);i+=1
    for line in items:t.set_row(i,48);t.write(i,0,line,wrap);i+=1
   u=w.add_worksheet('现金转化');u.set_column(0,3,26);u.freeze_panes(1,1)
   u.write_row(0,0,['期间','经营现金净额（亿元）','净利润（亿元）','净现比（倍）'],h)
   fmt2=w.add_format({'num_format':'0.00'})
   for idx,r in enumerate(rows,1):
    u.write(idx,0,years[idx-1])
    for col,k in enumerate([C,P],1):
     if num(r.get(k)):u.write_number(idx,col,r[k],fmt2)
    if num(r.get(P)) and r[P]>0 and num(r.get(C)):
     m=idx+1;u.write_formula(idx,3,f'=IF(AND(ISNUMBER(B{m}),C{m}>0),B{m}/C{m},"")',fmt2,r[C]/r[P])
   u.conditional_format(1,3,len(rows),3,{'type':'data_bar','bar_color':'#118780'})
   chart=w.add_chart({'type':'column'})
   for k in [P,C] if P in keys and C in keys else keys[:1]:
    j=keys.index(k)+1;chart.add_series({'name':k+' ('+unit(k)+')','categories':['财务指标',2,0,len(rows)+1,0],'values':['财务指标',2,j,len(rows)+1,j]})
   sh.insert_chart(len(rows)+4,1,chart)
 elif ext=='png':
  from PIL import Image
  data=base64.b64decode(obj['png'].split(',')[1],validate=True)
  im=Image.open(io.BytesIO(data),formats=['PNG'])
  if im.width*im.height>6000000:raise ValueError()
  im.verify();path.write_bytes(data)
 elif ext=='html':
  esc=html.escape
  vals=[[r.get(k) if num(r.get(k)) else None for r in rows] for k in keys]
  s='<meta charset=utf-8><title>'+esc(title)+'</title><style>body{max-width:1100px;margin:4% auto;background:#f0f5f8;color:#153954;font:16px/1.75 Microsoft YaHei;padding:2%}section,table,select{background:white;border-radius:16px;padding:18px;border:none;width:100%;margin:12px 0}td{padding:6px;border-bottom:1px solid #eef2f4;text-align:right}td:first-child{text-align:left}b{display:inline-block;background:#148783;height:14px;margin:0 12px;border-radius:6px}</style><h1>'+esc(title)+'</h1>'+source+'<select id="metric">'+''.join('<option>'+esc(k)+'</option>' for k in keys)+'</select><section id="graph"></section><div style="overflow:auto"><table id="grid">'+''.join('<tr>'+''.join('<td>'+esc(c)+'</td>' for c in line)+'</tr>' for line in table)+'</table></div>'
  for heading,items in sections:s+='<h2>'+heading+'</h2><section>'+'<br>'.join(map(esc,items))+'</section>'
  s=s.replace('<select id=', '<section><strong>'+esc(notes[0])+'</strong><br><img style="width:100%" src="data:image/png;base64,'+base64.b64encode(topics.graphic(rows,focus).getvalue()).decode()+'"></section><select id=')
  path.write_text(s+'''<script>const data='''+json.dumps(vals)+''';metric.onchange=()=>{graph.replaceChildren();let j=metric.selectedIndex,v=data[j],m=Math.max(...v.map(Math.abs))||1;v.forEach((x,i)=>{let p=document.createElement("div"),b=document.createElement("b");b.style.width=60*Math.abs(x)/m+"%";if(x<0)b.style.background="#b4342c";p.append(grid.rows[0].cells[i+1].textContent,b,grid.rows[j+1].cells[i+1].textContent);graph.append(p)})};metric.onchange()</script>''','utf8')
 elif ext=='docx':
  from docx import Document
  from docx.oxml.ns import qn
  d=Document();style=d.styles['Normal'];style.font.name='Microsoft YaHei';style.element.rPr.rFonts.set(qn('w:eastAsia'),'微软雅黑')
  d.add_heading(title,0);d.add_paragraph(source)
  d.sections[0].footer.paragraphs[0].text='福耀智析    /    课堂研究    ·    非鉴证报告'
  from docx.shared import Inches
  d.add_picture(topics.graphic(rows,focus),width=Inches(6))
  d.add_paragraph('目录    01 专题分析与最新表现    /    02 审计风险与核验建议    /    03 关键指标')
  for heading,items in sections:
   if heading.startswith('审计'):d.add_page_break()
   d.add_heading(heading,1)
   for line in items:d.add_paragraph(line)
  d.add_heading('关键指标',1)
  t=d.add_table(rows=0,cols=4);t.style='Light Shading Accent 1'
  for rec in [['年度',R,P,C]]+[[y]+[fmt(k,r.get(k)) for k in [R,P,C]] for y,r in zip(years,rows)]:
   for cell,value in zip(t.add_row().cells,rec):cell.text=value
  d.save(path)
 elif ext=='pdf':
  from reportlab.pdfgen.canvas import Canvas
  from reportlab.pdfbase import pdfmetrics
  from reportlab.pdfbase.ttfonts import TTFont
  pdfmetrics.registerFont(TTFont('yahei',os.environ['WINDIR']+'/Fonts/msyh.ttc'))
  pdf=Canvas(str(path),pagesize=(595,842));pdf.setTitle(title);y=790
  def line(s,size=11):
   nonlocal y
   while s:
    if y<60:footer();pdf.showPage();y=790
    i=len(s)
    while i>1 and pdfmetrics.stringWidth(s[:i],'yahei',size)>488:i-=1
    pdf.setFillColor('#10324B' if size!=15 else '#087773');pdf.setFont('yahei',size);pdf.drawString(50,y,s[:i]);s=s[i:];y-=size+10
   y-=5
  from reportlab.lib.utils import ImageReader
  def footer():
   pdf.setFont('yahei',9);pdf.drawString(50,28,'福耀智析    /    课堂研究    ·    非鉴证报告');pdf.drawRightString(540,28,str(pdf.getPageNumber()))
  line(title,20);line(source,10)
  pdf.drawImage(ImageReader(topics.graphic(rows,focus)),50,y-184,width=488,height=195);y-=218
  for heading,items in sections+[('关键指标  /  营业收入 · 净利润 · 经营现金净流量',[yr+'     '+'     '.join(fmt(k,r.get(k)) for k in [R,P,C]) for yr,r in zip(years,rows)])]:
   if y<115:footer();pdf.showPage();y=790
   line(heading,15)
   for item in items:line(item)
  footer();pdf.save()
 else:deck(path,title,source,years,keys,rows,notes,risks,focus)
 files[token]=path
 return dict(result,id=token,path=str(path))
def deck(path,title,source,years,keys,rows,notes,risks,focus):
 from pptx import Presentation
 from pptx.util import Inches as I,Pt
 from pptx.dml.color import RGBColor
 from pptx.enum.chart import XL_CHART_TYPE
 from pptx.chart.data import CategoryChartData
 spec=(S/'ppt-master/design_spec.md').read_text('utf8')
 colors=dict(re.findall(r'\| ([^|]+?) \| #([A-Fa-f0-9]{6})',spec))
 rgb=lambda name:RGBColor.from_string(colors[name])
 d=Presentation();d.slide_width=I(13.333);d.slide_height=I(7.5)
 def box(x,y,w,h,s,size=18,color='Ink',bg=None):
  a=sl.shapes.add_textbox(I(x),I(y),I(w),I(h))
  if bg:a.fill.solid();a.fill.fore_color.rgb=rgb(bg)
  t=a.text_frame;t.word_wrap=True;t.auto_size=None;t.text=s
  for p in t.paragraphs:p.font.name='Microsoft YaHei';p.font.size=Pt(size);p.font.bold=size>=24;p.font.color.rgb=rgb(color)
 def page(name):
  nonlocal sl
  sl=d.slides.add_slide(d.slide_layouts[6])
  box(.55,.22,11,.45,title,14,'Focus');box(11.95,.22,1,.45,'%02d'%len(d.slides),15)
  box(.55,.83,12.2,.8,name,29);box(.55,6.93,12.2,.4,source,11)
 sl=None
 page('财务专题简报')
 box(.65,2.0,12,2.15,notes[0],26,'Field','Ink')
 box(.65,4.62,12,1.1,'  /  '.join(focus),22,'Focus')
 page('关键发现与经营表现')
 for j,s in enumerate(notes[:6]):box(.6+6.15*(j%2),1.92+1.55*(j//2),5.91,1.32,s,17,'Ink','Surface')
 groups=[focus,[R],[P,C],[L,M]]
 for group in groups:
  fields=[k for k in group if k in keys]
  if not fields:continue
  page(' · '.join(fields)+'（'+unit(fields[0])+'）')
  data=CategoryChartData();data.categories=years
  for k in fields:data.add_series(k,[r.get(k) for r in rows],number_format='0.0%' if unit(k)=='%' else '#,##0.0')
  chart=sl.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED,I(.7),I(1.9),I(11.8),I(4.7),data).chart
  for uid in chart._chartSpace.xpath('.//c:axId | .//c:crossAx'):
   uid.set('val',str(int(uid.get('val'))%4294967296))
  chart.has_legend=len(fields)>1
  if unit(fields[0])=='%':chart.value_axis.tick_labels.number_format='0%'
  for series,col in zip(chart.series,['Focus','Ink','On plan']):
   fill=series.format.fill;fill.solid();fill.fore_color.rgb=rgb(col)
 for start in range(0,len(risks),3):
  page('审计风险筛查与核验建议')
  for j,s in enumerate(risks[start:start+3]):
   box(.6,1.95+1.56*j,1,1.39,'%02d'%(start+j+1),23,'Focus')
   box(1.62,1.95+1.56*j,11,1.39,s,15,'Ink','Surface')
 d._element.sldSz.set('type','screen16x9')
 d.save(path)
 topics.validate(path)
