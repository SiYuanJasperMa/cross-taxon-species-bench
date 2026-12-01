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
    for name in ['abstract.tex', 'results.tex', 'inventory.tex', 'references.bib']:
        shutil.copyfile(source / name, dest / name)
    results = (dest / 'results.tex').read_text()
    (dest / 'results.tex').write_text(results.replace('{figures/', '{species_report/figures/'))
    shutil.copytree(source / 'figures', dest / 'figures', dirs_exist_ok=True)
    text = (source / 'main.tex').read_text()
    for name in ['abstract', 'results', 'inventory']:
        text = text.replace('\\input{' + name + '}', '\\input{species_report/' + name + '}')
    text = text.replace('\\bibliography{references}', '\\bibliography{species_report/references}')
    (checkout / 'main.tex').write_text(text)
    for name in ['example_paper.tex', 'species_report.tex']:
        (checkout / name).write_text('\\input{main.tex}\n')
    # Retain old custom entry paths as aliases, without a second manuscript.
    (dest / 'main.tex').write_text('\\input{main.tex}\n')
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
