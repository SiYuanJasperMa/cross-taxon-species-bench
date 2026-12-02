"""Interleave compact main-paper evidence and retain detailed tables in the appendix."""
from .visual_style import SHORT_NAMES
import re


def reflow(out, metrics, baseline):
    text=(out/'results.tex').read_text()
    detail=[r'\section{Detailed condition-level results}',r'\label{app:detail-results}',
            r'These tables retain the complete condition-level accuracies and paired intervals underlying the main-paper figures. The main comparison uses 300 photographs per system; the rank subset uses 100 photographs.']
    table_pattern=re.escape(r'\begin{table*}')+r'.*?'+re.escape(r'\end{table*}')
    tables=list(re.finditer(table_pattern,text,re.S))
    for table in reversed(tables):
        value=table.group(0)
        match=re.search(re.escape(r'\label{')+r'([^}]+)\}',value)
        if not match:continue
        label=match.group(1)
        if label=='tab:baseline':
            detail.insert(3,value.replace('tab:baseline','tab:baseline-full'))
            rows=[r'\begin{table}[tb]\centering\small',
                  r'\caption{\textbf{Primary four-choice comparison.} Accuracy on 300 shared photographs. $\Delta$ is VLM minus BioCLIP in percentage points, calculated before rounding. Paired intervals appear in Figure~\ref{fig:baseline}.}\label{tab:baseline}',
                  r'\begin{tabular}{lrr}\toprule System & Acc. (\%) & $\Delta$ \\\midrule',
                  r'\textbf{BioCLIP baseline} & \textbf{89.7} & --- \\\midrule']
            for model,row in baseline['comparisons'].items():
                rows.append(SHORT_NAMES[model]+f" & {100*row['accuracy']:.1f} & {100*row['vlm_minus_baseline']:+.1f}"+r' \\')
            rows += [r'\bottomrule\end{tabular}\end{table}']
            text=text[:table.start()]+'\n'.join(rows)+text[table.end():]
        elif label in ['tab:formats','tab:paired','tab:ranks','tab:errors']:
            detail.insert(3,value)
            text=text[:table.start()]+text[table.end():]
    figure_pattern=re.escape(r'\begin{figure*}')+r'.*?'+re.escape(r'\end{figure*}')
    for figure in reversed(list(re.finditer(figure_pattern,text,re.S))):
        val=figure.group(0)
        if r'\label{fig:baseline}' in val:
            new=r'\begin{figure}[tb]\centering\includegraphics[width=\columnwidth]{figures/baseline_gap.pdf}\caption{\textbf{Paired differences against BioCLIP.} Dots are VLM minus baseline accuracy; whiskers are 95\% species-cluster intervals over the same 300 photographs. Zero denotes the baseline reference.}\label{fig:baseline}\end{figure}'
            text=text[:figure.start()]+new+text[figure.end():]
        elif r'\label{fig:ranks}' in val:
            detail.append(val.replace('fig:ranks','fig:ranks-full').replace(r'\begin{figure*}[t]',r'\begin{figure}[htbp]').replace(r'\end{figure*}',r'\end{figure}'))
            new=r'\begin{figure}[tb]\centering\includegraphics[width=\columnwidth]{figures/rank_vlms_column.pdf}\caption{\textbf{VLM taxonomic specificity.} Five VLMs answer independent four-choice questions on the same 100 photographs. Rank-specific candidate semantics differ; full values and auxiliary BioCLIP direct-text queries are in Appendix~\ref{app:detail-results}.}\label{fig:ranks}\end{figure}'
            text=text[:figure.start()]+new+text[figure.end():]
    text=text.replace(r'Table~\ref{tab:formats} and Figure~\ref{fig:formats}',r'Figure~\ref{fig:formats}, with full values in Appendix Table~\ref{tab:formats},')
    text=text.replace(r'Table~\ref{tab:ranks} and Figure~\ref{fig:ranks}',r'Figure~\ref{fig:ranks}, with full values in Appendix Table~\ref{tab:ranks},')
    text=text.replace(r'Table~\ref{tab:paired} preserves',r'Appendix Table~\ref{tab:paired} preserves')
    text=text.replace(r'Table~\ref{tab:errors} illustrates',r'Appendix Table~\ref{tab:errors} illustrates')
    (out/'results.tex').write_text(text.rstrip()+'\n')
    supplement='\n\n'.join(detail)
    supplement=supplement.replace(r'\begin{table*}[t]',r'\begin{table}[htbp]').replace(r'\end{table*}',r'\end{table}')
    # Appendix is one column, so text-width notes and full tables remain readable.
    (out/'detail_tables.tex').write_text(supplement+'\n')
