"""Illustrate the task with credited Commons photos, separate from scored inputs."""
from .common import ROOT, read
from collections import Counter
from pathlib import Path
import json
import os
import hashlib
import gc

os.environ.setdefault('MPLCONFIGDIR', '/tmp/species-vision-mpl')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
from PIL import Image, ImageOps

KEYS = ['bird', 'mammal', 'insect', 'amphibian', 'plant', 'fungus']
LABELS = ['Bird', 'Mammal', 'Insect', 'Amphibian', 'Plant', 'Fungus']
GROUPS = ['Plantae', 'Insecta', 'Aves', 'Reptilia', 'Mammalia', 'Fungi',
          'Amphibia', 'Mollusca', 'Arachnida', 'Actinopterygii']
GROUP_LABELS = ['Plants', 'Insects', 'Birds', 'Reptiles', 'Mammals', 'Fungi',
                'Amphibians', 'Molluscs', 'Arachnids', 'Ray-finned fish']
COLORS = ['#508a57', '#e8ae42', '#5d88c0', '#689486', '#a98467', '#aa79b0',
          '#76b46f', '#d9907c', '#a687a8', '#68abbc']
INK, MUTED = '#193346', '#54697b'


def canvas(width, height):
    fig = plt.figure(figsize=(width, height), facecolor='white')
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis('off')
    return fig, ax


def box(ax, x, y, w, h, color='#f2f5f8', edge='#d5e0e7'):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.006,rounding_size=0.014',
                               facecolor=color, edgecolor=edge, linewidth=1))


def text(ax, x, y, value, size=16, bold=False, color=INK, **kwargs):
    ax.text(x, y, value, fontsize=size, fontweight='bold' if bold else 'normal',
            color=color, va='top', **kwargs)


def photo(fig, key, x, y, w, h):
    if not (0 < w <= 1 and 0 < h <= 1):
        raise ValueError('Photo layout dimensions must be normalized figure fractions')
    path = ROOT/'assets/illustrations'/(key+'.png')
    with Image.open(path) as original:
        original = original.convert('RGB')
        if key == 'insect':
            image_width, image_height = original.size
            original = original.crop((int(image_width*.3), int(image_height*.23), int(image_width*.7), int(image_height*.63)))
        image = ImageOps.fit(original, (450, 450), method=Image.Resampling.LANCZOS)
    ax = fig.add_axes([x, y, w, h]); ax.imshow(image); ax.axis('off')


def arrow(ax, x1, x2, y):
    ax.annotate('', xy=(x2, y), xytext=(x1, y),
                arrowprops={'arrowstyle': '-|>', 'color': '#7f98aa', 'lw': 2.5,
                            'mutation_scale': 20})


def save(fig, name):
    out = ROOT/'results/figures'; out.mkdir(exist_ok=True)
    for extension in ['pdf', 'png']:
        fig.savefig(out/(name+'.'+extension), dpi=150, facecolor='white')
    plt.close(fig)


def build():
    sources = []
    for key in KEYS:
        src = read(ROOT/'assets/illustrations'/(key+'.source.json'))
        path = ROOT/'assets/illustrations'/src['file']
        if hashlib.sha256(path.read_bytes()).hexdigest() != src['sha256']:
            raise RuntimeError('Illustration source changed: '+key)
        if not src['illustrative_only'] or src['is_benchmark_input']:
            raise RuntimeError('Illustrations must remain separate from scored inputs')
        sources.append(src)
    plan = read(ROOT/'data/private/source_plan.json')
    counts = Counter(row['group'] for row in plan['cases'])
    fig, ax = canvas(15, 7.2)
    panels = [(0.014, .214), (.264, .218), (.530, .199), (.778, .206)]
    for x, w in panels: box(ax, x, .485, w, .486)
    text(ax, .028, .948, '1  One natural photo', 18, True)
    photo(fig, 'bird', .032, .585, .177, .300)
    text(ax, .033, .55, 'Photo + question only', 15, True)
    text(ax, .033, .51, 'No source labels or location', 12, color=MUTED)

    text(ax, .278, .948, '2  Change the question', 18, True)
    box(ax, .279, .765, .188, .12, '#e7effa')
    text(ax, .292, .852, 'Primary: 4 choices', 17, True, '#2e5f98')
    text(ax, .292, .805, 'Shared candidate species', 13)
    box(ax, .279, .609, .188, .127, '#fff2d8')
    text(ax, .292, .706, 'Supporting formats', 16, True, '#956321')
    text(ax, .292, .657, 'Free name / 2 / 8 choices', 12)
    text(ax, .28, .577, 'Additional four-choice tasks:', 12, True)
    text(ax, .28, .542, 'species / genus / family / order', 12)
    text(ax, .28, .507, 'Each question is asked separately', 11, color=MUTED)

    text(ax, .544, .948, '3  Baseline vs. VLMs', 18, True)
    box(ax, .547, .765, .165, .12, '#e6f3e9')
    text(ax, .558, .854, 'BioCLIP baseline', 16, True, '#287748')
    text(ax, .558, .805, 'Fixed pretrained encoder', 12)
    text(ax, .548, .725, 'VLMs under evaluation', 14, True)
    text(ax, .548, .675, 'GPT-6.1 / GPT-5.6\nDeepSeek / GLM / Seed', 14, linespacing=1.5)
    text(ax, .548, .523, 'No new model training', 13, color=MUTED)

    text(ax, .792, .948, '4  Score the answer', 18, True)
    text(ax, .797, .865, 'Answer: name or letter', 14)
    box(ax, .795, .666, .169, .155, '#ffffff')
    text(ax, .807, .792, 'Example answer', 12, color=MUTED)
    text(ax, .807, .747, 'Zonotrichia capensis\n(or option B)', 15, fontstyle='italic')
    text(ax, .797, .637, 'Compare with reference taxon', 12, True)
    text(ax, .797, .587, 'Correct / incorrect', 17, True, '#287748')
    text(ax, .797, .547, 'Accuracy by format, group\nand taxonomic rank', 12, linespacing=1.25)
    for x1, x2 in [(.229, .259), (.483, .524), (.73, .772)]: arrow(ax, x1, x2, .744)

    text(ax, .023, .429, 'Biological diversity: examples of the taxa covered', 18, True)
    for i, (key, label) in enumerate(zip(KEYS, LABELS)):
        x = .022 + i*.076
        photo(fig, key, x, .189, .068, .164)
        text(ax, x+.034, .167, label, 12, ha='center')
    text(ax, .023, .104, 'Illustrative photos; not the scored benchmark inputs', 12, color=MUTED)

    text(ax, .527, .429, 'iNaturalist 2017: balanced subset', 18, True)
    pie = fig.add_axes([.526, .112, .14, .269])
    pie.pie([counts[g] for g in GROUPS], colors=COLORS, startangle=90,
            wedgeprops={'width': .31, 'edgecolor': 'white', 'linewidth': 1})
    pie.text(0, .13, str(len(plan['cases'])), ha='center', va='center', fontsize=24, fontweight='bold', color=INK)
    pie.text(0, -.24, 'photos', ha='center', va='center', fontsize=14, color=MUTED)
    for i, (label, color, group) in enumerate(zip(GROUP_LABELS, COLORS, GROUPS)):
        x = .687 + (i//5)*.151; y = .35 - (i%5)*.044
        ax.add_patch(Rectangle((x, y-.018), .011, .022, color=color))
        text(ax, x+.018, y+.005, label+'  '+str(counts[group]), 12)
    text(ax, .541, .098, '10 groups × 6 species × 5 photographs', 14, True)
    ax.plot([.017, .984], [.068, .068], color='#d5e0e7', lw=1)
    text(ax, .024, .043, 'Main: 300 × 4 = 1,200 tasks/model     Rank subset: 100 × 4 = 400     Six models: 9,600 outcomes', 15, True)
    save(fig, 'overview')
    del fig, ax, pie
    gc.collect()

    fig, ax = canvas(14, 6.6)
    text(ax, .02, .976, 'A worked example: the same organism, different identification questions', 23, True)
    box(ax, .018, .133, .295, .727)
    photo(fig, 'bird', .033, .282, .265, .528)
    text(ax, .033, .229, 'Rufous-collared sparrow', 17, True)
    text(ax, .033, .178, 'Illustrative photograph', 13, color=MUTED)
    box(ax, .354, .626, .344, .234, '#e7effa')
    text(ax, .371, .826, 'Free-name question', 18, True, '#2e5f98')
    text(ax, .371, .763, '"Identify the species. Return its scientific name."', 13)
    text(ax, .371, .705, 'Expected: Zonotrichia capensis', 16, fontstyle='italic')
    box(ax, .354, .133, .344, .445, '#fff9ed')
    text(ax, .371, .543, 'Four-choice question', 18, True)
    text(ax, .371, .497, '"Which species is this?"', 13)
    q = next(q for q in read(ROOT/'data/private/questions.json')['tasks']
             if q['case_id']=='IMG-0061' and q['block']=='main' and q['kind']=='mc4')
    for i, option in enumerate(q['options']):
        y = .439 - i*.064
        if option['letter']==q['answer']: box(ax, .364, y-.042, .324, .059, '#e1f2e4', '#b7d8bd')
        text(ax, .378, y, option['letter']+'. '+option['name'], 16,
             color='#24733e' if option['letter']==q['answer'] else INK, fontstyle='italic')
    text(ax, .371, .178, 'B → correct; another option → incorrect', 13, True)
    box(ax, .742, .133, .239, .727, '#eef4f0')
    text(ax, .758, .826, 'Taxonomic specificity', 16, True)
    tax = next(r for r in read(ROOT/'data/manifest.json')['cases'] if r['category_id']==1)
    for i, rank in enumerate(['species','genus','family','order']):
        y = .746 - i*.125
        text(ax, .758, y, rank.upper(), 12, True, MUTED)
        text(ax, .758, y-.047, tax[rank], 16, fontstyle='italic')
    text(ax, .758, .205, 'Independent four-choice\nquestions at each rank', 13, linespacing=1.4)
    arrow(ax, .317, .347, .518)
    text(ax, .025, .087, 'The photograph is for explanation only. The displayed choice set is from the frozen question design.', 13, color=MUTED)
    text(ax, .025, .038, 'The 300 original query images and all 9,600 recorded results remain unchanged.', 13, True)
    save(fig, 'task_example')
    out = ROOT/'assets/illustrations/credits.json'
    out.write_text(json.dumps({'figure_license': 'CC BY-SA 4.0', 'figure_license_url':
                   'https://creativecommons.org/licenses/by-sa/4.0/', 'changes':
                   'Resizing, cropping, and incorporation into annotated scientific diagrams.',
                   'photos': sources}, ensure_ascii=False, indent=2)+'\n')
    print('Introductory workflow, dataset donut and worked-example figures generated')


if __name__ == '__main__':
    build()
