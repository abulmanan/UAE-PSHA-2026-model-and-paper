"""
Collects the submission files for the Arabian Journal of Geosciences in
paper_methodology/submission_AJGS (run with the OpenQuake python, after
make_paper_doc.py):

  Fig1.tif ... Fig15.tif   figures in the order of the manuscript, 600 dpi RGB
                           (combination art), drawn with Matplotlib
  ESM_2.csv                Online Resource 2: gridded hazard and design values
  cover_letter.html        text of the cover letter (converted to .docx by Word)

The manuscript (.docx) and Online Resource 1 (ESM_1.pdf) are built by
build_journal_docx.ps1.
"""
import os
import re
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PM = os.path.dirname(HERE)
OUT = os.path.join(PM, 'submission_AJGS')
sys.path.insert(0, PM)
from make_front_back import TITLE, AUTHOR, AFFIL, EMAIL, ORCID      # noqa: E402

os.makedirs(OUT, exist_ok=True)
html = open(os.path.join(PM, 'Methodology_UAE_PSHA_2026.html'), encoding='utf8').read()
figs = re.findall(r'<img src="([^"]+)"', html)
assert len(figs) == 15, len(figs)
for k, f in enumerate(figs, 1):
    im = Image.open(os.path.join(PM, f))
    if im.mode in ('RGBA', 'LA', 'P'):
        im = im.convert('RGBA')
        bg = Image.new('RGB', im.size, 'white')
        bg.paste(im, mask=im.split()[-1])
        im = bg
    im = im.convert('RGB')
    # a figure wider than the 174 mm text area is scaled to it (resolution above 600 dpi)
    dpi = max(600.0, im.width / (174 / 25.4))
    assert im.height / dpi * 25.4 <= 234, (f, im.size)
    im.save(os.path.join(OUT, 'Fig%d.tif' % k), dpi=(dpi, dpi), compression='tiff_lzw')
    print('Fig%d.tif  <- %s  %.0f x %.0f mm, %.0f dpi' % (k, os.path.basename(f), im.width / dpi * 25.4, im.height / dpi * 25.4, dpi))

affil = AFFIL.replace('&amp;', '&')
src = os.path.join(PM, '..', 'model_v2', 'model', 'results_design_values', 'R5_grid_values_rock.csv')
with open(src, encoding='utf8') as fh:
    body = fh.read()
with open(os.path.join(OUT, 'ESM_2.csv'), 'w', encoding='utf8', newline='') as fh:
    fh.write('# Online Resource 2. Mean hazard and ASCE 7-16 design parameters on reference rock (VS30 = 760 m/s) on the grid over the United Arab Emirates\n')
    fh.write('# Article: %s\n# Journal: Arabian Journal of Geosciences\n' % TITLE)
    fh.write('# Author: %s, %s; e-mail: %s\n' % (AUTHOR, affil, EMAIL))
    fh.write(body)
print('ESM_2.csv  rows:', body.count('\n') - 1, ' columns:', body.split('\n')[0])

cover = '''<html><head><meta charset="utf-8"></head><body style="font-family:'Times New Roman';font-size:12pt">
<p>%s<br>%s<br>E-mail: %s<br>ORCID: %s</p>
<p>1 December 2026</p>
<p>The Editor-in-Chief<br><i>Arabian Journal of Geosciences</i></p>
<p>Dear Editor-in-Chief,</p>
<p>I am Abdul Manan, a structural engineer practising in Dubai, and I am the sole author of the enclosed manuscript, entitled &ldquo;%s&rdquo;, which I submit for consideration as an original research article in the <i>Arabian Journal of Geosciences</i>. The work has not been published before and is not under consideration by any other journal.</p>
<p>Published seismic hazard assessments for the United Arab Emirates differ widely, and each weights its alternative seismic source models by expert judgement. The manuscript implements the published crustal and Makran subduction source representations in one logic tree of 2,160 branches, tests the crustal models against earthquakes that were not used to build them, and quantifies which modelling choices control the hazard. The test shows that the available earthquake record cannot yet discriminate between the published source models, that the hazard is insensitive to their weights, and that the crustal ground-motion model is the dominant uncertainty. The manuscript also gives hazard maps for the country and the risk-targeted design parameters of ASCE 7-16 for all emirates, and compares them with the values of the Dubai Building Code.</p>
<p>The study contributes a transparent and reproducible account of why published hazard values for the region disagree, and identifies ground-motion data, rather than further source models, as the priority for reducing the uncertainty. It builds directly on the seismic source model for the Arabian Plate published in this journal (El-Hussain et al. 2018) and on other regional studies, and it should interest the journal&rsquo;s readers in seismology, engineering geology and earthquake engineering in the Arabian region. The limitations of the study are stated in the manuscript, and the use of an artificial intelligence tool is disclosed in the Methods section, in line with the journal&rsquo;s policy.</p>
<p>Thank you for considering this manuscript.</p>
<p>Yours sincerely,</p>
<p>%s</p>
</body></html>''' % (AUTHOR, AFFIL, EMAIL, ORCID, TITLE, AUTHOR)
open(os.path.join(OUT, 'cover_letter.html'), 'w', encoding='utf8').write(cover)
print('cover_letter.html written')
