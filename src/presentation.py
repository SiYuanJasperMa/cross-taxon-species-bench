"""Editable 16:9 slides, matched previews, and English presenter notes."""
from pathlib import Path
import json, textwrap, io, math
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageColor
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN
import fitz, qrcode
from .english_speaker_notes import ENGLISH_NOTES, TALK_SECONDS
from .visual_style import MODEL_ORDER, MODEL_NAMES, SHORT_NAMES, MODEL_COLORS, INK, MUTED, GROUP_LABELS

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/presentation'
W,H,SCALE=13.333333,7.5,120
CUHK_PURPLE='#750F6D'; CUHK_GOLD='#DDA300'
ACCENT=CUHK_PURPLE; PALE='#f5f0f6'; GREEN='#009E73'; AMBER=CUHK_GOLD
CUHK_WORDMARK=OUT/'branding/cuhk-wordmark.png'
COURSE_FULL='2026R1 PhysAI and GenAI for Natural Science (AIST5040)'
COURSE_SHORT='AI for Science'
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
        self.prs.core_properties.subject='The Chinese University of Hong Kong · '+COURSE_FULL
        self.prs.core_properties.keywords='biology; VLM; iNaturalist; BioCLIP; evaluation'
        self.images=[];self.notes=[];self.titles=[]

    def new(self,title,kicker,notes):
        self.slide=self.prs.slides.add_slide(self.prs.slide_layouts[6])
        self.img=Image.new('RGB',(px(W),px(H)),'white');self.draw=ImageDraw.Draw(self.img)
        self.rect(0,0,W,.055,CUHK_PURPLE)
        self.rect(.45,.35,.08,.7,ACCENT)
        self.text(.68,.35,8.9,.28,kicker.upper(),13,True,MUTED)
        self.image(CUHK_WORDMARK,10.12,.17,2.5,.53)
        self.text(.68,.83,12,.92,title,30,True)
        self.line(.68,1.86,12.64,1.86,CUHK_GOLD,1.3)
        n=len(self.prs.slides)
        self.line(.68,6.99,12.64,6.99,CUHK_GOLD,.6)
        self.text(.68,7.11,11.8,.22,'The Chinese University of Hong Kong  |  '+COURSE_SHORT+'  |  AIST5040',10,color=MUTED)
        self.text(12.1,7.08,.6,.28,str(n),12,True,MUTED,align='right')
        seconds=TALK_SECONDS[n-1] if n<=14 else 120 if n==15 else 0
        phase='talk' if n<=14 else 'qa' if n==15 else 'grader_reference'
        self.slide.notes_slide.notes_text_frame.text=notes
        self.notes.append({'slide':n,'title':title,'seconds':seconds,'phase':phase,'presented':n<=15,'notes_en':notes})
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
            if 'A' in source.getbands():
                rgba=source.convert('RGBA');source=Image.new('RGB',rgba.size,'white');source.paste(rgba,mask=rgba.getchannel('A'))
            else:source=source.convert('RGB')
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
        lines=['# Presentation speaker notes','',f"Main talk: {sum(n['seconds'] for n in self.notes if n['phase']=='talk')/60:.1f} minutes; Q&A: 2.0 minutes. The contribution page is grader-only.",'','The PPTX contains the same polished English script in PowerPoint speaker view. Slides 1–14 form the talk; slide 15 is Q&A; slide 16 is for the grader only.','']
        for n in self.notes:lines += [f"## {n['slide']}. {n['title']}",'',f"Suggested time: {n['seconds']}s"+(' — Q&A' if n['phase']=='qa' else ' — grader only, do not present' if n['phase']=='grader_reference' else ''),'',n['notes_en'],'']
        (OUT/'speaker-notes.md').write_text('\n'.join(lines))
        thumb_w,thumb_h=480,270;sheet=Image.new('RGB',(thumb_w*4,thumb_h*4),'#e5ebf0')
        for i,pic in enumerate(self.images):sheet.paste(pic.resize((thumb_w,thumb_h),Image.Resampling.LANCZOS),((i%4)*thumb_w,(i//4)*thumb_h))
        sheet.save(OUT/'slide-overview.png')
        print('Presentation generated:',len(self.images),'editable slides, PDF preview and English speaker notes')


def table(deck,headers,rows,y=2.05,footer='',widths=None):
    widths=widths or [3.3]+[2.1]*(len(headers)-1);left=.7;row_h=.48
    deck.rect(left,y,sum(widths),row_h,INK)
    pos=left
    for label,width in zip(headers,widths):deck.text(pos+.12,y+.08,width-.2,.33,label,16,True,'white');pos+=width
    for i,row in enumerate(rows):
        yy=y+row_h*(i+1);deck.rect(left,yy,sum(widths),row_h,'#f7f3f7' if i%2==0 else 'white');pos=left
        for j,(label,width) in enumerate(zip(row,widths)):
            deck.text(pos+.12,yy+.09,width-.2,.31,label,16,j==0);pos+=width
    if footer:deck.text(left,y+row_h*(len(rows)+1)+.25,11.7,.65,footer,14,color=MUTED)


def main():
    OUT.mkdir(parents=True,exist_ok=True);(OUT/'previews').mkdir(exist_ok=True)
    metrics=json.loads((ROOT/'results/metrics.json').read_text());paired=json.loads((ROOT/'results/paired_comparisons.json').read_text())['comparisons'];rows=metrics['records'];deck=Deck()
    deck.new('Cross-Taxon Species Identification', 'BioCLIP baseline · five VLMs under test', ENGLISH_NOTES[0])
    deck.text(.8,2.08,8.1,1.1,'VLMs measured against a fixed\nBioCLIP species-identification baseline',26,True)
    deck.text(.83,3.25,8.1,.31,COURSE_FULL,14,True,ACCENT)
    for i,(name,email) in enumerate(AUTHORS):deck.text(.83,3.62+i*.65,7,.5,name+(' *' if i==0 else '')+'  |  '+email,17,bold=i==0)
    deck.text(.85,5.72,7.4,.27,'* Corresponding author: Siyuan Ma',12,color=MUTED)
    deck.photo('bird',9.2,2,3.25,3.4);deck.text(9.2,5.55,3.25,.4,'Licensed task illustration',12,color=MUTED)
    deck.rect(.83,6.05,7.2,.57,PALE);deck.text(1,6.17,6.9,.31,'300 photos · 60 species · 10 groups',20,True);deck.finish()

    deck.new('How close do VLMs come to a specialist baseline?', 'Research question', ENGLISH_NOTES[1])
    deck.photo('bird',.8,2,4.05,4.35)
    deck.rect(5.35,2,7.1,1.75,PALE);deck.text(5.6,2.22,6.5,.5,'Free-name question',24,True);deck.text(5.6,2.79,6.5,.4,'“What species is this?”',21);deck.text(5.6,3.27,6.5,.4,'Expected: Zonotrichia capensis',21,color=ACCENT)
    deck.text(5.6,4.07,6.5,.45,'Four-choice question',23,True)
    for i,name in enumerate(['A  Zonotrichia leucophrys','B  Zonotrichia capensis','C  Zonotrichia querula','D  Zonotrichia albicollis']):
        y=4.7+i*.42
        if i==1:deck.rect(5.47,y-.02,6.8,.41,'#e5f3ed')
        deck.text(5.6,y,6.3,.4,name,20,i==1,GREEN if i==1 else INK)
    deck.text(.8,6.65,11.7,.3,'Species identification supports biodiversity monitoring and ecological surveys.',12,color=MUTED);deck.finish()

    deck.new('A frozen, balanced 300-photo subset', 'Data composition', ENGLISH_NOTES[2])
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

    deck.new('BioCLIP is our principal fixed baseline', 'Baseline before VLM comparison', ENGLISH_NOTES[3])
    deck.rect(.8,2.08,11.65,.82,'#edf5f0');deck.text(1.05,2.3,11.1,.46,'Existing biological encoder · fixed weights · no task-specific training',24,True,GREEN)
    for x,title,detail in [(0.9,'Image encoder','One organism photo'),(4.0,'Text encoder','Four candidate names'),(7.1,'Cosine scores','Rank image–text similarity'),(10.0,'Prediction','Return the top letter')]:
        deck.rect(x,3.25,2.5,2.0,PALE);deck.text(x+.2,3.48,2.1,.75,title,23,True);deck.text(x+.2,4.38,2.1,.62,detail,17)
    for x in [3.43,6.54,9.65]:deck.line(x,4.15,x+.42,4.15,GREEN,2)
    deck.text(.95,5.69,11.4,.63,'Primary benchmark: the same 300 photos, four candidates, and label-based scoring',22,True)
    deck.text(.95,6.53,11.4,.3,'BioCLIP: standard 224px crop. VLMs: full 800px RGB input. Compare tested interfaces.',13,color=MUTED);deck.finish()

    deck.new('Five VLMs are the systems under evaluation', 'VLMs under test · BioCLIP reference arm', ENGLISH_NOTES[4])
    deck.rect(.8,2.1,6.8,3.9,PALE);deck.rect(7.95,2.1,4.5,3.9,'#edf5f0')
    deck.text(1.03,2.34,6.3,.5,'VLMs under test',24,True)
    for i,m in enumerate(MODEL_ORDER[:-1]):deck.text(1.08,3.02+i*.48,5.9,.4,MODEL_NAMES[m],19,True,MODEL_COLORS[m])
    deck.text(8.18,2.34,4.0,.5,'BioCLIP baseline',24,True);deck.text(8.18,3.13,4.0,1.6,'Fixed pretrained weights\nNo task-specific training\nImage–text cosine matching',19)
    deck.text(.9,6.3,11.4,.55,'Shared VLM settings: RGB 800px · low reasoning · 2,048 requested output tokens · two workers',17,color=MUTED);deck.finish()

    deck.new('Primary result: VLMs measured against BioCLIP', 'Four-choice species identification · n = 300', ENGLISH_NOTES[5])
    base=json.loads((ROOT/'results/baseline_comparisons.json').read_text())
    data=[['BioCLIP BASELINE',str(base['baseline_correct'])+'/300',f"{100*base['baseline_accuracy']:.1f}%",'reference']]
    for model in MODEL_ORDER[:-1]:
        v=base['comparisons'][model];data.append([SHORT_NAMES[model],str(v['correct'])+'/300',f"{100*v['accuracy']:.1f}%",f"{100*v['vlm_minus_baseline']:+.1f} pp"])
    table(deck,['System','Correct','Accuracy','VLM minus BioCLIP'],data,widths=[3.4,2.35,2.35,3.55],footer='Same photographs, candidate names and scoring. Differences use counts before rounding.')
    deck.rect(.87,6.32,11.6,.48,'#edf5f0');deck.text(1.05,6.39,11.15,.33,'Seed: −1.3 pp; paired 95% interval [−7.3, +4.0] spans zero.',18,True,GREEN);deck.finish()

    deck.new('Supporting analyses explain the primary comparison', 'Supporting task variants', ENGLISH_NOTES[6])
    deck.rect(.8,2.1,5.65,3.7,PALE);deck.rect(6.8,2.1,5.65,3.7,'#edf5f0')
    deck.text(1.05,2.36,5.1,.6,'Matched response formats',26,True);deck.text(1.05,3.2,5.1,1.45,'Primary: four choices\nSupport: free / 2 / 8 choices',25)
    deck.text(1.05,5.01,5.1,.55,'300 × 4 = 1,200 tasks',24,True,ACCENT)
    deck.text(7.05,2.36,5.1,.6,'Taxonomic specificity',26,True);deck.text(7.05,3.2,5.1,1.5,'Species · genus · family · order\nFour choices at every rank',22)
    deck.text(7.05,5.01,5.1,.55,'100 × 4 = 400 tasks',24,True,GREEN)
    deck.text(.9,6.2,11.4,.62,'Same photographs within comparisons; independent model calls; nested and balanced options.',20);deck.finish()

    deck.new('Supporting result: response-format sensitivity', 'Supporting analysis · not baseline improvement', ENGLISH_NOTES[7])
    data=[]
    for model in MODEL_ORDER:data.append([SHORT_NAMES[model]+(' (baseline)' if model=='bioclip' else '')]+[f"{metrics['metrics'][model]['main/species/'+k]['accuracy']*100:.1f}%" for k in ['free','mc2','mc4','mc8']])
    table(deck,['System','Free name','2 choices','4 choices','8 choices'],data,footer='n = 300 per condition. BioCLIP free naming uses a fixed label pool; choice candidates are shared.',widths=[3.3,2.1,2.1,2.1,2.1])
    deck.text(.85,6.42,11.6,.4,'Random guessing: 50% / 25% / 12.5% for 2 / 4 / 8 choices',18,True,ACCENT);deck.finish()

    deck.new('Overall scores hide group-specific behavior', 'Supporting analysis · group-specific baseline comparison', ENGLISH_NOTES[8])
    deck.image(ROOT/'results/figures/clades.png',.75,2.0,11.85,3.45)
    deck.rect(.85,5.68,11.7,.84,PALE);deck.text(1.05,5.87,11.25,.56,'GPT-6.1: birds 100.0%, amphibians 56.7%  |  Seed: 90.0% and 83.3%',20,True)
    deck.text(.9,6.66,11.45,.25,'Each cell: 30 photographs, six selected species. Descriptive sample results, not universal difficulty.',12,color=MUTED);deck.finish()

    deck.new('Auxiliary analysis: taxonomic specificity', 'Auxiliary · direct BioCLIP rank-name queries', ENGLISH_NOTES[9])
    data=[]
    for model in MODEL_ORDER:data.append([SHORT_NAMES[model]+(' (aux query)' if model=='bioclip' else '')]+[f"{metrics['metrics'][model]['taxonomy/'+k+'/mc4']['accuracy']*100:.1f}%" for k in ['species','genus','family','order']])
    table(deck,['System','Species','Genus','Family','Order'],data,footer='n = 100 matched photographs, four choices at every rank. Candidate semantics change with rank.',widths=[3.3,2.1,2.1,2.1,2.1])
    deck.text(.9,6.42,11.4,.4,'BioCLIP row: auxiliary direct-text queries, not a calibrated hierarchical baseline.',18,True,GREEN);deck.finish()

    deck.new('A wrong species name and an invalid format are different errors', 'Error analysis', ENGLISH_NOTES[10])
    wrong=next(r for r in rows if r['case_id']=='IMG-0011' and r['model_key']=='gpt61sol' and r['kind']=='free')
    bad=next(r for r in rows if r['kind']!='free' and not r['scores']['format_valid'])
    deck.rect(.8,2.1,5.65,3.9,PALE);deck.text(1.03,2.35,5.1,.6,'Species disagreement',24,True)
    deck.text(1.03,3.25,5.1,1.2,'Reference: '+wrong['answer_name']+'\nRaw reply: '+wrong['text'],22)
    deck.text(1.03,5.05,5.1,.6,'Same genus; species-level error',20,True,ACCENT)
    deck.rect(6.8,2.1,5.65,3.9,'#fff6e7');deck.text(7.03,2.35,5.1,.6,'Answer-format violation',24,True)
    deck.text(7.03,3.22,5.1,1.4,'GLM raw reply:\n'+bad['text'][:85],20)
    deck.text(7.03,5.05,5.1,.6,'115 choice replies violate the letter-only rule',18,True,'#8b5d17')
    deck.text(.9,6.45,11.4,.45,'Strict labels and parsing are fixed; wrong answers are retained and not rerolled.',16,color=MUTED);deck.finish()

    deck.new('Discussion and future work','Interpretation · planned next steps',ENGLISH_NOTES[11])
    deck.rect(.8,2.12,5.65,4.25,PALE);deck.rect(6.8,2.12,5.65,4.25,'#edf5f0')
    deck.text(1.04,2.38,5.1,.65,'What the evidence supports',23,True)
    deck.text(1.04,3.13,5.1,2.8,'BioCLIP is a strong existing baseline.\nSeed is close; its paired interval spans zero.\nFormats and candidate semantics affect scores.\nPublic-photo overlap and limited sampling constrain generalization.',20)
    deck.text(7.04,2.38,5.1,.65,'Concrete next experiments',23,True,GREEN)
    for i,item in enumerate(['Recent, expert-checked photographs','Confidence and abstention challenge','Output-format robustness','BioCLIP taxonomy projection']):deck.text(7.06,3.18+i*.68,4.95,.62,item,20)
    deck.text(.9,6.58,11.4,.32,'Future work is proposed; these additional experiments have not been conducted.',13,color=MUTED);deck.finish()

    deck.new('BioCLIP anchors the benchmark interpretation', 'Conclusion', ENGLISH_NOTES[12])
    for i,(number,title,body) in enumerate([('01','The specialist is the main baseline','BioCLIP: 89.7% with the shared four-choice species task.'),('02','The best observed VLM approaches it','Seed: 88.3%; the paired difference interval spans zero.'),('03','Supporting variables explain the comparison','Formats, groups, ranks and parsing change the tested interface.')]):
        yy=2.15+i*1.25;deck.rect(.85,yy,11.6,1.03,PALE);deck.text(1.05,yy+.19,.8,.6,number,29,True,ACCENT);deck.text(2.05,yy+.15,10.0,.45,title,24,True);deck.text(2.05,yy+.62,10.0,.32,body,17)
    deck.finish()

    deck.new('Explore the cases and reproduce the results', 'Demo and release', ENGLISH_NOTES[13])
    qr=qrcode.make(DASH);qr.save(OUT/'dashboard-qr.png');deck.image(OUT/'dashboard-qr.png',9.2,2.25,3.05,3.05)
    links=[('Live dashboard',DASH),('Code and paper source','https://github.com/SiYuanJasperMa/cross-taxon-species-bench'),('Frozen questions and model outputs','https://huggingface.co/datasets/HuggingFriends/inat2017-cross-taxon-300'),('Public paper PDF','https://huggingfriends-species-vision-bench-demo.static.hf.space/species-report.pdf')]
    for i,(label,url) in enumerate(links):deck.text(.95,2.25+i*.91,7.6,.52,label,24,True,ACCENT,link=url)
    deck.text(.95,6.1,11.3,.6,'Code, labels, prompts, replies, input hashes and scoring rules are archived.',20,True);deck.finish()

    deck.new('Q&A','Seminar discussion · approximately two minutes',ENGLISH_NOTES[14])
    deck.text(.95,2.27,11.45,.8,'Thank you. Questions and discussion?',34,True,ACCENT)
    deck.bullets(['How should we interpret public-photo pretraining overlap?','What does a candidate list add beyond the photograph?','Would taxonomy projection improve the hierarchical baseline?'],y=3.58,size=23,step=.8)
    deck.text(.95,6.38,11.4,.45,'Discussion within the 15-minute team slot.',17,color=MUTED);deck.finish()

    deck.new('Team contribution statement','Grader reference only · do not present',ENGLISH_NOTES[15])
    contribution=json.loads((OUT/'team-contributions.json').read_text())
    for i,member in enumerate(contribution['members']):
        yy=2.15+i*1.05;deck.rect(.85,yy,11.6,.87,PALE)
        deck.text(1.03,yy+.18,2.35,.46,member['name'],21,True)
        deck.text(3.52,yy+.18,8.5,.52,member['contribution'],20)
    deck.text(.96,5.59,11.4,.62,'AI assistance: TRAE supported implementation, experiment execution, analysis and drafting.',16,color=MUTED)
    deck.text(.96,6.38,11.4,.33,'For the grader’s reference only; this slide is not part of the spoken presentation.',14,color=MUTED)
    credits=json.loads((ROOT/'assets/illustrations/credits.json').read_text())['photos']
    credit_notes='\n\nPhotographic sources (illustrations, not benchmark inputs):\n'+'\n'.join(x['species']+' — '+x['artist']+' — '+x['license']+' — '+x['source_page'] for x in credits)
    deck.slide.notes_slide.notes_text_frame.text+=credit_notes;deck.notes[-1]['notes_en']+=credit_notes
    deck.finish()
    deck.save()
    (OUT/'README.md').write_text("""# Project presentation

Editable PowerPoint: **cross-taxon-species-presentation.pptx**.

Course: **2026R1 PhysAI and GenAI for Natural Science (AIST5040)**. The short course label is **AI for Science**.

The course deck uses CUHK purple (RGB 117, 15, 109), gold (RGB 221, 163, 0), and the regular university wordmark from the CUHK Communications and Public Relations Office. This is an adapted course-presentation theme, not an official university-issued template. See branding/sources.json and cuhk-template-sources.md. The reusable blank deck is cuhk-course-template.pptx.

16 English slides: slides 1–14 form a 13-minute main talk, slide 15 is a two-minute Q&A, and slide 16 is the contribution statement for the grader only. Total team slot: 15 minutes. The polished English script is embedded in PowerPoint speaker view and exported as speaker-notes.md.

The team-confirmed contribution statement credits Siyuan Ma with leading and conducting the experiments, and Yiru Wang and Yaohui Han with discussion and presentation preparation. See team-contributions.json.

The deck includes the scientific question and its biological relevance, the fixed BioCLIP baseline, controlled comparisons, figures/tables, discussion and concrete future work. source-credits.md provides references and photographic attribution; these details are also in the final slide notes.

PDF/PNG previews are generated from the same layout, not a PowerPoint-engine export. Text, tables and most diagrams are editable; photographs and scientific panels are images. Results remain the frozen 9,600-outcome cohort.

Rebuild with the isolated presentation environment: `python -m src.presentation`. Both report and slides must be submitted to the course by **December 4, 11:59pm HKT**. Repository publication does not perform course-platform submission.
""")
    credit_lines=['# Sources and credits','','References: Van Horn et al., CVPR 2018, https://arxiv.org/abs/1707.06642; Stevens et al., CVPR 2024, https://arxiv.org/abs/2311.18803; Lawrence et al., arXiv 2026, https://arxiv.org/abs/2603.27033.','','Photographs are licensed task illustrations, outside the frozen evaluation set. Adapted photographic figures use CC BY-SA 4.0.','']
    for x in credits:credit_lines.append('- '+x['species']+': '+x['artist']+'; '+x['license']+'; '+x['source_page'])
    (OUT/'source-credits.md').write_text('\n'.join(credit_lines)+'\n')
    write_course_template()


def write_course_template():
    """Provide an editable blank version of the adapted CUHK course theme."""
    template=Deck()
    template.prs.core_properties.title='CUHK Course Presentation Template (Adapted)'
    template.prs.core_properties.author=''
    template.prs.core_properties.keywords='CUHK; course presentation; adapted template'
    layouts=[
        ('Course Project Title',COURSE_FULL,
         ['Scientific question and why it matters','Team members and contact details','2026R1 · AIST5040 · presentation date']),
        ('Scientific question and method','Introduction and approach',
         ['State the scientific question in one sentence.','Explain its relevance to chemistry, biology or materials science.','Add a task example or method diagram.']),
        ('Results and discussion','Evidence and interpretation',
         ['Replace this area with a readable figure or table.','State the key finding and compare with an existing baseline.','Discuss limitations and concrete future work.']),
        ('Q&A','Questions and discussion',
         ['Thank you. Questions and discussion?']),
        ('Team contribution statement','Grader reference only · do not present',
         ['Team member 1 — contribution','Team member 2 — contribution','Team member 3 — contribution'])
    ]
    for title,kicker,items in layouts:
        template.new(title,kicker,'')
        template.bullets(items,y=2.5,size=24,step=1.0)
        template.slide.notes_slide.notes_text_frame.text='Replace this sample content with your own course project. This is an adapted CUHK course theme; official identity assets remain university property. Theme sources accompany the file.'
    template.prs.save(OUT/'cuhk-course-template.pptx')


if __name__=='__main__':main()
