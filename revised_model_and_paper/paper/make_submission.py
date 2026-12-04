"""
Collects the files of the revised paper in submission/:
  Manuscript_revised.docx / .pdf, ESM_1.docx / .pdf (from build/), Highlights_revised.docx,
  ESM_2.csv (gridded values of model_v3), Fig1.tif ... Fig17.tif (redrawn figures from
  figures/, the five unchanged ones from the submitted package).

Usage (OpenQuake python, after build_paper.ps1):  python make_submission.py
"""
import os
import shutil

from docx_edit import Doc

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'submission')
OLD = os.path.join(HERE, '..', '..', 'paper_methodology', 'submission_AJGS')
GRID = os.path.join(HERE, '..', 'model_v3', 'model', 'results_design_values', 'R5_grid_values_rock.csv')
TITLE = ('Testing Published Seismic Source Models of the United Arab Emirates: Hazard Uncertainties and Risk-Targeted '
         'Design Parameters')
UNCHANGED = (2, 3, 4, 5, 8)

os.makedirs(OUT, exist_ok=True)
for f in ('Manuscript_revised.docx', 'Manuscript_revised.pdf', 'ESM_1.docx', 'ESM_1.pdf'):
    shutil.copy2(os.path.join(HERE, 'build', f), os.path.join(OUT, f))
for n in range(1, 18):
    src = os.path.join(OLD if n in UNCHANGED else os.path.join(HERE, 'figures'), 'Fig%d.tif' % n)
    shutil.copy2(src, os.path.join(OUT, 'Fig%d.tif' % n))
d = Doc(os.path.join(HERE, 'source', 'Highlights_submitted.docx'))
d.replace('Source-model weights change the 2475-year PGA', 'by no more than ±6%', 'by no more than ±5%')
d.save(os.path.join(OUT, 'Highlights_revised.docx'))
head = ('# Online Resource 2. Mean hazard and ASCE 7-16 design parameters on reference rock (VS30 = 760 m/s) on the grid over '
        'the United Arab Emirates (revised model, 4 December 2026)\n# Article: %s\n# Journal: Journal of Asian Earth Sciences\n'
        '# Author: Abdul Manan, Structural Manager, Chawla Architectural & Consulting Engineers, Dubai, United Arab Emirates; '
        'e-mail: Manan@chawladxb.ae\n' % TITLE)
with open(os.path.join(OUT, 'ESM_2.csv'), 'w', encoding='utf8', newline='') as f:
    f.write(head + open(GRID, encoding='utf8').read())
print(sorted(os.listdir(OUT)))
