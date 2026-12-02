"""Editable 16:9 slides, matched previews, and Chinese presenter notes."""
from pathlib import Path
import json, textwrap, io, math
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageColor
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN
import fitz, qrcode
from .visual_style import MODEL_ORDER, MODEL_NAMES, SHORT_NAMES, MODEL_COLORS, INK, MUTED, GROUP_LABELS

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/presentation'
W,H,SCALE=13.333333,7.5,120
ACCENT='#0072B2'; PALE='#eef4f8'; GREEN='#009E73'; AMBER='#E69F00'
AUTHORS=[('Siyuan Ma','siyuan.ma@link.cuhk.edu.hk'),('Yiru Wang','yrwang25@cse.cuhk.edu.hk'),('Yaohui Han','yhhan25@cse.cuhk.edu.hk')]
DASH='https://huggingfriends-species-vision-bench-demo.static.hf.space/index.html'
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def rgb(value):return RGBColor(*ImageColor.getrgb(value))
def px(value):return int(round(value*SCALE))


class Deck:
    def __init__(self):
        self.prs=Presentation();self.prs.slide_width=Inches(W);self.prs.slide_height=Inches(H)
        self.prs.core_properties.title='Cross-Taxon Species Identification'
        self.prs.core_properties.author='; '.join(a[0] for a in AUTHORS)
        self.prs.core_properties.subject='iNaturalist 2017 benchmark: question formats and taxonomic ranks'
        self.prs.core_properties.keywords='biology; VLM; iNaturalist; BioCLIP; evaluation'
        self.images=[];self.notes=[];self.titles=[]

    def new(self,title,kicker,notes,seconds=45,backup=False):
        self.slide=self.prs.slides.add_slide(self.prs.slide_layouts[6])
        self.img=Image.new('RGB',(px(W),px(H)),'white');self.draw=ImageDraw.Draw(self.img)
        self.rect(.45,.35,.08,.7,ACCENT)
        self.text(.68,.35,12,.28,kicker.upper(),13,True,MUTED)
        self.text(.68,.83,12,.92,title,30,True)
        n=len(self.prs.slides)
        self.text(.68,7.11,11.8,.22,'Cross-Taxon Species Identification  |  iNaturalist 2017  |  frozen v1.0',10,color=MUTED)
        self.text(12.1,7.08,.6,.28,str(n),12,True,MUTED,align='right')
        self.slide.notes_slide.notes_text_frame.text=notes
        self.notes.append({'slide':n,'title':title,'seconds':seconds,'backup':backup,'notes_zh':notes})
        self.titles.append(title)

    def rect(self,x,y,w,h,color=PALE,edge=None):
        p=self.slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,Inches(x),Inches(y),Inches(w),Inches(h))
        p.fill.solid();p.fill.fore_color.rgb=rgb(color)
        p.line.fill.background() if edge is None else None
        if edge:p.line.color.rgb=rgb(edge)
        try:p.adjustments[0]=.08
        except (IndexError,AttributeError):pass
        self.draw.rounded_rectangle((px(x),px(y),px(x+w),px(y+h)),radius=px(.08),fill=color,outline=edge)
        return p

    def line(self,x1,y1,x2,y2,color=MUTED,width=2):
        s=self.slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,Inches(x1),Inches(y1),Inches(x2),Inches(y2))
        s.line.color.rgb=rgb(color);s.line.width=Pt(width)
        self.draw.line((px(x1),px(y1),px(x2),px(y2)),fill=color,width=max(1,int(width*SCALE/72)))

    def text(self,x,y,w,h,value,size=22,bold=False,color=INK,align='left',link=None):
        tb=self.slide.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h));tf=tb.text_frame
        tf.clear();tf.word_wrap=True;tf.margin_left=tf.margin_right=0;tf.margin_top=tf.margin_bottom=0
        alignment={'left':PP_ALIGN.LEFT,'center':PP_ALIGN.CENTER,'right':PP_ALIGN.RIGHT}[align]
        for i,line in enumerate(str(value).split('\n')):
            p=tf.paragraphs[0] if i==0 else tf.add_paragraph();p.alignment=alignment;p.space_after=Pt(5);p.line_spacing=1.12
            run=p.add_run();run.text=line;run.font.name='DejaVu Sans';run.font.size=Pt(size);run.font.bold=bold;run.font.color.rgb=rgb(color)
            if link:run.hyperlink.address=link
        font=ImageFont.truetype(BOLD if bold else FONT,max(1,int(size*SCALE/72)))
        yy=px(y);max_width=px(w);line_height=int(size*SCALE/72*1.26)
        for raw in str(value).split('\n'):
            words=raw.split();lines=[];current=''
            for word in words:
                trial=(current+' '+word).strip()
                if current and self.draw.textlength(trial,font=font)>max_width:lines.append(current);current=word
                else:current=trial
            lines.append(current)
            for line in lines:
                xx=px(x)
                if align=='center':xx+=int((max_width-self.draw.textlength(line,font=font))/2)
                elif align=='right':xx+=int(max_width-self.draw.textlength(line,font=font))
                self.draw.text((xx,yy),line,font=font,fill=color);yy+=line_height
        return tb

    def image(self,path,x,y,w,h,crop=False):
        with Image.open(path) as source:
            source=source.convert('RGB')
            if crop and Path(path).name=='insect.png':
                image_width,image_height=source.size
                source=source.crop((int(image_width*.3),int(image_height*.23),int(image_width*.7),int(image_height*.63)))
            if crop:pic=ImageOps.fit(source,(px(w),px(h)),method=Image.Resampling.LANCZOS)
            else:
                pic=ImageOps.contain(source,(px(w),px(h)),method=Image.Resampling.LANCZOS)
                x+=(w-pic.width/SCALE)/2;y+=(h-pic.height/SCALE)/2;w=pic.width/SCALE;h=pic.height/SCALE
        self.img.paste(pic,(px(x),px(y)));buf=io.BytesIO();pic.save(buf,format='PNG');buf.seek(0)
        self.slide.shapes.add_picture(buf,Inches(x),Inches(y),width=Inches(w),height=Inches(h))

    def photo(self,key,x,y,w,h):self.image(ROOT/'assets/illustrations'/(key+'.png'),x,y,w,h,True)

    def bullets(self,items,x=.8,y=2.1,w=11.6,size=23,step=.86):
        for i,item in enumerate(items):
            self.rect(x,y+i*step+.12,.08,.08,ACCENT)
            self.text(x+.26,y+i*step,w-.26,step-.05,item,size)

    def finish(self):
        self.images.append(self.img);n=len(self.images)
        self.img.save(OUT/'previews'/f'slide-{n:02d}.png')

    def save(self):
        self.prs.save(OUT/'cross-taxon-species-presentation.pptx')
        doc=fitz.open()
        for image in self.images:
            buf=io.BytesIO();image.save(buf,format='PNG');page=doc.new_page(width=W*72,height=H*72);page.insert_image(page.rect,stream=buf.getvalue())
        doc.save(OUT/'presentation-preview.pdf',deflate=True)
        (OUT/'slide-manifest.json').write_text(json.dumps(self.notes,ensure_ascii=False,indent=2)+'\n')
        lines=['# Presentation speaker notes','',f"Main talk: {sum(n['seconds'] for n in self.notes if not n['backup'])/60:.1f} minutes; backup slides excluded.",'','The PPTX contains the same Chinese notes in PowerPoint speaker view.','']
        for n in self.notes:lines += [f"## {n['slide']}. {n['title']}",'',f"Suggested time: {n['seconds']}s"+(' — backup' if n['backup'] else ''),'',n['notes_zh'],'']
        (OUT/'speaker-notes.md').write_text('\n'.join(lines))
        thumb_w,thumb_h=480,270;sheet=Image.new('RGB',(thumb_w*4,thumb_h*4),'#e5ebf0')
        for i,pic in enumerate(self.images):sheet.paste(pic.resize((thumb_w,thumb_h),Image.Resampling.LANCZOS),((i%4)*thumb_w,(i//4)*thumb_h))
        sheet.save(OUT/'slide-overview.png')
        print('Presentation generated:',len(self.images),'editable slides, PDF preview and Chinese speaker notes')


def table(deck,headers,rows,y=2.05,footer='',widths=None):
    widths=widths or [3.3]+[2.1]*(len(headers)-1);left=.7;row_h=.48
    deck.rect(left,y,sum(widths),row_h,INK)
    pos=left
    for label,width in zip(headers,widths):deck.text(pos+.12,y+.08,width-.2,.33,label,16,True,'white');pos+=width
    for i,row in enumerate(rows):
        yy=y+row_h*(i+1);deck.rect(left,yy,sum(widths),row_h,'#f1f5f8' if i%2==0 else 'white');pos=left
        for j,(label,width) in enumerate(zip(row,widths)):
            deck.text(pos+.12,yy+.09,width-.2,.31,label,16,j==0);pos+=width
    if footer:deck.text(left,y+row_h*(len(rows)+1)+.25,11.7,.65,footer,14,color=MUTED)


def main():
    OUT.mkdir(parents=True,exist_ok=True);(OUT/'previews').mkdir(exist_ok=True)
    metrics=json.loads((ROOT/'results/metrics.json').read_text());paired=json.loads((ROOT/'results/paired_comparisons.json').read_text())['comparisons'];rows=metrics['records'];deck=Deck()
    deck.new('Cross-Taxon Species Identification','BioCLIP baseline · five VLMs under test',
             '这次项目评估现成视觉语言模型如何识别自然生物图片中的物种。我们固定了300张iNaturalist验证集照片，比较填空、选择题和不同分类层级。五个通用模型加BioCLIP参考，总共完成9600道题。今天重点讲任务设计和三个结果：候选信息、分类粒度、以及评分接口的影响。',25)
    deck.text(.8,2.08,7.3,1.1,'VLMs measured against a fixed\nBioCLIP species-identification baseline',27,True)
    for i,(name,email) in enumerate(AUTHORS):deck.text(.83,3.62+i*.65,7,.5,name+(' *' if i==0 else '')+'  |  '+email,17,bold=i==0)
    deck.text(.85,5.72,7.4,.27,'* Corresponding author: Siyuan Ma',12,color=MUTED)
    deck.photo('bird',9.2,2,3.25,3.4);deck.text(9.2,5.55,3.25,.4,'Licensed task illustration',12,color=MUTED)
    deck.rect(.83,6.05,7.2,.57,PALE);deck.text(1,6.17,6.9,.31,'300 photos · 60 species · 10 groups',20,True);deck.finish()

    deck.new('How close do VLMs come to a specialist baseline?','Research question',
             '看到这张图，大多数人能够判断是鸟，甚至像麻雀。但是任务要求更具体的物种学名。我们的主要问题是：同图、同候选四选一，通用VLM能否达到BioCLIP这个现成生物视觉基线的水平？题型和粒度用于解释比较。如果只要求属、科或目，结果又会怎样？图片是有许可的示意照片，并非被测原图；右侧候选集合来自固定题目设计，答案示范用来说明评分。',45)
    deck.photo('bird',.8,2,4.05,4.35)
    deck.rect(5.35,2,7.1,1.75,PALE);deck.text(5.6,2.22,6.5,.5,'Free-name question',24,True);deck.text(5.6,2.79,6.5,.4,'“What species is this?”',21);deck.text(5.6,3.27,6.5,.4,'Expected: Zonotrichia capensis',21,color=ACCENT)
    deck.text(5.6,4.07,6.5,.45,'Four-choice question',23,True)
    for i,name in enumerate(['A  Zonotrichia leucophrys','B  Zonotrichia capensis','C  Zonotrichia querula','D  Zonotrichia albicollis']):
        y=4.7+i*.42
        if i==1:deck.rect(5.47,y-.02,6.8,.41,'#e5f3ed')
        deck.text(5.6,y,6.3,.4,name,20,i==1,GREEN if i==1 else INK)
    deck.text(.8,6.65,11.7,.3,'Illustrative photo; expected answers explain the task and were not supplied to evaluated models.',12,color=MUTED);deck.finish()

    deck.new('A frozen, balanced 300-photo subset','Data composition',
             '主数据来自iNaturalist 2017官方验证集。十个类群各选六个物种，每个物种五张照片，所以每类群30张，总共60物种、300图。物种按预先规则选择，照片用固定种子抽样，并尽量保证同一物种来自不同署名摄影者。这是小规模便利样本，并不代表完整iNaturalist分布。',50)
    deck.text(.8,2.08,11.7,.7,'10 groups × 6 species × 5 photographs = 300',29,True)
    for i,(key,label) in enumerate(zip(['bird','mammal','insect','amphibian','plant','fungus'],['Bird','Mammal','Insect','Amphibian','Plant','Fungus'])):
        x=.8+(i%3)*1.66;y=3.05+(i//3)*1.65
        deck.photo(key,x,y,1.45,1.22);deck.text(x,y+1.28,1.45,.25,label,13,True,align='center')
    donut=Image.new('RGB',(640,640),'white');dd=ImageDraw.Draw(donut)
    colours=['#508a57','#e8ae42','#5d88c0','#689486','#a98467','#aa79b0','#76b46f','#d9907c','#a687a8','#68abbc']
    for i,colour in enumerate(colours):dd.pieslice((18,18,622,622),i*36-90,(i+1)*36-90,fill=colour,outline='white',width=5)
    dd.ellipse((155,155,485,485),fill='white');font=ImageFont.truetype(BOLD,82);dd.text((320,279),'300',font=font,fill=INK,anchor='mm');dd.text((320,365),'photos',font=ImageFont.truetype(FONT,38),fill=MUTED,anchor='mm')
    donut.save(OUT/'dataset-donut.png');deck.image(OUT/'dataset-donut.png',6.15,3.1,2.55,2.55)
    for i,(label,colour) in enumerate(zip(GROUP_LABELS,colours)):
        x=8.85+(i//5)*1.85;y=3.14+(i%5)*.49;deck.rect(x,y+.1,.12,.12,colour);deck.text(x+.21,y,1.8,.44,label+' 30',15)
    deck.text(6.23,5.95,6.1,.4,'30 photos per group; fixed IDs and seed',18,True)
    deck.text(.8,6.65,11.7,.3,'Overview photographs are Commons illustrations; original benchmark photos are kept separately.',12,color=MUTED);deck.finish()

    deck.new('BioCLIP is our principal fixed baseline','Baseline before VLM comparison',
             '先介绍我们的主要baseline。BioCLIP是现成的生物图像与文本编码器。固定预训练权重，不做额外训练。图片和候选学名分别编码后，用余弦相似度排名，输出最高分对应的字母。主要比较选四选一，因为每个模型看到相同照片和候选，使用同一评分。它用224像素默认预处理，VLM用800像素图，这个差异会披露。',55)
    deck.rect(.8,2.08,11.65,.82,'#edf5f0');deck.text(1.05,2.3,11.1,.46,'Existing biological encoder · fixed weights · no task-specific training',24,True,GREEN)
    for x,title,detail in [(0.9,'Image encoder','One organism photo'),(4.0,'Text encoder','Four candidate names'),(7.1,'Cosine scores','Rank image–text similarity'),(10.0,'Prediction','Return the top letter')]:
        deck.rect(x,3.25,2.5,2.0,PALE);deck.text(x+.2,3.48,2.1,.75,title,23,True);deck.text(x+.2,4.38,2.1,.62,detail,17)
    for x in [3.43,6.54,9.65]:deck.line(x,4.15,x+.42,4.15,GREEN,2)
    deck.text(.95,5.69,11.4,.63,'Primary benchmark: the same 300 photos, four candidates, and label-based scoring',22,True)
    deck.text(.95,6.53,11.4,.3,'BioCLIP: standard 224px crop. VLMs: full 800px RGB input. Compare tested interfaces.',13,color=MUTED);deck.finish()

    deck.new('Five VLMs are the systems under evaluation','VLMs under test · BioCLIP reference arm',
             '被测的五个通用端点是GPT-6.1-Sol、GPT-5.6-Sol、DeepSeek-V4.1-Flash、GLM-5.4和Seed-2.1-Pro。我们使用TRAEX目录路由，不能把这些名字当作完全不可变的公开权重版本。BioCLIP作为现成、固定权重的非生成式对照。VLM看到完整800像素图，BioCLIP用标准224像素裁切，所以比较的是整个接口。',55)
    deck.rect(.8,2.1,6.8,3.9,PALE);deck.rect(7.95,2.1,4.5,3.9,'#edf5f0')
    deck.text(1.03,2.34,6.3,.5,'VLMs under test',24,True)
    for i,m in enumerate(MODEL_ORDER[:-1]):deck.text(1.08,3.02+i*.48,5.9,.4,MODEL_NAMES[m],19,True,MODEL_COLORS[m])
    deck.text(8.18,2.34,4.0,.5,'BioCLIP baseline',24,True);deck.text(8.18,3.13,4.0,1.6,'Fixed pretrained weights\nNo task-specific training\nImage–text cosine matching',19)
    deck.text(.9,6.3,11.4,.55,'Shared VLM settings: RGB 800px · low reasoning · 2,048 requested output tokens · two workers',17,color=MUTED);deck.finish()

    deck.new('Primary result: VLMs measured against BioCLIP','Four-choice species identification · n = 300',
             '主要结果先和BioCLIP比较。BioCLIP为269/300，即89.7%；Seed为265/300，即88.3%。实际差距是4/300，即1.3个百分点，不是用四舍五入百分数相减的1.4。Seed的配对区间跨零，因此我们说观测结果接近，不说已超过或者显著低于基线。其他VLM的观测分数也更低。',50)
    base=json.loads((ROOT/'results/baseline_comparisons.json').read_text())
    data=[['BioCLIP BASELINE',str(base['baseline_correct'])+'/300',f"{100*base['baseline_accuracy']:.1f}%",'reference']]
    for model in MODEL_ORDER[:-1]:
        v=base['comparisons'][model];data.append([SHORT_NAMES[model],str(v['correct'])+'/300',f"{100*v['accuracy']:.1f}%",f"{100*v['vlm_minus_baseline']:+.1f} pp"])
    table(deck,['System','Correct','Accuracy','VLM minus BioCLIP'],data,widths=[3.4,2.35,2.35,3.55],footer='Same photographs, candidate names and scoring. Differences use counts before rounding.')
    deck.rect(.87,6.32,11.6,.48,'#edf5f0');deck.text(1.05,6.39,11.15,.33,'Seed: −1.3 pp; paired 95% interval [−7.3, +4.0] spans zero.',18,True,GREEN);deck.finish()

    deck.new('Supporting analyses explain the primary comparison','Supporting task variants',
             '主实验把每张图分别做成填空、二选一、四选一和八选一，300乘4是1200道题。候选集合嵌套，二选一候选包含在四选一中，四选一包含在八选一中。附加实验另取按类群平衡的100张图，对物种、属、科、目分别四选一，是400道题。每道题独立调用，不向模型透露其他答案。',55)
    deck.rect(.8,2.1,5.65,3.7,PALE);deck.rect(6.8,2.1,5.65,3.7,'#edf5f0')
    deck.text(1.05,2.36,5.1,.6,'Matched response formats',26,True);deck.text(1.05,3.2,5.1,1.45,'Primary: four choices\nSupport: free / 2 / 8 choices',25)
    deck.text(1.05,5.01,5.1,.55,'300 × 4 = 1,200 tasks',24,True,ACCENT)
    deck.text(7.05,2.36,5.1,.6,'Taxonomic specificity',26,True);deck.text(7.05,3.2,5.1,1.5,'Species · genus · family · order\nFour choices at every rank',22)
    deck.text(7.05,5.01,5.1,.55,'100 × 4 = 400 tasks',24,True,GREEN)
    deck.text(.9,6.2,11.4,.62,'Same photographs within comparisons; independent model calls; nested and balanced options.',20);deck.finish()

    deck.new('Supporting result: response-format sensitivity','Supporting analysis · not baseline improvement',
             '这张表解释不同题型带来的变化，不是VLM相对BioCLIP的提升。BioCLIP依旧是物种选择任务的基线。通用模型填空准确率从43.0%到67.7%，四选一从76.7%到88.3%。GPT-6.1从50.3%提高到82.3%，DeepSeek从43%到78%。Seed在通用模型中各题型的观测分数最高。BioCLIP四选一达到89.7%。注意它的自由命名是从固定名称池检索，和VLM完全自由生成不是同一个答案空间。',65)
    data=[]
    for model in MODEL_ORDER:data.append([SHORT_NAMES[model]+(' (baseline)' if model=='bioclip' else '')]+[f"{metrics['metrics'][model]['main/species/'+k]['accuracy']*100:.1f}%" for k in ['free','mc2','mc4','mc8']])
    table(deck,['System','Free name','2 choices','4 choices','8 choices'],data,footer='n = 300 per condition. BioCLIP free naming uses a fixed label pool; choice candidates are shared.',widths=[3.3,2.1,2.1,2.1,2.1])
    deck.text(.85,6.42,11.6,.4,'Random guessing: 50% / 25% / 12.5% for 2 / 4 / 8 choices',18,True,ACCENT);deck.finish()

    deck.new('Overall scores hide group-specific behavior','Supporting analysis · group-specific baseline comparison',
             '同样四选一条件下，不同类群表现差异很大。GPT-6.1在这30张鸟类照片上100%，两栖类56.7%；Seed的鸟类90%，两栖类83.3%。不能因此断言鸟类普遍容易，因为每组只有六个物种，抽样规则也不是全库随机。图更适合用来展示这个样本中的模型差异。',50)
    deck.image(ROOT/'results/figures/clades.png',.75,2.0,11.85,3.45)
    deck.rect(.85,5.68,11.7,.84,PALE);deck.text(1.05,5.87,11.25,.56,'GPT-6.1: birds 100.0%, amphibians 56.7%  |  Seed: 90.0% and 83.3%',20,True)
    deck.text(.9,6.66,11.45,.25,'Each cell: 30 photographs, six selected species. Descriptive sample results, not universal difficulty.',12,color=MUTED);deck.finish()

    deck.new('Auxiliary analysis: taxonomic specificity','Auxiliary · direct BioCLIP rank-name queries',
             '分类粒度实验固定四选一，只改目标层级。所有通用模型的目级分数比物种级高7到16个点。BioCLIP却在物种90%、属81%、科67%、目76%。它直接把图片与该层级名称的文字向量比较，这些是直接层级名称查询的辅助结果，不能当成主要层级识别baseline；我们没有另做物种预测后的taxonomy projection。结果反映所测接口，不能单凭它断言编码器丢失了粗粒度生物信息。',60)
    data=[]
    for model in MODEL_ORDER:data.append([SHORT_NAMES[model]+(' (aux query)' if model=='bioclip' else '')]+[f"{metrics['metrics'][model]['taxonomy/'+k+'/mc4']['accuracy']*100:.1f}%" for k in ['species','genus','family','order']])
    table(deck,['System','Species','Genus','Family','Order'],data,footer='n = 100 matched photographs, four choices at every rank. Candidate semantics change with rank.',widths=[3.3,2.1,2.1,2.1,2.1])
    deck.text(.9,6.42,11.4,.4,'BioCLIP row: auxiliary direct-text queries, not a calibrated hierarchical baseline.',18,True,GREEN);deck.finish()

    deck.new('A wrong species name and an invalid format are different errors','Error analysis',
             '这里展示真实保留的错误回答。Viola ocellata被答成Viola tricolor，属是一样的，但物种不同，所以物种级记错。另一个因素是指令遵循：GLM有115道选择题输出不符合单字母规则，经常在字母后加物种名。我们按冻结规则计分，原文保留。这解释了为什么需要把识别、命名和格式行为拆开看。',55)
    wrong=next(r for r in rows if r['case_id']=='IMG-0011' and r['model_key']=='gpt61sol' and r['kind']=='free')
    bad=next(r for r in rows if r['kind']!='free' and not r['scores']['format_valid'])
    deck.rect(.8,2.1,5.65,3.9,PALE);deck.text(1.03,2.35,5.1,.6,'Species disagreement',24,True)
    deck.text(1.03,3.25,5.1,1.2,'Reference: '+wrong['answer_name']+'\nRaw reply: '+wrong['text'],22)
    deck.text(1.03,5.05,5.1,.6,'Same genus; species-level error',20,True,ACCENT)
    deck.rect(6.8,2.1,5.65,3.9,'#fff6e7');deck.text(7.03,2.35,5.1,.6,'Answer-format violation',24,True)
    deck.text(7.03,3.22,5.1,1.4,'GLM raw reply:\n'+bad['text'][:85],20)
    deck.text(7.03,5.05,5.1,.6,'115 choice replies violate the letter-only rule',18,True,'#8b5d17')
    deck.text(.9,6.45,11.4,.45,'Strict labels and parsing are fixed; wrong answers are retained and not rerolled.',16,color=MUTED);deck.finish()

    deck.new('Interpretation and remaining limitations','Interpretation and limitations',
             '全部9600道题都得到了响应，所以API成功返回并不等于物种识别正确。结论只限于这个公开照片样本。无法排除预训练见过图片；每类群只有六个物种。官方社区标签可能使用单张图片之外的上下文，我们没有声称完成额外专家可回答性审查。不同模型的预处理、名字空间，以及不同层级候选语义也影响比较。',60)
    deck.rect(.82,2.04,11.7,.78,'#edf5f0');deck.text(1.02,2.25,11.2,.47,'9,600 delivered answers ≠ 9,600 correct answers',26,True,GREEN)
    deck.bullets(['Public photos: pretraining overlap cannot be excluded.','Convenience subset: six species per group, five photos per species.','Official labels may use context absent from one photograph.','Preprocessing, candidate semantics and parsing affect the tested interface.'],y=3.23,size=22,step=.72)
    deck.finish()

    deck.new('BioCLIP anchors the benchmark interpretation','Conclusion',
             '总结先回到baseline主线。BioCLIP是主要参考，Seed的观测值接近它但不能说超越；题型、粒度和类群是帮助解释这个比较的变量。第一，命名和候选选择是不同的任务，候选信息会带来很大的分数变化。第二，分类目标变粗时成绩一般提高，但接口和候选语义同样重要。第三，现成的专门视觉模型是必要对照，单独给一个LLM总分很难解释结果。我们的贡献是一个固定、可复现、可审计的评估协议，以及完整的模型输出。',50)
    for i,(number,title,body) in enumerate([('01','The specialist is the main baseline','BioCLIP: 89.7% with the shared four-choice species task.'),('02','The best observed VLM approaches it','Seed: 88.3%; the paired difference interval spans zero.'),('03','Supporting variables explain the comparison','Formats, groups, ranks and parsing change the tested interface.')]):
        yy=2.15+i*1.25;deck.rect(.85,yy,11.6,1.03,PALE);deck.text(1.05,yy+.19,.8,.6,number,29,True,ACCENT);deck.text(2.05,yy+.15,10.0,.45,title,24,True);deck.text(2.05,yy+.62,10.0,.32,body,17)
    deck.finish()

    deck.new('Explore the cases and reproduce the results','Demo and release',
             '演示页可以切换模型、题型和分类层级，查看逐题原始回答和标准标签。代码、冻结题目、输出与评分数据已经公开。原始图片受到再分发条款限制，因此网页使用本地加载；介绍图中的照片则是许可明确的示意照片。二维码指向公开结果页，可以现场打开。',45)
    qr=qrcode.make(DASH);qr.save(OUT/'dashboard-qr.png');deck.image(OUT/'dashboard-qr.png',9.2,2.25,3.05,3.05)
    links=[('Live dashboard',DASH),('Code and paper source','https://github.com/SiYuanJasperMa/cross-taxon-species-bench'),('Frozen questions and model outputs','https://huggingface.co/datasets/HuggingFriends/inat2017-cross-taxon-300'),('Public paper PDF','https://huggingfriends-species-vision-bench-demo.static.hf.space/species-report.pdf')]
    for i,(label,url) in enumerate(links):deck.text(.95,2.25+i*.91,7.6,.52,label,24,True,ACCENT,link=url)
    deck.text(.95,6.1,11.3,.6,'Code, labels, prompts, replies, input hashes and scoring rules are archived.',20,True);deck.finish()

    deck.new('Construction details for questions and uncertainty','Backup · reproducibility',
             '这页备用。候选嵌套，二选一两个正确位置各150次；四选一各75次；八选一各37或38次。分类粒度子集每类群10张，覆盖所有选定物种。置信区间在类群内按物种聚类重采样2000次，保留同物种照片相关性。只答属在物种级不算正确；未解析回答原文保留。',45,True)
    deck.bullets(['Nested candidates: C₂ ⊂ C₄ ⊂ C₈; the reference species is always included.','Balanced answer positions: 150 / 75 / 37–38 per position.','Rank subset: 10 photographs per group, 100 photographs total.','2,000 bootstrap replicates resample species clusters within groups.','A genus-only answer fails the species criterion; unresolved replies remain archived.'],size=21,step=.76)
    deck.finish()

    deck.new('References and photographic attribution','Backup · source credits',
             '参考文献包括iNaturalist数据集、BioCLIP和RealBirdID。照片来源、作者与许可均保留在公开仓库中，摄影图只是任务示意，不进入300张正式测试集或分母。包含这些照片的注释图使用CC BY-SA 4.0。',30,True)
    deck.text(.8,1.94,11.6,.75,'Van Horn et al., CVPR 2018  ·  Stevens et al., CVPR 2024  ·  Lawrence et al., arXiv 2026',16,True)
    credits=json.loads((ROOT/'assets/illustrations/credits.json').read_text())['photos']
    for i,source in enumerate(credits):
        x=.8+(i%2)*6.0;y=2.97+(i//2)*1.02;deck.rect(x,y,5.75,.86,PALE)
        deck.text(x+.15,y+.12,5.4,.32,source['species']+' · '+source['license'],15,True,link=source['source_page'])
        creator=' '.join(source['artist'].split());deck.text(x+.15,y+.46,5.4,.35,creator,12,color=MUTED)
    deck.text(.86,6.35,11.6,.45,'Illustration photos are outside the scored query set. Full source URLs and licence records accompany the release.',13,color=MUTED);deck.finish()
    deck.save()
    (OUT/'README.md').write_text('''# Presentation\n\nEditable PowerPoint: **cross-taxon-species-presentation.pptx**.\n\nThe baseline-centered main talk has 14 English slides, planned for about 12 minutes, followed by two backup slides. Chinese speaker notes are embedded in PowerPoint and provided in speaker-notes.md. presentation-preview.pdf and previews/ are visual previews generated from the same layout; they are not a PowerPoint-engine export. Text and diagram elements remain editable in PPTX; photographic and scientific figure panels are images.\n\nAll numbers come from the completed frozen 9,600-outcome cohort. No model calls or scoring rules are changed when rebuilding these slides. Commons photographs are task illustrations, not original benchmark inputs. Credits appear on the last slide and in ../../assets/illustrations/credits.json; source licences apply to photographs and adapted visuals.\n\nRebuild with Python 3.11, python-pptx==1.0.2, qrcode==8.2, Pillow and PyMuPDF: `python -m src.presentation`. The presentation build uses an isolated .venv-presentation; experiment dependencies are unchanged.\n''')


if __name__=='__main__':main()
