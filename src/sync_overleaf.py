"""Install the measured manuscript as the main Overleaf paper.

The existing project is used as an ICML template. Original content is backed up
outside the checkout before it is removed; publishing is a separate Git action.
"""
import argparse
import shutil
import subprocess
import tarfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--checkout', type=Path, required=True)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--replace-original', action='store_true')
    args = parser.parse_args()
    checkout, source = args.checkout.resolve(), args.source.resolve()
    if not (checkout / '.git').exists():
        raise RuntimeError('The target must be the authenticated Overleaf checkout')
    required = ['main.tex', 'abstract.tex', 'results.tex', 'inventory.tex', 'conclusion.tex', 'references.bib', 'photo_credits.tex', 'execution.tex', 'detail_tables.tex']
    missing = [name for name in required if not (source / name).exists()]
    if missing:
        raise RuntimeError('Manuscript source is incomplete: '+', '.join(missing))
    if args.replace_original:
        original = subprocess.check_output(
            ['git', 'ls-tree', '-r', '--name-only', '5fec73c'],
            cwd=checkout, text=True).splitlines()
        backup = checkout.parent / 'species-vision-pixelworld-template-backup.tar.gz'
        if not backup.exists():
            with tarfile.open(backup, 'w:gz') as archive:
                for name in original:
                    file = checkout / name
                    if file.exists():
                        archive.add(file, arcname=name)
        for name in original:
            file = checkout / name
            if file.suffix not in ['.sty', '.bst', '.cls'] and name != '.gitignore':
                if file.is_file():
                    file.unlink()
    dest = checkout / 'species_report'
    dest.mkdir(exist_ok=True)
    for name in ['abstract.tex', 'results.tex', 'inventory.tex', 'conclusion.tex', 'references.bib', 'photo_credits.tex', 'execution.tex', 'detail_tables.tex']:
        shutil.copyfile(source / name, dest / name)
    for section in ['results.tex', 'detail_tables.tex']:
        content = (dest / section).read_text()
        (dest / section).write_text(content.replace('{figures/', '{species_report/figures/'))
    shutil.copytree(source / 'figures', dest / 'figures', dirs_exist_ok=True)
    text = (source / 'main.tex').read_text()
    for name in ['abstract', 'results', 'inventory', 'conclusion', 'photo_credits', 'execution', 'detail_tables']:
        text = text.replace('\\input{' + name + '}', '\\input{species_report/' + name + '}')
    text = text.replace('\\bibliography{references}', '\\bibliography{species_report/references}')
    text = text.replace('{figures/', '{species_report/figures/')
    text = text.replace('{photo_credits.tex}', '{species_report/photo_credits.tex}')
    text = text.replace('{execution.tex}', '{species_report/execution.tex}')
    text = text.replace('{detail_tables.tex}', '{species_report/detail_tables.tex}')
    (checkout / 'main.tex').write_text(text)
    for name in ['example_paper.tex', 'species_report.tex']:
        (checkout / name).write_text('\\input{main.tex}\n')
    legacy_main = dest / 'main.tex'
    if legacy_main.exists():
        legacy_main.unlink()
    for file in source.glob('*'):
        if file.suffix in ['.sty', '.bst']:
            shutil.copyfile(file, checkout / file.name)
    (checkout / 'DRAFT_STATUS.md').write_text(
        '# Cross-Taxon Species Identification\n\n'
        'Main document: `main.tex` (`example_paper.tex` also includes it).\n'
        'The original ICML layout is retained; all paper text and results concern '
        'the species-recognition benchmark. Current coverage is reported explicitly '
        'in the abstract and results. Original template content is backed up locally '
        'and remains available in Git history.\n')
    print('Overleaf main manuscript installed:', checkout / 'main.tex')


if __name__ == '__main__':
    main()
