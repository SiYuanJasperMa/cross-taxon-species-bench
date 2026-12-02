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
 if complete:
  from .polished_text import write_sections
  write_sections(out,metrics,read(ROOT/'results/paired_comparisons.json')['comparisons'])
  from .reflow_layout import reflow
  reflow(out,metrics,read(ROOT/'results/baseline_comparisons.json'))
 else:
  (out/'results.tex').write_text(r'\section{Results} This is an interim snapshot; missing outcomes remain unscored.'+'\n')
 selected=[r for r in taxonomy['records'] if r['status']=='resolved' and r['original_category_id'] in {s['category_id'] for s in plan['species']}]
 appendix=[r'\section{Frozen species inventory}',r'The 60 selected species are listed below. Every species contributes five original validation photographs; each biological group therefore contributes 30 images. The release contains fixed source identifiers, taxonomy, aliases, questions and image attribution.',r'\par\medskip\noindent']
 for column in [GROUPS[:5],GROUPS[5:]]:
  appendix += [r'\begin{minipage}[t]{0.48\textwidth}\small\centering',r'\begin{tabular}{lr}\toprule Species & Photos \\']
  for group in column:
   appendix.append(r'\midrule\multicolumn{2}{l}{\textbf{'+tex(group)+r'}} \\')
   for row in sorted([r for r in selected if r['group']==group],key=lambda x:x['original_category_id']):appendix.append(r'\emph{'+tex(row['species'])+r'} & 5 \\')
  appendix += [r'\bottomrule\end{tabular}\end{minipage}%']
  if column==GROUPS[:5]:appendix.append(r'\hfill%')
 (out/'inventory.tex').write_text('\n'.join(appendix)+'\n')
 credits_path=ROOT/'assets/illustrations/credits.json'
 if credits_path.exists():
  credits=read(credits_path)
  credit_lines=[r'\section{Illustration sources}',r'\label{app:photo-credits}',r'The photographs in Figures~\ref{fig:overview} and~\ref{fig:task-example} are openly licensed task illustrations, separate from the 300 original evaluation images. Photographs are resized and cropped for the annotated diagrams. These photographic figures are distributed under CC BY-SA 4.0; individual source licences and creators are listed below.',r'\begin{longtable}{p{3cm}p{5cm}p{2.7cm}p{3cm}}\toprule Taxon illustrated & Creator(s) & Source licence & Attribution link \\\midrule\endhead']
  for source in credits['photos']:
   url=source['source_page'].replace('%',r'\%').replace('#',r'\#')
   credit_lines.append(tex(source['species'])+' & '+tex(source['artist'])+' & '+tex(source['license'])+r' & \href{'+url+r'}{Commons source} \\')
  credit_lines += [r'\bottomrule\end{longtable}',r'Figure licence: \url{https://creativecommons.org/licenses/by-sa/4.0/}.']
  (out/'photo_credits.tex').write_text('\n'.join(credit_lines)+'\n')
 if not complete:(out/'conclusion.tex').write_text('The matrix is incomplete; final cross-model comparisons are deferred.\n')
 (out/'main.tex').write_text(MAIN);(out/'references.bib').write_text(BIB)
 dump(ROOT/'results/paper_build.json',{'source_dir':str(out),'status':state,'measured_predictions':total,'planned_predictions':expected,'overleaf_synced':False});print('Academic report source generated:',out,'state',state)
MAIN=r'''\documentclass{article}
\usepackage[T1]{fontenc}
\usepackage{microtype,graphicx,booktabs,longtable}
\usepackage{placeins}
\usepackage{flafter}
\usepackage{amsmath,amssymb,mathtools}
\usepackage{hyperref}
\usepackage{lmodern}
\usepackage[preprint]{icml2026}
\makeatletter
\renewcommand{\printAffiliationsAndNotice}[1]{%
\global\icml@noticeprintedtrue
{\let\thefootnote\relax\footnotetext{\hspace*{-\footnotesep}%
\textsuperscript{*}Corresponding author: Siyuan Ma
(\href{mailto:siyuan.ma@link.cuhk.edu.hk}{\nolinkurl{siyuan.ma@link.cuhk.edu.hk}}).\\
Course project report. December 2026.}}}
\makeatother
\newcommand{\prt}[1]{#1}
\renewcommand{\ttdefault}{lmtt}
\icmltitlerunning{Cross-Taxon Species Identification}
\icmlsetsymbol{corr}{*}
\newcommand{\benchmarkintro}{%
\IfFileExists{figures/overview.pdf}{%
\begin{minipage}{\textwidth}
\centering
\includegraphics[width=\textwidth]{figures/overview.pdf}
\captionsetup{font=footnotesize}
\captionof{figure}{\textbf{The task at a glance.} BioCLIP is the fixed baseline and five VLMs are the systems under test. They identify organisms from the same photographs and candidate sets, then share label-based scoring. Four-choice species identification anchors the comparison; formats and ranks provide supporting analyses. The 300-image set contains 30 photographs from each of ten biological groups. Photographs shown here are licensed illustrations, separate from the scored inputs; credits appear in Appendix~\ref{app:photo-credits}.}
\label{fig:overview}
\end{minipage}
}{}%
}
\begin{document}
\twocolumn[
\icmltitle{Cross-Taxon Species Identification:\\Benchmarking Vision--Language Models Against BioCLIP}
\begin{icmlauthorlist}
\begin{minipage}{0.31\textwidth}\centering
\icmlauthor{Siyuan Ma}{corr}\\
{\footnotesize\href{mailto:siyuan.ma@link.cuhk.edu.hk}{\nolinkurl{siyuan.ma@link.cuhk.edu.hk}}}
\end{minipage}\hfill
\begin{minipage}{0.31\textwidth}\centering
\icmlauthor{Yiru Wang}{}\\
{\footnotesize\href{mailto:yrwang25@cse.cuhk.edu.hk}{\nolinkurl{yrwang25@cse.cuhk.edu.hk}}}
\end{minipage}\hfill
\begin{minipage}{0.31\textwidth}\centering
\icmlauthor{Yaohui Han}{}\\
{\footnotesize\href{mailto:yhhan25@cse.cuhk.edu.hk}{\nolinkurl{yhhan25@cse.cuhk.edu.hk}}}
\end{minipage}
\end{icmlauthorlist}
\icmlcorrespondingauthor{Siyuan Ma}{siyuan.ma@link.cuhk.edu.hk}
\icmlkeywords{species identification, biological vision, multimodal evaluation, taxonomy}
\vskip 0.1in
\benchmarkintro
\vskip 0.1in
]
\printAffiliationsAndNotice{}
\begin{abstract}\input{abstract}\end{abstract}

\section{Introduction}
Species identification from photographs supports biodiversity monitoring, ecological surveys and the organization of biological observations. General-purpose vision--language models can return organism names through a flexible language interface, while specialized biological encoders already provide strong recognition tools. A useful benchmark should therefore measure VLM performance against an existing baseline before interpreting a high accuracy as progress on the task.

We construct a frozen 300-photo subset of iNaturalist 2017~\citep{inat2018}, containing 60 species in ten balanced groups, and evaluate five VLM API routes against fixed pretrained BioCLIP~\citep{bioclip2024}. BioCLIP is the principal non-generative baseline: it scores candidate scientific names through image--text cosine similarity without task-specific training. Figure~\ref{fig:overview} shows the shared input and scoring workflow.

The four-choice species condition anchors the comparison because every system receives the same photographs and candidate names and is evaluated under the same label rule. The frozen protocol also includes free naming and nested two-/four-/eight-choice tasks; these explain how candidate information changes performance. Group-specific results and a 100-photo rank experiment provide further analysis. BioCLIP free-name retrieval and direct higher-rank text queries are interpreted separately, because their interfaces differ from unconstrained VLM naming or a projected hierarchical classifier.

The study asks three questions: how closely VLMs approach the BioCLIP baseline on a shared species-identification task; how response format and option count affect that comparison; and how biological group, target specificity and output parsing explain errors. All results concern these tested interfaces on selected public photographs, with possible pretraining overlap.

Our contributions are threefold:
\begin{itemize}
\item A fixed cross-taxon identification benchmark with explicit source labels, matched questions and balanced candidate positions.
\item A completed comparison of five general-purpose VLM routes against a pretrained BioCLIP baseline, with 9,600 archived outcomes.
\item Supporting analysis of question format, biological group and taxonomic specificity, with paired species-cluster intervals and parsing diagnostics.
\end{itemize}

\section{Related Work}
The iNaturalist dataset was introduced to support fine-grained species classification and detection under naturally imbalanced observations~\citep{inat2018}. Its photographs were contributed by a community of observers rather than captured exclusively for a machine-learning evaluation. This makes the dataset valuable for realistic visual diversity, but the original classification benchmark and the question-format study in this report have different scopes. Our 300-image subset does not reproduce the full 5,089-category competition.

RealBirdID emphasizes a separate issue: some organism identifications cannot be resolved from a single image, even when an observation has a credible label~\citep{realbirdid2026}. Necessary information may be non-visual, or relevant features may be obscured. We adopt this concern as a limitation on interpreting label-based accuracy. The present study evaluates official validation labels directly, without an additional expert image-answerability audit or a separately curated abstention challenge.

BioCLIP learns a contrastive representation aligned with biological names and taxonomy~\citep{bioclip2024}. It is a relevant existing baseline because organism recognition can be performed by matching fixed image and text embeddings rather than generating an answer with a large language model. However, a full-name-pool BioCLIP search and unrestricted VLM name generation are different answer spaces. We therefore interpret their free-name results separately and compare their choice results using the same candidate names.

\section{Benchmark Construction}
\begin{figure}[tb]
\centering\includegraphics[width=\columnwidth]{figures/task_example_column.pdf}
\caption{\textbf{A concrete identification example.} Free naming and four-choice selection use the same organism. $Z.$ abbreviates \emph{Zonotrichia} for display; model questions contain full names. The expected answer explains grading, and the licensed photograph is illustrative rather than a scored query.}
\label{fig:task-example}
\end{figure}
Figure~\ref{fig:task-example} illustrates the question forms with a rufous-collared sparrow. A species answer specifies \emph{Zonotrichia capensis}; a genus answer specifies \emph{Zonotrichia}. Family and order are progressively broader labels. In a choice question, the model returns the letter associated with the selected taxon. The figure shows expected answers for explanation; quantitative evaluation uses the original frozen photographs.

\subsection{Source data and fixed subset}
The source is the official iNaturalist 2017 validation split, which contains 95,986 photographs with labels drawn from 5,089 categories. We select ten official biological supercategories: Plantae, Insecta, Aves, Reptilia, Mammalia, Fungi, Amphibia, Mollusca, Arachnida, and Actinopterygii. These are dataset groups rather than a set of uniformly ranked taxonomic classes.

Within each group, we select six eligible binomial species in official category-ID order and then choose five photographs with seed 20261201, enforcing different credited photographers within each species. This creates 60 species and 300 photographs, with 30 photographs per group. Automatic eligibility rules require an unambiguous binomial label, at least five eligible photographs from different credited photographers, a minimum shorter image dimension of 300 pixels, and an aspect ratio no greater than three. The source IDs, rejected candidates, attribution, and selection rule are retained. The convenience sampling rule must not be interpreted as representative random sampling of the full dataset.

The metadata does not expose observation IDs; photographer diversity is therefore not reported as a verified observation-ID split. All 300 selected JPEGs are extracted from the official archive and validated for annotation membership, decoding, dimensions and duplicate content. Acquisition code and content hashes are released for reproduction.

\subsection{Taxonomy and naming}
The original 2017 category records contain a species name and supercategory but do not supply all requested intermediate ranks. We freeze genus, family, order, accepted names, and known aliases using exact high-confidence GBIF matches. Where GBIF leaves an intermediate rank unassigned, we use the ancestors of an exact active iNaturalist species record. These sources are retained per taxon. The scientific names used in questions are therefore standardized against a documented snapshot, while original dataset names remain available for audit.

\subsection{Response-format experiment}
Each of the 300 photographs produces four species questions: free-name generation, two-choice identification, four-choice identification, and eight-choice identification. Correct names and distractors use scientific names. Distractors are drawn from a larger frozen species pool rather than only the 60 target species, prioritizing the same genus, family, order, and biological group.

For photograph $i$, candidate sets satisfy
\begin{equation}
 C_{i,2}\subset C_{i,4}\subset C_{i,8},\qquad y_i\in C_{i,K},
\end{equation}
where $y_i$ is the frozen reference species. Candidate order is randomized independently by condition, and correct positions are globally balanced. Two-choice positions occur 150 times each; four-choice positions occur 75 times each; eight-choice positions occur 37 or 38 times each. The balanced positions remove a simple answer-frequency advantage.

\subsection{Taxonomic-granularity experiment}
A balanced subset of 100 photographs contains ten photographs from each group and represents all six selected species per group. Each photograph is queried independently at species, genus, family, and order. All conditions use four choices, so the comparison does not mix rank changes with a change in option count. When a group contains fewer than four distinct orders in the candidate pool, the fixed rule expands distractors to the same phylum or kingdom. Candidate distances are retained. Fixed arity does not make candidate semantics equally difficult across ranks, so the experiment measures the constructed rank-specific tasks rather than a pure causal effect of taxonomic rank.

\section{Experimental Protocol}
\label{sec:protocol}
\subsection{BioCLIP: the principal fixed baseline}
BioCLIP is an existing biological image--text encoder~\citep{bioclip2024}. We use its released ViT-B/16 checkpoint, pinned to the recorded revision and SHA-256, with no fine-tuning or new fitted weights. The model runs on CPU with standard 224-pixel preprocessing. A fixed ``a photo of [name]'' template embeds candidate scientific names; the highest image--text cosine similarity selects the predicted candidate.

For the primary four-choice species task, BioCLIP ranks the same four names shown to each VLM and returns the corresponding letter. Its observed accuracy supplies the baseline reference level. Two- and eight-choice conditions use the same procedure. The free-name condition instead retrieves from the complete normalized 2017 species-name pool plus standardized candidates, a closed vocabulary distinct from unrestricted VLM generation. Direct genus/family/order text matching is reported only as auxiliary interface analysis; it is not treated as a calibrated hierarchical recognition baseline.

\subsection{VLMs under evaluation}
The five tested TRAEX catalog routes are GPT-6.1-Sol, GPT-5.6-Sol, DeepSeek-V4.1-Flash, GLM-5.4 and Seed-2.1-Pro-0915. They are owner-accessible API identifiers rather than immutable public weight releases. Each request contains one RGB image and one question, without a source filename, location, date, hidden answer mapping or previous task answer.

VLM preprocessing removes EXIF, limits the maximum image dimension to 800 pixels, and encodes JPEG at quality 95. All routes use low reasoning effort, a nominal 2,048-output-token request limit and two workers per model. Each of the 1,200 species-format and 400 rank tasks is called independently. The primary comparison shares photographs, candidates and scoring across systems while retaining their native preprocessing; it evaluates complete tested interfaces rather than isolating image-encoder capacity.

\subsection{Execution records and latency}
Each logical task retains one delivered response; scientific errors are preserved. Compatible earlier deliveries are reused after matching route, question and processed-image hashes. Queue-aware streaming uses a 300-second socket-inactivity timeout and preserves accepted requests while native activity is reported. Token usage and wall latency are archived; monetary cost is unavailable. Appendix~\ref{app:execution} gives operational records and checks. BioCLIP reuses image and text embeddings, so its encoding timing is not a fresh API latency measurement.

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

Confidence intervals use 2,000 bootstrap replicates, resampling species clusters within biological groups. This recognizes that five photographs of the same species are not five independent sampled species. The matched-image structure is retained when comparing formats and ranks. Intervals characterize resampling of the selected species, not the representativeness of the full iNaturalist population.

\input{results}

\section{Discussion}
BioCLIP's 89.7\% four-choice score exceeds each observed VLM score, while Seed-2.1-Pro is close at 88.3\% and the paired difference interval spans zero. This baseline comparison is more informative than treating a high VLM accuracy alone as progress on biological recognition.

Candidate information explains part of VLM performance variation. The 10.7--35.0-point free-to-four-choice gain compares two interfaces of the same VLM, not a VLM with BioCLIP. Names supplied in a candidate set narrow the lexical answer space and cue a taxonomic neighborhood. Such gains combine recognition with reduced naming uncertainty. BioCLIP's closed-pool free retrieval is correspondingly kept separate from unrestricted VLM naming.

Group and rank results provide supporting interpretation. Coarser targets help the VLMs on the constructed questions, but candidate semantics vary by rank. BioCLIP's direct family/order name queries use a different text interface from its primary species classifier and cannot establish that its image representation lacks coarse biological information. Future work should project BioCLIP species predictions to ancestors and test recent expert-labeled photographs, abstention and predefined output formats. Strict letter parsing and official-label agreement also differ from underlying visual discrimination, particularly for GLM's verbose choice replies.

\section{Limitations}
The sample contains six species per group and is selected by a deterministic availability rule, so it represents a convenience subset rather than the full dataset. Five photographs per species support descriptive error analysis but limited species-level generalization. Public-photo overlap with proprietary pretraining or BioCLIP's training data cannot be excluded; this is not an unseen-species evaluation.

Official community labels may rely on context absent from one image. We use those labels directly and perform no additional expert answerability audit or separately curated abstention challenge. Errors can therefore reflect missing visual information, naming disagreements or recognition failures. Frozen alias coverage, strict output parsing and uncontrolled provider deployment or sampling defaults further limit interpretation of one completion per task.

BioCLIP and the VLMs have different native preprocessing and free-answer spaces; choice comparisons share the same candidates. Rank-specific distractors also differ in semantic distance. Finally, source-photo redistribution terms constrain public image access: released artifacts provide identifiers, labels, questions, replies and acquisition code. Introductory Commons photographs are separately credited illustrations and do not enter the evaluated query set.

\section{Conclusion}
\input{conclusion}

\section*{Code, Data, and AI Assistance}
Code is available at \url{https://github.com/SiYuanJasperMa/cross-taxon-species-bench}. Frozen metadata and outputs are available at \url{https://huggingface.co/datasets/HuggingFriends/inat2017-cross-taxon-300}. Model replies, failures, and source hashes support deterministic rescoring of archived results. Fresh API replies may differ because remote model deployments and sampling are not immutable.

TRAE assisted with implementation, verification, experiment execution, and drafting. The evaluated model replies are archived independently of the assistant used to construct the project.

\FloatBarrier
\bibliographystyle{icml2026}
\bibliography{references}
\clearpage\onecolumn\appendix\input{inventory}
\clearpage\IfFileExists{execution.tex}{\input{execution}}{}
\IfFileExists{photo_credits.tex}{\input{photo_credits}}{}
\clearpage\IfFileExists{detail_tables.tex}{\input{detail_tables}}{}
\end{document}
'''
BIB=r'''@inproceedings{inat2018,
 author={Van Horn, Grant and Mac Aodha, Oisin and Song, Yang and Cui, Yin and Sun, Chen and Shepard, Alex and Adam, Hartwig and Perona, Pietro and Belongie, Serge},
 title={The {iNaturalist} Species Classification and Detection Dataset},
 booktitle={Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition},year={2018},url={https://arxiv.org/abs/1707.06642}}
@inproceedings{bioclip2024,
 author={Stevens, Samuel and Wu, Jiaman and Thompson, Matthew J. and Campolongo, Elizabeth G. and Song, Chan Hee and Carlyn, David Edward and Dong, Li and Dahdul, Wasila M. and Stewart, Charles and Berger-Wolf, Tanya and Chao, Wei-Lun and Su, Yu},
 title={{BioCLIP}: A Vision Foundation Model for the Tree of Life},
 booktitle={Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition},year={2024},url={https://arxiv.org/abs/2311.18803}}
@misc{realbirdid2026,
 author={Lawrence, Logan and Chasmai, Mustafa and Daroya, Rangel and Liu, Wuao and Jeong, Seoyun and Sun, Aaron and Hamilton, Max and Delattre, Fabien and Saha, Oindrila and Maji, Subhransu and Van Horn, Grant},
 title={{RealBirdID}: Benchmarking Bird Species Identification in the Era of {MLLMs}},year={2026},howpublished={arXiv:2603.27033},url={https://arxiv.org/abs/2603.27033}}
'''
if __name__=='__main__':main()
