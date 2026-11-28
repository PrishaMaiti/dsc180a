#!/usr/bin/env python
"""Build script for the Malawi relative-value-of-prediction analysis.

Usage:
    python run.py            # same as `python run.py all`
    python run.py all        # analysis, then figures
    python run.py analysis   # check the data, then execute malawi_analysis.ipynb in place
    python run.py figures    # export the paper figures from the notebook outputs into paper/figures/
    python run.py clean      # delete generated files (survey2019.csv, pmt_predictions/)

The raw survey data must be downloaded first (see README.md). The notebook looks for it in
~/Downloads/MWI_2019_IHS-V_v06_M_CSV unless the MWI_DATA_DIR environment variable is set.
"""
import base64
import json
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NOTEBOOK = ROOT / 'malawi_analysis.ipynb'
ETHIOPIA_NOTEBOOK = ROOT / 'ethiopia_analysis.ipynb'
FIGURE_DIR = ROOT / 'paper' / 'figures'
GENERATED = [ROOT / 'survey2019.csv', ROOT / 'pmt_predictions']

DEFAULT_DATA_DIR = Path('~/Downloads/MWI_2019_IHS-V_v06_M_CSV').expanduser()
REQUIRED_FILES = ['ihs5_consumption_aggregate.csv', 'HH_MOD_B.csv', 'HH_MOD_C.csv',
                  'HH_MOD_F.csv', 'HH_MOD_L.csv']

# Each paper figure is a notebook output, found by a string that appears only in the cell that draws it.
# (marker, output file names in the order the cell draws them)
MALAWI_FIGURES = [
    ('Figure 1. Distribution of per capita consumption',
     ['fig01_consumption_distribution.png', 'fig02_consumption_by_region.png', 'fig03_assets_by_quintile.png']),
    ("'Targeting curve (mean of 100 splits)'", ['fig04_pmt_calibration.png']),
    ("'CS1 (Q1)", ['fig05_cs1_step_surface.png']),
    ("'CS1 (Q2)", ['fig06_cs1_step_optimality.png']),
    ("'CS1 (Q3)", ['fig07_cs1_step_expansion.png']),
    ("'CS2 (Q1)", ['fig08_cs2_crra_surface.png']),
    ("'CS2 (Q2)", ['fig09_cs2_crra_optimality.png']),
    ("'CS2 (Q3)", ['fig10_cs2_crra_expansion.png']),
]


def data_dir():
    return Path(os.environ.get('MWI_DATA_DIR', DEFAULT_DATA_DIR)).expanduser()


def check_data():
    """Stop early with a clear message if the survey files are missing."""
    folder = data_dir()
    missing = [f for f in REQUIRED_FILES if not (folder / f).exists()]
    if missing:
        sys.exit(f'Survey data not found in {folder}\n'
                 f'Missing: {", ".join(missing)}\n'
                 'Download it as described in README.md, or set MWI_DATA_DIR to the folder that holds it.')
    print(f'Using survey data in {folder}')


def analysis():
    """Execute the notebook top to bottom and save its outputs in place."""
    import nbformat
    from nbclient import NotebookClient

    check_data()
    nb = nbformat.read(NOTEBOOK, as_version=4)
    client = NotebookClient(nb, timeout=None, kernel_name='python3',
                            resources={'metadata': {'path': str(ROOT)}})
    start = time.time()
    with client.setup_kernel():
        for i, cell in enumerate(nb.cells):
            if cell.cell_type != 'code':
                continue
            # rvp is already installed by environment.yml; skip the notebook's own %pip cell
            if cell.source.lstrip().startswith('%pip'):
                continue
            client.execute_cell(cell, i)
    nbformat.write(nb, NOTEBOOK)
    print(f'Executed {NOTEBOOK.name} in {time.time() - start:.0f}s; outputs saved in the notebook.')


def _cell_images(notebook, marker):
    cells = json.loads(notebook.read_text())['cells']
    hits = [c for c in cells if c['cell_type'] == 'code' and marker in ''.join(c['source'])]
    if len(hits) != 1:
        sys.exit(f'Expected one cell containing {marker!r} in {notebook.name}, found {len(hits)}')
    images = [o['data']['image/png'] for o in hits[0].get('outputs', [])
              if 'data' in o and 'image/png' in o['data']]
    if not images:
        sys.exit(f'The cell containing {marker!r} in {notebook.name} has no figure output. '
                 'Run `python run.py analysis` first.')
    return [base64.b64decode(img) for img in images]


def figures():
    """Export the paper figures (Figures 1-11) from the saved notebook outputs."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.image as mpimg
    import matplotlib.pyplot as plt

    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    for marker, names in MALAWI_FIGURES:
        images = _cell_images(NOTEBOOK, marker)
        if len(images) != len(names):
            sys.exit(f'Expected {len(names)} figure(s) for {marker!r}, found {len(images)}')
        for name, img in zip(names, images):
            (FIGURE_DIR / name).write_bytes(img)

    # Figure 11: Ethiopia's CRRA cost-efficiency plot (saved output of the reference notebook) next to Malawi's
    ethiopia_png = FIGURE_DIR / '_ethiopia_crra_optimality.png'
    ethiopia_png.write_bytes(_cell_images(ETHIOPIA_NOTEBOOK, "'CS2 (Q2)")[0])
    fig, axes = plt.subplots(1, 2, figsize=(20, 7.6), dpi=100)
    for ax, path, label in zip(axes, [ethiopia_png, FIGURE_DIR / 'fig09_cs2_crra_optimality.png'],
                               ['(a) Ethiopia', '(b) Malawi']):
        ax.imshow(mpimg.imread(path))
        ax.axis('off')
        ax.set_title(label, fontsize=22, fontweight='bold', pad=10)
    plt.tight_layout()
    fig.savefig(FIGURE_DIR / 'fig11_crra_ethiopia_vs_malawi.png', bbox_inches='tight', dpi=100)
    plt.close(fig)
    ethiopia_png.unlink()
    print(f'Wrote 11 figures to {FIGURE_DIR.relative_to(ROOT)}/')


def clean():
    for path in GENERATED:
        if path.is_dir():
            shutil.rmtree(path)
        elif path.exists():
            path.unlink()
        else:
            continue
        print(f'Removed {path.relative_to(ROOT)}')


TARGETS = {
    'all': [analysis, figures],
    'analysis': [analysis],
    'figures': [figures],
    'clean': [clean],
}

if __name__ == '__main__':
    targets = sys.argv[1:] or ['all']
    unknown = [t for t in targets if t not in TARGETS]
    if unknown:
        sys.exit(f'Unknown target(s): {", ".join(unknown)}. Choose from: {", ".join(TARGETS)}')
    for target in targets:
        for step in TARGETS[target]:
            step()
