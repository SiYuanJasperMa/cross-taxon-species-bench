"""Typeset an academic project report from frozen definitions and measured results."""
from .common import *
import argparse,shutil,subprocess,sys
NAMES={'gpt61sol':'GPT-6.1-Sol','gpt56sol':'GPT-5.6-Sol','deepseek':'DeepSeek-V4.1-Flash','glm54':'GLM-5.4','seed21':'Seed-2.1-Pro-0915','bioclip':'BioCLIP'}
def tex(value):
 table={'\\':r'\textbackslash{}','&':r'\&','%':r'\%','$':r'\$','#':r'\#','_':r'\_','{':r'\{','}':r'\}','~':r'\textasciitilde{}','^':r'\textasciicircum{}'}
 return ''.join(table.get(c,c) for c in str(value))
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=ROOT.parent/'species-vision-paper-draft');a=p.parse_args();out=a.output;out.mkdir(parents=True,exist_ok=True);fig=out/'figures';fig.mkdir(exist_ok=True)
 if (ROOT/'assets/illustrations/bird.png').exists():
  sources=[ROOT/'src/intro_figures.py']+list((ROOT/'assets/illustrations').glob('*.png'))+list((ROOT/'assets/illustrations').glob('*.source.json'))
  figures=[ROOT/'results/figures/overview.pdf',ROOT/'results/figures/task_example.pdf',ROOT/'assets/illustrations/credits.json']
  if any(not p.exists() for p in figures) or max(p.stat().st_mtime for p in sources)>min(p.stat().st_mtime for p in figures):
   subprocess.run([sys.executable,'-m','src.intro_figures'],cwd=ROOT,check=True)
 metrics=read(ROOT/'results/metrics.json');plan=read(ROOT/'data/private/source_plan.json');taxonomy=read(ROOT/'data/private/taxonomy.json');models=list(metrics['metrics']);records=metrics['records'];total=len(records);expected=len(models)*1600
 for file in (ROOT/'results/figures').glob('*.pdf'):shutil.copyfile(file,fig/file.name)
 for file in (ROOT/'docs/latex').glob('*'):
  if file.suffix in ['.sty','.bst']:shutil.copyfile(file,out/file.name)
 complete=metrics['status']=='complete';state='complete' if complete else 'interim'
 abstract=(r'This report studies single-image species identification across biological groups using a fixed subset of the iNaturalist 2017 validation split. The benchmark contains 300 photographs from 60 species in ten groups. We compare free-name generation with nested two-, four-, and eight-choice questions, and independently examine species, genus, family, and order identification with four-choice questions on 100 balanced images. Five TRAEX vision--language API routes are evaluated alongside a fixed pretrained BioCLIP encoder, without training new model weights. Scientific-name normalization, randomized answer positions, image-only inputs, and archived model outputs support reproducible evaluation. ')
 if complete:
  vlms=[m for m in models if m!='bioclip'];free=[metrics['metrics'][m]['main/species/free']['accuracy'] for m in vlms];four=[metrics['metrics'][m]['main/species/mc4']['accuracy'] for m in vlms]
  abstract+=f'Across the five general-purpose models, species accuracy ranges from {100*min(free):.1f}'+r'\%'+f' to {100*max(free):.1f}'+r'\%'+f' for free naming and from {100*min(four):.1f}'+r'\%'+f' to {100*max(four):.1f}'+r'\%'+f" for four-choice identification. BioCLIP achieves {100*metrics['metrics']['bioclip']['main/species/mc4']['accuracy']:.1f}"+r'\%'+r' on the same four-choice questions. '
 else:abstract+=r'The present document is an explicitly marked interim execution snapshot containing '+str(total)+r' archived predictions out of '+str(expected)+r' planned predictions across the reported model panel. Final model rankings are not inferred from incomplete coverage. '
 abstract+=r'The conclusions are restricted to this convenience sample of public photographs. Community labels, single-image information limits, potential pretraining overlap, and differing free-answer spaces constrain broader claims.'
 (out/'abstract.tex').write_text(abstract+'\n')
 lines=[r'\section{Results}',r'\label{sec:results}',r'This section is generated from the archived outputs and the deterministic scoring pipeline. The current matrix is \textbf{'+state+r'}: '+str(total)+r' predictions are available. Unrun tasks are not represented as completed errors. Tables distinguish the observed denominator from the planned denominator; only a complete matrix supports the final cross-model comparison.']
 if complete:lines[-1]=r'The completed matrix contains '+str(total)+r' archived outcomes: 1,600 tasks for each of the five general-purpose models and the fixed BioCLIP baseline. Species-format results use all 300 photographs per condition; taxonomic-rank results use all 100 photographs per rank. Accuracy is computed under the same frozen label and parsing rules for every system.'
 for block,cols,caption,label in [('main',['free','mc2','mc4','mc8'],'Species-level identification by response format. Entries are strict normalized accuracy and observed/expected task count.','tab:formats'),('taxonomy',['species','genus','family','order'],'Taxonomic-granularity experiment. All questions have four choices and use the same balanced 100-image subset.','tab:ranks')]:
  titles=['Free name','2 choices','4 choices','8 choices'] if block=='main' else ['Species','Genus','Family','Order']
  lines += [r'\begin{table*}[t]',r'\centering\small',r'\caption{'+caption+r'}',r'\label{'+label+r'}',r'\begin{tabular}{lrrrr}',r'\toprule',r'Model & '+' & '.join(titles)+r' \\',r'\midrule']
  for model in models:
   cells=[]
   for c in cols:
    key='main/species/'+c if block=='main' else 'taxonomy/'+c+'/mc4';s=metrics['metrics'][model][key]
    cells.append(r'---' if s['accuracy'] is None else f"{100*s['accuracy']:.1f}\\% "+r'\scriptsize('+f"{s['attempted']}/{s['planned']}"+r')')
   lines.append(tex(NAMES.get(model,model))+' & '+' & '.join(cells)+r' \\')
  lines += [r'\midrule',r'Random guess & '+('--- & 50.0\% & 25.0\% & 12.5\%' if block=='main' else '25.0\% & 25.0\% & 25.0\% & 25.0\%')+r' \\',r'\bottomrule',r'\end{tabular}',r'\end{table*}']
 if complete:
  rank_differences=[metrics['metrics'][m]['taxonomy/order/mc4']['accuracy']-metrics['metrics'][m]['taxonomy/species/mc4']['accuracy'] for m in vlms]
  bio=metrics['metrics']['bioclip']
  lines += [r'\subsection{Taxonomic specificity and label interfaces}',f'All five general-purpose models achieve higher order accuracy than species accuracy on the matched 100-image rank subset, with differences of {100*min(rank_differences):.1f}--{100*max(rank_differences):.1f} percentage points. Intermediate changes are not universally monotonic: '+r'GPT-5.6-Sol and DeepSeek both score slightly lower at order than at family. Candidate names and biological distances differ across ranks, so these observations describe the constructed tasks.',f"BioCLIP obtains {100*bio['taxonomy/species/mc4']['accuracy']:.1f}"+r'\%'+f" at species, {100*bio['taxonomy/genus/mc4']['accuracy']:.1f}"+r'\%'+f" at genus, {100*bio['taxonomy/family/mc4']['accuracy']:.1f}"+r'\%'+f", and {100*bio['taxonomy/order/mc4']['accuracy']:.1f}"+r'\%'+r' at order. The fixed baseline directly compares the photograph with texts naming candidates at the requested rank. Coarser labels therefore change the text queries as well as the recognition target. This pattern highlights the importance of the label interface when interpreting a specialized encoder; it does not isolate the information present in its image representation.']
 lines += [r'\begin{figure*}[t]\centering\includegraphics[width=\linewidth]{figures/question_formats.pdf}\caption{Measured response-format results. The dashed curve denotes theoretical random guessing for the choice conditions. Missing conditions remain unplotted; an interim bar does not imply full-dataset performance.}\label{fig:formats}\end{figure*}',r'\begin{figure*}[t]\centering\includegraphics[width=\linewidth]{figures/clades.pdf}\caption{Group-specific species accuracy in the four-choice condition. Equal group sizes in the complete benchmark make the group macro-average equal to overall accuracy.}\label{fig:groups}\end{figure*}',r'\begin{figure*}[t]\centering\includegraphics[width=\linewidth]{figures/taxonomic_ranks.pdf}\caption{The independent four-choice taxonomic-rank experiment. Candidate semantics and taxonomic distances vary with rank even though choice count is fixed.}\label{fig:ranks}\end{figure*}']
 paired_path=ROOT/'results/paired_comparisons.json'
 if paired_path.exists():
  paired=read(paired_path)['comparisons']
  lines += [r'\subsection{Matched-image comparisons}',r'Table~\ref{tab:paired} compares response formats on the same photographs. Each entry is the accuracy of the right condition minus the left condition, in percentage points. Only pairs with two delivered responses enter the scientific contrast. This keeps image composition fixed within each comparison; partial rows still describe the observed subset.',r'\begin{table*}[t]\centering\small\caption{Matched format differences, with species-cluster 95\% bootstrap intervals. Positive values favor the right condition. Parentheses give the number of paired photographs.}\label{tab:paired}\begin{tabular}{lrrr}\toprule Model & Free $\to$ four choices & Two $\to$ four choices & Four $\to$ eight choices \\\midrule']
  for model in models:
   cells=[]
   for key in ['main/species-free_to_species-mc4','main/species-mc2_to_species-mc4','main/species-mc4_to_species-mc8']:
    value=paired.get(model,{}).get(key,{})
    delta=value.get('right_minus_left_accuracy');ci=value.get('species_cluster_95_ci')
    cell='---' if delta is None else f'{100*delta:+.1f}'
    if ci:cell+=f' [{100*ci[0]:+.1f}, {100*ci[1]:+.1f}]'
    if delta is not None:cell+=f" ({value['complete_response_pairs']})"
    cells.append(cell)
   lines.append(tex(NAMES.get(model,model))+' & '+' & '.join(cells)+r' \\')
  lines += [r'\bottomrule\end{tabular}\end{table*}']
  changes=[paired[m]['main/species-free_to_species-mc4']['right_minus_left_accuracy'] for m in models if paired.get(m,{}).get('main/species-free_to_species-mc4',{}).get('right_minus_left_accuracy') is not None]
  if changes and all(x>0 for x in changes):
   lines.append(f'On the observed paired photographs, all six tested systems score higher with four candidates than with free naming, with gains of {100*min(changes):.1f}--{100*max(changes):.1f} percentage points. The candidate list supplies information as well as constraining the answer vocabulary, so this gain does not isolate visual recognition alone. The two-to-four and four-to-eight comparisons in Table~'+r'\ref{tab:paired}'+r' quantify the additional distractor burden; their intervals should be used when assessing differences close to zero.')
 lines += [r'\subsection{Response delivery and latency}',r'Table~\ref{tab:delivery} separates answer parsing from API delivery and scientific correctness. Free-name parsing requires resolution in the frozen alias dictionary, whereas choice parsing requires a valid option letter. A plausible but unrecognized binomial can therefore fail name parsing; this column does not measure formatting compliance alone. Latency includes network and provider waiting; BioCLIP timing includes reusable encoder work and is not an API latency measurement.',r'\begin{table*}[t]\centering\small\caption{Operational outcomes across all 1,600 planned tasks per model. Parsing rate is conditioned on recorded outcomes; missing tasks remain separate.}\label{tab:delivery}\begin{tabular}{lrrrr}\toprule Model & Recorded & Delivered & Parsed outputs & Mean latency (s) \\\midrule']
 for model in models:
  rows=[r for r in records if r['model_key']==model];delivered=sum(r['status']=='completed' for r in rows);times=[r['runtime_s'] for r in rows if r.get('runtime_s') is not None]
  # Use the same validity definition already computed in the metric pipeline.
  summaries=list(metrics['metrics'][model].values());valid_weight=sum((s.get('valid_output_rate') or 0)*s['attempted'] for s in summaries)
  validity='---' if not rows else f'{100*valid_weight/len(rows):.1f}'+r'\%'
  latency='---' if not times else f'{sum(times)/len(times):.2f}'
  lines.append(tex(NAMES.get(model,model))+f' & {len(rows)}/1600 & {delivered} & '+validity+' & '+latency+r' \\')
 lines += [r'\bottomrule\end{tabular}\end{table*}']
 invalid_choices=[r for r in records if r['kind']!='free' and r['status']=='completed' and not r['scores']['format_valid']]
 if invalid_choices:
  example=invalid_choices[0]
  lines.append(f"Among recorded choice responses, {len(invalid_choices)} fail the strict letter-only rule. For example, "+tex(NAMES.get(example['model_key'],example['model_key']))+r' returns \texttt{'+tex(example['text'][:80])+r'} on '+tex(example['task_id'])+r'. Such responses are retained and graded under the frozen rule, even when their wording may indicate a taxonomic preference. Scientific-name generation and instruction compliance should therefore be considered alongside strict choice accuracy.')
 errors=[];seen=set()
 for r in records:
  if r['block']=='main' and r['kind']=='free' and r['status']=='completed' and not r['scores']['correct'] and r['group'] not in seen:
   errors.append(r);seen.add(r['group'])
   if len(errors)==6:break
 if errors:
  lines += [r'\subsection{Illustrative identification errors}',r'Table~\ref{tab:errors} reports exact observed replies. These examples document disagreement with the frozen labels, not an expert diagnosis of whether every photograph is visually sufficient. They are examples from the retained full outcome records rather than a failure-selected evaluation subset.',r'\begin{table*}[t]\centering\scriptsize\caption{Examples of retained free-name errors.}\label{tab:errors}\begin{tabular}{llll}\toprule Image & Model & Reference species & Raw reply \\\midrule']
  for r in errors:lines.append(tex(r['case_id'])+' & '+tex(NAMES.get(r['model_key'],r['model_key']))+' & '+tex(r['answer_name'])+' & '+tex(r['text'][:65])+r' \\')
  lines += [r'\bottomrule\end{tabular}\end{table*}']
 result_text='\n'.join(lines)+'\n'
 if complete:result_text=result_text.replace('Missing conditions remain unplotted; an interim bar does not imply full-dataset performance.','All six systems are evaluated on the full frozen image set.')
 (out/'results.tex').write_text(result_text)
 selected=[r for r in taxonomy['records'] if r['status']=='resolved' and r['original_category_id'] in {s['category_id'] for s in plan['species']}]
 appendix=[r'\section{Frozen species inventory}',r'The fixed source identifiers, image attribution, taxonomy snapshots, aliases, questions, and answer keys are published with the benchmark metadata. No new image is substituted because a tested model was incorrect.',r'\begin{longtable}{lll}\toprule Group & Species & Images \\\midrule\endhead']
 for group in GROUPS:
  for r in sorted([r for r in selected if r['group']==group],key=lambda x:x['original_category_id']):appendix.append(tex(group)+' & '+r'\emph{'+tex(r['species'])+r'} & 5 \\')
 appendix += [r'\bottomrule\end{longtable}'];(out/'inventory.tex').write_text('\n'.join(appendix)+'\n')
 credits_path=ROOT/'assets/illustrations/credits.json'
 if credits_path.exists():
  credits=read(credits_path)
  credit_lines=[r'\section{Illustration sources}',r'\label{app:photo-credits}',r'The photographs in Figures~\ref{fig:overview} and~\ref{fig:task-example} are openly licensed task illustrations, separate from the 300 original evaluation images. Photographs are resized and cropped for the annotated diagrams. These photographic figures are distributed under CC BY-SA 4.0; individual source licences and creators are listed below.',r'\begin{longtable}{p{3cm}p{5cm}p{2.7cm}p{3cm}}\toprule Taxon illustrated & Creator(s) & Source licence & Attribution link \\\midrule\endhead']
  for source in credits['photos']:
   url=source['source_page'].replace('%',r'\%').replace('#',r'\#')
   credit_lines.append(tex(source['species'])+' & '+tex(source['artist'])+' & '+tex(source['license'])+r' & \href{'+url+r'}{Commons source} \\')
  credit_lines += [r'\bottomrule\end{longtable}',r'Figure licence: \url{https://creativecommons.org/licenses/by-sa/4.0/}.']
  (out/'photo_credits.tex').write_text('\n'.join(credit_lines)+'\n')
 conclusion=r'The matched question design makes candidate information measurable separately from unrestricted naming. '
 if complete:
  conclusion+=f'Across the five general-purpose models, free-name accuracy spans {100*min(free):.1f}'+r'\%'+f'--{100*max(free):.1f}'+r'\%'+f', while four-choice accuracy spans {100*min(four):.1f}'+r'\%'+f'--{100*max(four):.1f}'+r'\%'+'. '
  if paired_path.exists():
   gains=[paired[m]['main/species-free_to_species-mc4']['right_minus_left_accuracy'] for m in vlms]
   if all(v>0 for v in gains):conclusion+=f'Every evaluated general-purpose model benefits from the four-choice format on the same photographs, by {100*min(gains):.1f}--{100*max(gains):.1f} percentage points. '
  conclusion+=r'The fixed BioCLIP comparison shows why a specialized biological vision model is an essential reference for this evaluation. '
 else:conclusion+=r'The present matrix remains incomplete, so its measured tables are an interim account rather than a final model ranking. '
 conclusion+=r'These findings concern the frozen public-image subset and tested API configurations. Candidate-set semantics, community labels, and possible pretraining overlap limit conclusions about field identification and unseen-species generalization.'
 (out/'conclusion.tex').write_text(conclusion+'\n')
 (out/'main.tex').write_text(MAIN);(out/'references.bib').write_text(BIB)
 dump(ROOT/'results/paper_build.json',{'source_dir':str(out),'status':state,'measured_predictions':total,'planned_predictions':expected,'overleaf_synced':False});print('Academic report source generated:',out,'state',state)
MAIN=r'''\documentclass{article}
\usepackage[T1]{fontenc}
\usepackage{microtype,graphicx,booktabs,longtable}
\usepackage{placeins}
\usepackage{amsmath,amssymb,mathtools}
\usepackage{hyperref}
\usepackage{lmodern}
\usepackage[preprint]{icml2026}
\makeatletter
\renewcommand{\printAffiliationsAndNotice}[1]{%
\global\icml@noticeprintedtrue
{\let\thefootnote\relax\footnotetext{\hspace*{-\footnotesep}%
\textsuperscript{1}Course project report. December 2026.}}}
\makeatother
\newcommand{\prt}[1]{#1}
\renewcommand{\ttdefault}{lmtt}
\icmltitlerunning{Cross-Taxon Species Identification}
\newcommand{\benchmarkintro}{%
\IfFileExists{figures/overview.pdf}{%
\begin{minipage}{\textwidth}
\centering
\includegraphics[width=\textwidth]{figures/overview.pdf}
\captionsetup{font=footnotesize}
\captionof{figure}{\textbf{The task at a glance.} Given one organism photograph, each model returns a species name or selects a candidate. We vary response format and taxonomic rank, then score against the frozen reference labels. The 300-image set contains 30 photographs from each of ten biological groups. Photographs shown here are licensed illustrations, separate from the scored inputs; credits appear in Appendix~\ref{app:photo-credits}.}
\label{fig:overview}
\end{minipage}
}{}%
}
\begin{document}
\twocolumn[
\icmltitle{Cross-Taxon Species Identification:\\Evaluating Question Formats and Taxonomic Granularity}
\begin{icmlauthorlist}
\icmlauthor{Course Project}{course}
\end{icmlauthorlist}
\icmlaffiliation{course}{Course Project Report}
\icmlkeywords{species identification, biological vision, multimodal evaluation, taxonomy}
\vskip 0.1in
\benchmarkintro
\vskip 0.1in
]
\printAffiliationsAndNotice{}
\begin{abstract}\input{abstract}\end{abstract}

\section{Introduction}
Figure~\ref{fig:overview} summarizes the task: a model sees a natural photograph and identifies the organism by name or by selecting a supplied candidate. A bird can be recognized broadly as a sparrow while its precise species name remains uncertain. We use matched questions to measure how providing candidate names or requesting a broader taxonomic rank changes identification.

Identifying organisms from photographs is a useful application of visual recognition, but species-level decisions require more than recognizing a broad object category. Closely related species may share coloration, shape, and habitat, while individual photographs show only a particular pose, life stage, or view. A model can therefore recognize an organism's broad biological group while failing to retrieve the correct species name. In addition, a useful evaluation must distinguish the information contained in the photograph from information introduced by a list of candidate names.

We evaluate existing vision--language models on a fixed cross-taxon subset of iNaturalist 2017~\citep{inat2018}. Our study uses matched question variants over the same photographs to examine how identification accuracy changes with response format, candidate-set size, biological group, and target taxonomic rank. Five general-purpose model routes are compared with a fixed pretrained BioCLIP encoder~\citep{bioclip2024} and theoretical random guessing, without task-specific training.

The central contribution is an auditable evaluation design: frozen image identities, balanced group sampling, nested candidate sets, balanced answer positions, independent model calls, archived replies, and transparent handling of taxonomy and infrastructure limitations. The resulting evidence concerns the selected public photographs and the tested API routes. It does not establish unseen-species generalization or a universal ranking of model families.

Our contributions are threefold:
\begin{itemize}
\item We construct a frozen 300-image, 60-species benchmark spanning ten biological groups, with matched free-name and nested multiple-choice questions.
\item We compare five general-purpose vision--language models with a fixed biological vision encoder under independent, image-only inference and deterministic scoring.
\item We analyze question format and taxonomic granularity using matched-image comparisons, species-cluster uncertainty estimates, and archived examples of identification errors.
\end{itemize}

\section{Related Work}
The iNaturalist dataset was introduced to support fine-grained species classification and detection under naturally imbalanced observations~\citep{inat2018}. Its photographs were contributed by a community of observers rather than captured exclusively for a machine-learning evaluation. This makes the dataset valuable for realistic visual diversity, but the original classification benchmark and the question-format study in this report have different scopes. Our 300-image subset does not reproduce the full 5,089-category competition.

RealBirdID emphasizes a separate issue: some organism identifications cannot be resolved from a single image, even when an observation has a credible label~\citep{realbirdid2026}. Necessary information may be non-visual, or relevant features may be obscured. We adopt this concern as a limitation on interpreting label-based accuracy. The present study evaluates official validation labels directly, without an additional expert image-answerability audit or a separately curated abstention challenge.

BioCLIP learns a contrastive representation aligned with biological names and taxonomy~\citep{bioclip2024}. It is a relevant existing baseline because organism recognition can be performed by matching fixed image and text embeddings rather than generating an answer with a large language model. However, a full-name-pool BioCLIP search and unrestricted VLM name generation are different answer spaces. We therefore interpret their free-name results separately and compare their choice results using the same candidate names.

\section{Benchmark Construction}
\begin{figure*}[t]
\centering\includegraphics[width=\textwidth]{figures/task_example.pdf}
\caption{\textbf{A concrete identification example.} The same organism can be queried through free naming, a candidate list, or different taxonomic targets. The four-choice list is copied from the frozen question construction; the photograph is a licensed illustration rather than a scored query. Expected labels explain the grading rule and are supplied only to the evaluator during experiments. Each rank is queried independently with four candidates.}
\label{fig:task-example}
\end{figure*}
Figure~\ref{fig:task-example} illustrates the question forms with a rufous-collared sparrow. A species answer specifies \emph{Zonotrichia capensis}; a genus answer specifies \emph{Zonotrichia}. Family and order are progressively broader labels. In a choice question, the model returns the letter associated with the selected taxon. The figure shows expected answers for explanation; quantitative evaluation uses the original frozen photographs.

\subsection{Source data and fixed subset}
The source is the official iNaturalist 2017 validation split, which contains 95,986 photographs with labels drawn from 5,089 categories. We select ten official biological supercategories: Plantae, Insecta, Aves, Reptilia, Mammalia, Fungi, Amphibia, Mollusca, Arachnida, and Actinopterygii. These are dataset groups rather than a set of uniformly ranked taxonomic classes.

Within each group, we select six eligible binomial species in official category-ID order and then choose five photographs with seed 20261201, enforcing different credited photographers within each species. This creates 60 species and 300 photographs, with 30 photographs per group. Automatic eligibility rules require an unambiguous binomial label, at least five eligible photographs from different credited photographers, a minimum shorter image dimension of 300 pixels, and an aspect ratio no greater than three. The source IDs, rejected candidates, attribution, and selection rule are retained. The convenience sampling rule must not be interpreted as representative random sampling of the full dataset.

The original metadata does not expose observation IDs, so different credited photographers are not reported as a verified observation-ID split. Original photographs are obtained from their exact members of the official release archive. We validate source membership, decoding, dimensions, and duplicate content. A byte-exact selective archive decoder avoids substituting contemporary or visually similar photographs for the frozen source records.

\subsection{Taxonomy and naming}
The original 2017 category records contain a species name and supercategory but do not supply all requested intermediate ranks. We freeze genus, family, order, accepted names, and known aliases using exact high-confidence GBIF matches. Where GBIF leaves an intermediate rank unassigned, we use the ancestors of an exact active iNaturalist species record. These sources are retained per taxon. The scientific names used in questions are therefore standardized against a documented snapshot, while original dataset names remain available for audit.

\subsection{Response-format experiment}
Each of the 300 photographs produces four species questions: free-name generation, two-choice identification, four-choice identification, and eight-choice identification. Correct names and distractors use scientific names. Distractors are drawn from a larger frozen species pool rather than only the 60 target species, prioritizing the same genus, family, order, and biological group.

For photograph $i$, candidate sets satisfy
\begin{equation}
 C_{i,2}\subset C_{i,4}\subset C_{i,8},\qquad y_i\in C_{i,K},
\end{equation}
where $y_i$ is the frozen reference species. Candidate order is randomized independently by condition, and correct positions are globally balanced. Two-choice positions occur 150 times each; four-choice positions occur 75 times each; eight-choice positions occur 37 or 38 times each. This removes a simple answer-position frequency advantage without assuming that models lack position biases.

\subsection{Taxonomic-granularity experiment}
A balanced subset of 100 photographs contains ten photographs from each group and represents all six selected species per group. Each photograph is queried independently at species, genus, family, and order. All conditions use four choices, so the comparison does not mix rank changes with a change in option count. When a group contains fewer than four distinct orders in the candidate pool, the fixed rule expands distractors to the same phylum or kingdom. Candidate distances are retained. Fixed arity does not make candidate semantics equally difficult across ranks, so the experiment measures the constructed rank-specific tasks rather than a pure causal effect of taxonomic rank.

\section{Experimental Protocol}
\subsection{Models and independent calls}
The VLM panel consists of the TRAEX catalog routes GPT-6.1-Sol, GPT-5.6-Sol, DeepSeek-V4.1-Flash, GLM-5.4, and Seed-2.1-Pro-0915. These identifiers describe the exact owner-accessible API routes, not immutable public weight releases or a claim to use an OpenAI official provider. Each request contains one image and one question. No tool, previous answer, source filename, location, date, or hidden answer mapping is supplied to the model.

VLM inputs are RGB JPEGs with EXIF removed, a maximum dimension of 800 pixels, and JPEG quality 95. The shared request settings use low reasoning effort and a nominal 2,048 output-token request limit. Requests are independent across formats, ranks, and models. One delivered completion is retained per logical task; wrong scientific answers are not rerolled. Network or service failures are logged separately.

The main experiment contains $300\times4=1{,}200$ logical tasks per model, and the rank experiment contains $100\times4=400$. Thus each complete model has 1,600 task outcomes. Earlier delivered replies are reused only after their model, prompt hash, and processed-image hash match the frozen task. No correctness criterion is used to select imported answers.

\subsection{Operational reliability and cost}
API waiting can dominate short classification responses. In the GPT-5.6 preflight, a completed request took approximately 277 seconds, with the native timing record attributing approximately 275 seconds to queuing and approximately 1.4 seconds to the first model token. Such a delay should not be interpreted as evidence of poor species recognition.

The final client uses queue-aware Responses streaming with a 300-second socket-inactivity timeout. Confirmed native activity and queue heartbeats keep the same request alive instead of triggering a duplicate accepted request. This local transport change does not change the native prompt, image, or generation settings; a contract test checks that equivalence. Earlier buffered-transport failures remain in an audit. We record request latency and API-reported token usage, but monetary costs are unavailable. Latency includes provider queues and network effects and is not a controlled measurement of model computation alone.

\subsection{Fixed BioCLIP baseline}
BioCLIP uses the publicly released ViT-B/16 checkpoint, pinned to the immutable revision recorded in the public metadata. The checkpoint is frozen, no new weights are fitted, and the encoder runs on CPU with its standard 224-pixel preprocessing. Text prompts use a fixed ``a photo of [name]'' template. Choice predictions select the highest cosine similarity among the same candidates presented to VLMs.

The free-name baseline retrieves from the full official 2017 species-name pool, supplemented with standardized species candidates. It is consequently a closed-vocabulary zero-shot classifier, not an unrestricted name generator. The image crop and answer-space differences must be considered when comparing it with the VLM free-name condition. Shared text precomputation and reused image embeddings also make its per-question timing different from a fresh API request.

\section{Evaluation Metrics}
For a task set $\mathcal{D}$ with $N$ reference labels, strict normalized accuracy is
\begin{equation}
 \mathrm{Acc}=\frac{1}{N}\sum_{i=1}^{N}\mathbf{1}[\nu(\hat y_i)=y_i],
\end{equation}
where $\nu$ is the frozen name-normalization or option-letter rule. Free names are matched against accepted scientific names, documented synonyms, and known English common names. A genus-only reply is incorrect at species level. Multiple guesses are not credited as a top-one answer. Unresolved replies are retained in the raw outputs rather than judged by another LLM. Choice answers require one valid option letter, allowing a trailing period or parenthesis.

The group macro-average is
\begin{equation}
 \mathrm{MacroAcc}=\frac{1}{G}\sum_{g=1}^{G}\mathrm{Acc}_g,\qquad G=10.
\end{equation}
Because the complete main set has equal group sizes, its overall and group macro-average accuracies coincide. We also report group- and species-specific outcomes, valid-response coverage, and normalization diagnostics. Species-level results are descriptive because only five photographs are available per species.

Uniform random guessing yields expected choice accuracy $1/K$: 50\%, 25\%, and 12.5\% for two, four, and eight options. Every rank condition has a 25\% chance reference. We do not assign an arbitrary chance rate to unrestricted name generation.

Confidence intervals use 2,000 bootstrap replicates, resampling species clusters within biological groups. This recognizes that five photographs of the same species are not five independent sampled species. The matched-image structure is retained when comparing formats and ranks. An incomplete matrix is explicitly marked and is not used to manufacture a final population-level comparison.

\input{results}
\FloatBarrier

\section{Discussion}
The response-format comparison jointly reflects visual discrimination, retrieval of a species name, and the information supplied by candidates. A choice list can reveal the relevant taxonomic neighborhood and reduce the answer space, so an improvement over free-name generation does not establish an equivalent improvement in unrestricted field identification. Conversely, adding candidates introduces distractors, but individual outcomes need not be monotonic because name comparisons and sampled model replies can change.

The rank experiment evaluates increasingly coarse labels using a constant four-choice format. Its outcomes are useful for describing the practical specificity of a model's identification. However, coarse candidate sets can differ substantially in biological distance and visual heterogeneity. We therefore avoid treating every rank difference as an isolated measurement of hierarchical biological knowledge.

The non-generative baseline addresses whether the task requires a generative model at all. BioCLIP may exploit a specialized biological representation and a known label pool, while general-purpose VLMs expose a flexible language interface. A higher score in one setting would describe the complete tested system and task construction, not prove that generation is intrinsically necessary or superior.

\section{Limitations}
The photographs are public, and pretraining overlap cannot be excluded for proprietary models or BioCLIP. The experiment is not a test of strictly unseen species. Its convenience sample contains only six species per group and cannot support general claims that an entire biological group, or a particular species, is intrinsically easier or harder to identify.

Community-supported labels can use context that is absent from a single frame. No additional expert answerability screening or separately labeled unanswerable challenge set is included. Label-based errors can therefore reflect missing visual information as well as recognition or naming failures. Visible text or other image cues are also part of the unfiltered source photographs.

Taxonomy and synonym normalization depend on a frozen reference snapshot. Unrecognized alternative names and output-format failures can affect strict accuracy. The raw replies and source references are published to make those decisions auditable. Provider-side model versions, presets, sampling defaults, and queue conditions are not fully controlled by the experiment, and one delivered completion per task does not quantify all response variability.

Finally, the original release terms prohibit redistribution of source photographs. Public artifacts therefore contain the frozen identities, labels, questions, replies, and acquisition code rather than another hosted copy of the images. This access constraint does not justify replacing selected photographs or concealing incomplete extraction.
The photographs in the introductory diagrams are separately licensed Commons illustrations. They explain the task and taxon coverage and do not enter the evaluated query set or the reported accuracy denominators.

\section{Conclusion}
\input{conclusion}

\section*{Code, Data, and AI Assistance}
Code is available at \url{https://github.com/SiYuanJasperMa/cross-taxon-species-bench}. Frozen metadata and outputs are available at \url{https://huggingface.co/datasets/HuggingFriends/inat2017-cross-taxon-300}. Model replies, failures, and source hashes support deterministic rescoring of archived results. Fresh API replies may differ because remote model deployments and sampling are not immutable.

TRAE assisted with implementation, verification, experiment execution, and drafting. The evaluated model replies are archived independently of the assistant used to construct the project. The student should review the final claims and report their actual contribution when submitting the coursework.

\bibliographystyle{icml2026}
\bibliography{references}
\clearpage\onecolumn\appendix\input{inventory}
\IfFileExists{photo_credits.tex}{\input{photo_credits}}{}
\end{document}
'''
BIB=r'''@inproceedings{inat2018,
 author={Van Horn, Grant and Mac Aodha, Oisin and Song, Yang and Cui, Yin and Sun, Chen and Shepard, Alex and Adam, Hartwig and Perona, Pietro and Belongie, Serge},
 title={The iNaturalist Species Classification and Detection Dataset},
 booktitle={Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition},year={2018},url={https://arxiv.org/abs/1707.06642}}
@inproceedings{bioclip2024,
 author={Stevens, Samuel and Wu, Jiaman and Thompson, Matthew J. and Campolongo, Elizabeth G. and Song, Chan Hee and Carlyn, David Edward and Dong, Li and Dahdul, Wasila M. and Stewart, Charles and Berger-Wolf, Tanya and Chao, Wei-Lun and Su, Yu},
 title={{BioCLIP}: A Vision Foundation Model for the Tree of Life},
 booktitle={Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition},year={2024},url={https://arxiv.org/abs/2311.18803}}
@misc{realbirdid2026,
 author={Lawrence, Logan and Chasmai, Mustafa and Daroya, Rangel and Liu, Wuao and Jeong, Seoyun and Sun, Aaron and Hamilton, Max and Delattre, Fabien and Saha, Oindrila and Maji, Subhransu and Van Horn, Grant},
 title={{RealBirdID}: Benchmarking Bird Species Identification in the Era of MLLMs},year={2026},howpublished={arXiv:2603.27033},url={https://arxiv.org/abs/2603.27033}}
'''
if __name__=='__main__':main()
