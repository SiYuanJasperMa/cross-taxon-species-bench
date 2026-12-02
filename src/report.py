"""Measured results and standalone plots; incomplete matrices remain explicit."""
from .common import *
from collections import defaultdict,Counter
import argparse,csv,math
import numpy as np
def summary(rows,planned):
 n=len(rows);good=[r for r in rows if r['status']=='completed'];correct=sum(r['scores']['correct'] for r in rows)
 return {'planned':planned,'attempted':n,'completed_responses':len(good),'correct':correct,'accuracy':correct/n if n else None,'valid_response_accuracy':correct/len(good) if good else None,'coverage':n/planned,'api_failures':n-len(good),'status':'complete' if n==planned and len(good)==planned else 'partial' if n<planned else 'complete_with_api_failures','valid_output_rate':sum(r['scores']['format_valid'] for r in rows)/n if n else None,'mean_runtime_s':sum(r['runtime_s'] for r in rows)/n if n else None,'input_tokens':sum((r.get('usage') or {}).get('input_tokens',0) for r in rows),'output_tokens':sum((r.get('usage') or {}).get('output_tokens',0) for r in rows),'monetary_cost':None,'unresolved_aliases':sum(r['scores']['unresolved_alias'] for r in rows)}
def bootstrap(rows):
 if not rows:return None
 groups=[]
 for group in GROUPS:
  by=defaultdict(list)
  for row in rows:
   if row['group']==group:by[row['category_id']].append(row)
  if not by:return None
  groups.append([(sum(r['scores']['correct'] for r in part),len(part)) for part in by.values()])
 random=np.random.default_rng(SEED);num=np.zeros(2000);den=np.zeros(2000)
 for group in groups:
  arr=np.asarray(group);ids=random.integers(0,len(group),size=(2000,len(group)));num+=arr[ids,0].sum(axis=1);den+=arr[ids,1].sum(axis=1)
 return np.quantile(num/den,[.025,.975]).tolist()
def main():
 p=argparse.ArgumentParser();p.add_argument('--cohort',default='benchmark-v1.0');a=p.parse_args();data=read(ROOT/'results'/f'{a.cohort}-scored.json');rows=data['records'];questions=read(ROOT/'data/private/questions.json')['tasks'];requested={r['model_key'] for r in rows}|{r['model_key'] for r in data['missing']};models=[m for m in ['gpt61sol','gpt56sol','deepseek','glm54','seed21','bioclip'] if m in requested];conditions=sorted({(q['block'],q['rank'],q['kind']) for q in questions});metrics={};clades={};species={}
 for key in models:
  metrics[key]={};clades[key]={};species[key]={}
  for block,rank,kind in conditions:
   name='/'.join([block,rank,kind]);part=[r for r in rows if r['model_key']==key and (r['block'],r['rank'],r['kind'])==(block,rank,kind)];expected=[q for q in questions if (q['block'],q['rank'],q['kind'])==(block,rank,kind)];s=summary(part,len(expected));s['species_cluster_bootstrap_95_ci']=bootstrap(part);s['random_guess_accuracy']=None if kind=='free' else 1/int(kind[2:]);metrics[key][name]=s
   breakdown={g:summary([r for r in part if r['group']==g],sum(q['group']==g for q in expected)) for g in GROUPS};clades[key][name]=breakdown;values=[v['accuracy'] for v in breakdown.values() if v['accuracy'] is not None];s['clade_macro_accuracy']=sum(values)/len(values) if values else None
  for sid in sorted({r['category_id'] for r in rows}):
   part=[r for r in rows if r['model_key']==key and r['category_id']==sid and r['block']=='main'];species[key][str(sid)]={kind:summary([r for r in part if r['kind']==kind],5) for kind in ['free','mc2','mc4','mc8']}
 complete=bool(models) and all(v['status']=='complete' for m in metrics.values() for v in m.values());output={'protocol':data['protocol'],'cohort':a.cohort,'status':'complete' if complete else 'partial','metrics':metrics,'by_clade':clades,'by_species':species,'records':rows,'image_selection':read(ROOT/'results/data_plan.json'),'limitations':['Official dataset labels used; additional human single-image answerability screening waived by user.','Preselected availability sample, not a representative full-dataset random sample.','Each species has five images; within-species observations are correlated.','Species-level free responses normalized using frozen authoritative aliases; unresolved names are retained for audit.','BioCLIP free-name result is closed-vocabulary label-pool retrieval, not unrestricted generation.','Historical pretraining image overlap is not ruled out.','Option sets change by taxonomic rank; rank-level results describe these question constructions, not a pure causal effect of rank.'],'api_cost_available':False}
 dump(ROOT/'results/metrics.json',output)
 fields=['model_key','model','case_id','task_id','block','rank','kind','group','target_species','answer_name','text','status','correct','format_valid','runtime_s','input_tokens','output_tokens']
 with open(ROOT/'results/predictions.csv','w',newline='') as f:
  writer=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');writer.writeheader()
  for r in rows:
   entry={k:r.get(k) for k in fields};entry.update(correct=r['scores']['correct'],format_valid=r['scores']['format_valid'],input_tokens=(r.get('usage') or {}).get('input_tokens'),output_tokens=(r.get('usage') or {}).get('output_tokens'));writer.writerow(entry)
 lines=['# 跨类群图像物种识别 Benchmark','',f"当前矩阵状态：**{output['status']}**。以下数值来自保存的真实输出；未运行题目不被当成已经答错。",'','## 数据与方法','', '主数据来自 iNaturalist 2017 官方 validation：十类群、每类六个物种、每种五图，共 300 图。每图分别独立调用填空、2/4/8 选项题；另取每类群十图，共 100 图，对物种/属/科/目分别做四选一。', '', '题目和候选库在模型生成前冻结。2→4→8 候选嵌套，正确位置全局平衡。干扰项优先同属、同科、同目；部分类群不足四个目时，按预先规则扩展到同门或同界，具体距离保留。', '', '用户明确省略额外人工筛图，直接以官方标签评分。自动检查图片格式、维度和来源；每个物种尽量使用不同署名摄影者。原始元数据没有 observation ID，因此不能宣称已验证观察记录互异。', '', '属、科、目及名称同义关系来自冻结的 GBIF 记录；GBIF 未赋予中间分类级别的精确物种，使用 iNaturalist 的精确匹配祖先记录补全。', '', 'VLM 每题独立、仅见图片与该题文本，不见文件名中的物种、拍摄地点、日期、评分答案或其他题型的回答。共同设置：low reasoning、2048 请求输出上限、300 秒 socket 无活动超时。仅网络/服务错误重试，科学答错不重试。', '', 'BioCLIP 使用固定公开 ViT-B/16 权重和标准 224px 预处理，无新增训练、无生成式 LLM 调用。选择题比较相同候选；填空对照从完整 2017 名称池检索，属于闭词表分类，需与自由生成区别解读。', '', '## 物种级结果','', '| 模型 | 题型 | 已运行/计划 | 正确 | 准确率 | 随机猜测 |','|---|---|---:|---:|---:|---:|']
 for key in models:
  for kind in ['free','mc2','mc4','mc8']:
   s=metrics[key]['main/species/'+kind];acc='待运行' if s['accuracy'] is None else f"{s['accuracy']:.1%}";chance='不适用' if s['random_guess_accuracy'] is None else f"{s['random_guess_accuracy']:.1%}";lines.append(f"| {key} | {kind} | {s['attempted']}/{s['planned']} | {s['correct']} | {acc} | {chance} |")
 lines+=['','## 分类粒度结果','','| 模型 | 层级 | 已运行/计划 | 准确率 |','|---|---|---:|---:|']
 for key in models:
  for rank in ['species','genus','family','order']:
   s=metrics[key]['taxonomy/'+rank+'/mc4'];acc='待运行' if s['accuracy'] is None else f"{s['accuracy']:.1%}";lines.append(f"| {key} | {rank} | {s['attempted']}/{s['planned']} | {acc} |")
 lines+=['','## 解释范围','','所有已运行样本保留，模型答错不会导致样本被删除。填空同物异名及已知英文俗名按冻结字典归一化；只答出属在物种级记错，属级派生结果单独保存。未解析的名字保留原文，不使用另一个 LLM 自动判对。', '', '类别宏平均和各类群成绩见 metrics.json；每物种结果仅用于观察错误分布。置信区间按物种聚类重采样，并在类群内分层；不能把同一物种五张照片视为五个完全独立物种。', '', '本实验描述这组公开图片上的识别表现；不能证明未见物种泛化，不能排除模型训练时见过图片。标签可信也不保证单张画面一定能区分近似物种。', '', '图片依据官方条款仅保留在本地，公开作业包提供出处与获取脚本，不再分发原图。网页支持在浏览器中加载本地图片目录用于逐图查看；文件不上传服务器。', '', '货币 API 成本不可获取；实际接口返回的输入/输出 token 与耗时已保存。请求输出上限不是已验证的精确计费上限。', '', '参考：Van Horn et al., iNaturalist Species Classification and Detection Dataset, https://arxiv.org/abs/1707.06642；RealBirdID, https://arxiv.org/abs/2603.27033；BioCLIP, https://huggingface.co/imageomics/bioclip。', '', 'AI 使用说明：TRAE 辅助完成数据工程、题目构造、实验执行、评分和报告起草；被测模型的输出独立保存。']
 (ROOT/'results/report.md').write_text('\n'.join(lines)+'\n')
 plots(output);print('Report generated:',len(rows),'real outputs;',output['status'])
def plots(data):
 import matplotlib;matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 from matplotlib.ticker import PercentFormatter
 from .visual_style import MODEL_ORDER,SHORT_NAMES,MODEL_COLORS,GROUP_LABELS,INK,MUTED
 plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.labelcolor':INK,'text.color':INK,'xtick.color':MUTED,'ytick.color':INK,'pdf.fonttype':42})
 dest=ROOT/'results/figures';dest.mkdir(exist_ok=True);models=[m for m in MODEL_ORDER if m in data['metrics']]
 for name,conditions,titles in [('question_formats',['main/species/'+k for k in ['free','mc2','mc4','mc8']],['Free name','2 choices','4 choices','8 choices']),('taxonomic_ranks',['taxonomy/'+r+'/mc4' for r in ['species','genus','family','order']],['Species','Genus','Family','Order'])]:
  fig,axes=plt.subplots(1,4,figsize=(10.5,3.6),sharey=True)
  y=np.arange(len(models))[::-1]
  for j,(ax,key,title) in enumerate(zip(axes,conditions,titles)):
   ax.set_title(title,fontweight='bold',fontsize=11,pad=13)
   for i,model in enumerate(models):
    v=data['metrics'][model][key];point=v['accuracy']
    if point is None:continue
    ci=v.get('species_cluster_bootstrap_95_ci');err=None if not ci else np.asarray([[max(0,point-ci[0])],[max(0,ci[1]-point)]])
    ax.errorbar(point,y[i],xerr=err,fmt='o',color=MODEL_COLORS[model],markersize=6.5,capsize=2,elinewidth=1.25,zorder=3)
    ax.text(1.08,y[i],f'{point*100:.1f}',ha='right',va='center',fontsize=9,color=INK)
   chance=None if name=='question_formats' and j==0 else ([None,.5,.25,.125][j] if name=='question_formats' else .25)
   if chance is not None:ax.axvline(chance,color='#9caab5',ls=(0,(3,3)),lw=1,zorder=1)
   ax.set_xlim(0,1.11);ax.set_ylim(-.6,len(models)-.4);ax.set_xticks([0,.5,1],['0','50','100']);ax.grid(axis='x',color='#e7edf2',lw=.7);ax.set_axisbelow(True)
   ax.spines['left'].set_visible(False);ax.tick_params(axis='y',length=0);ax.set_xlabel('Accuracy (%)',fontsize=9)
  axes[0].set_yticks(y,[('BioCLIP base.' if name=='question_formats' else 'BioCLIP direct') if m=='bioclip' else SHORT_NAMES[m] for m in models]);fig.subplots_adjust(left=.145,right=.99,bottom=.24,top=.83,wspace=.2)
  fig.text(.105,.055,'Dots: observed accuracy    Whiskers: 95% species-cluster bootstrap intervals    Dashed lines: random guessing',fontsize=8.5,color=MUTED)
  for ext in ['png','pdf']:fig.savefig(dest/(name+'.'+ext),dpi=220,bbox_inches='tight',facecolor='white')
  plt.close(fig)
 fig,ax=plt.subplots(figsize=(10.5,3.8));arr=np.array([[data['by_clade'][m]['main/species/mc4'][g]['accuracy'] if data['by_clade'][m]['main/species/mc4'][g]['accuracy'] is not None else np.nan for g in GROUPS] for m in models]);im=ax.imshow(arr,vmin=0,vmax=1,cmap='YlGnBu',aspect='auto')
 ax.set_xticks(range(10),GROUP_LABELS,rotation=32,ha='right',fontsize=10);ax.set_yticks(range(len(models)),['BioCLIP baseline' if m=='bioclip' else SHORT_NAMES[m] for m in models],fontsize=10)
 ax.tick_params(length=0);ax.set_title('Species identification by biological group · four choices',fontsize=12,fontweight='bold',pad=14)
 for spine in ax.spines.values():spine.set_visible(False)
 for i in range(len(models)):
  for j in range(10):
   if np.isfinite(arr[i,j]):ax.text(j,i,f'{arr[i,j]*100:.0f}%',ha='center',va='center',fontsize=11,color='white' if arr[i,j]>.65 else INK)
 cb=fig.colorbar(im,ax=ax,fraction=.027,pad=.02);cb.ax.yaxis.set_major_formatter(PercentFormatter(1));cb.ax.tick_params(labelsize=9);cb.set_label('Accuracy',fontsize=10)
 fig.tight_layout()
 for ext in ['png','pdf']:fig.savefig(dest/('clades.'+ext),dpi=220,bbox_inches='tight',facecolor='white')
 plt.close(fig)
if __name__=='__main__':main()
