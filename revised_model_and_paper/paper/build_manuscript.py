"""
Revised manuscript: the submitted manuscript (source/Manuscript_JAES_submitted.docx)
with
  1  the description of the revised model (model_v3): western end of the 3-D
     interface, the trace of the Dibba fault as a logic-tree level, the
     earthquakes outside the source zones;
  2  every table that depends on the hazard run, filled from the result tables
     (manuscript_tables.py);
  3  the numbers of the text (text_edits.py, written from paper_numbers.py);
  4  the redrawn figures (figures/).

Usage (OpenQuake python):  python build_manuscript.py
Output: build/Manuscript_revised.docx (converted to PDF by build_paper.ps1)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from docx_edit import Doc                      # noqa: E402
import manuscript_tables as mt                 # noqa: E402

V3 = os.path.join(HERE, '..', 'model_v3')
SRC = os.path.join(HERE, 'source', 'Manuscript_JAES_submitted.docx')
OUT = os.path.join(HERE, 'build', 'Manuscript_revised.docx')
NEW_FIGS = (1, 6, 7, 9, 10, 11, 12, 13, 14, 15, 16, 17)


def model_description(d):
    """text that describes the revised model (independent of the results)"""
    R = d.replace
    # ---- 3.2.3 faults of the UAE
    P = 'The Dibba and Oman Range Frontal faults inside the UAE are not in that database.'
    R(P, 'with the traces, slip rates (0.3 and 0.5 mm/yr)', 'with the slip rates (0.3 and 0.5 mm/yr)')
    R(P, 'Their moment rate is computed for the full mapped trace, while the ruptures of each magnitude float along the fault with '
         'the dimensions of the magnitude–area relation. These two faults are the least constrained sources of the model and are '
         'part of every branch, so the test of the Section 3.3 does not address them;',
      'Their traces are digitised from Barakat et al. (2024, Fig. 2c) and are approximate. As digitised, the Dibba fault is 293 km '
      'long: it runs from the Strait of Hormuz (56.82°E, 26.30°N) through the Dibba area to 55.30°E, 24.05°N in the emirate of Abu '
      'Dhabi, and passes 62 km from Dubai and 103 km from Abu Dhabi. The moment rate of a fault is proportional to its length, so '
      'the length of this trace is treated as an epistemic uncertainty with two branches: the digitised trace, and its central '
      'part only (64 km, from the coast north of Dibba to the Dhaid area), with the same slip rate and maximum magnitude (Fig. 1a, '
      'Table 5). The two branches receive equal weights by judgement. The moment rate is computed for the whole trace of each '
      'source, while the ruptures of each magnitude float along the fault with the dimensions of the magnitude–area relation. '
      'These two faults are the least constrained sources of the model, and the test of the Section 3.3 does not address them;')
    R('Table 5 Parameters of the two UAE faults', 'Traces digitised from Barakat et al. (2024, Fig. 2c)',
      'Traces digitised from Barakat et al. (2024, Fig. 2c); the two traces of the Dibba fault are alternative branches of the '
      'logic tree with weights of 0.5 each')
    d.set_cell('Table 5 ', 1, 0, 'Dibba, digitised trace')
    d.add_row('Table 5 ', 1, ['Dibba, central part only', '64', '0.3', '6.99', '0–20', 'Vertical, strike-slip',
                              'Youngs–Coppersmith, coupling 0.66', '2283'])
    rows = d.rows('Table 4 ')
    i = [r[0] for r in rows].index('Dibba')
    d.set_cell('Table 4 ', i, 4, 'Used directly (all four crustal models; two alternative traces)')
    # ---- 3.2.5 Makran
    R('Geometry: the curved plate interface between 15 and 60 km depth',
      'Geometry: the curved plate interface between 15 and 60 km depth (EMME14/GEM geometry; Fig. 6).',
      'Geometry: the curved plate interface between 15 and 60 km depth (EMME14/GEM geometry; Fig. 6). In that geometry the '
      'interface continues west of the Zendan–Minab fault system to 55.95°E, 26.40°N, beneath the Musandam peninsula and 39 km '
      'from Ras Al Khaimah. This is west of the transition from subduction to continental collision, so the interface is ended '
      'here at the Zendan–Minab fault system (57.3–57.6°E), where the line fault M2 also ends; its western end is then 105 km from '
      'Fujairah and about 150 km from Ras Al Khaimah.')
    # ---- 3.3 test
    R('Test period (2011.0–2019.36).',
      'The 59 earthquakes with Mw ≥ 5.0 (4 of them Mw ≥ 6.0) are compared',
      'The 59 earthquakes with Mw ≥ 5.0 inside the crustal source zones (4 of them Mw ≥ 6.0) are compared')
    R('Test period (2011.0–2019.36).', 'Each earthquake enters L once.',
      'Each earthquake enters L once. The catalogue contains 66 shallow earthquakes of this size in the test period; the seven '
      'outside the source zones, where the models forecast no earthquakes, cannot be scored and are not part of the test (Online '
      'Resource 1, Table S13). One of them is the Balochistan earthquake of 24 September 2013 (moment magnitude 7.8), about 10 km north '
      'of zone Sh-08 (Section 5.5).')
    # ---- 3.5 logic tree and calculation
    R('Figure 9 shows the complete logic tree.', 'there are 2,160 paths in total', 'there are 4,320 paths in total')
    R('All runs were checked to contain the complete source model', '2,160 realisations', '4,320 realisations')
    rows = d.rows('Table 11 ')
    i = [r[0] for r in rows].index('End branches')
    d.set_cell('Table 11 ', i, 1, '4 crustal models × 9 Makran branches × 2 traces of the Dibba fault × 60 GMPE combinations = 4,320')
    R('Fig. 9 Complete logic tree of the study', '(a) crustal source model and Makran subduction source;',
      '(a) crustal source model, Makran subduction source and trace of the Dibba fault;')
    R('Fig. 9 Complete logic tree of the study',
      'Total: 4 crustal models × 9 Makran branches × 5 × 3 × 4 ground-motion models = 2,160 end branches',
      'The two traces of the Dibba fault (digitised trace of 293 km, or its central part of 64 km) are weighted equally by '
      'judgement. Total: 4 crustal models × 9 Makran branches × 2 traces of the Dibba fault × 5 × 3 × 4 ground-motion models = '
      '4,320 end branches')
    R('Sensitivity (tornado) analysis.', 'Each choice (crustal model, Makran representation, ground-motion model)',
      'Each choice (crustal model, Makran representation, trace of the Dibba fault, ground-motion model)')
    R('Only the weights of the crustal models and of the three Makran representations are changed;',
      'the segmentation and coupling weights, and all ground-motion weights,',
      'the segmentation and coupling weights, the weights of the two traces of the Dibba fault and all ground-motion weights')
    # ---- figure captions
    R('Fig. 1 (a) Seismic sources used in this study', 'and the Dibba and Oman Range Frontal faults of Barakat et al. (2024).',
      'and the Dibba and Oman Range Frontal faults of Barakat et al. (2024), with the central part of the Dibba fault that forms '
      'the alternative trace.')
    R('Fig. 1 (a) Seismic sources used in this study', 'Shaded relief from ETOPO 2022 (NOAA NCEI, 2022); inset: location of the map',
      'M1 is ended in the west at the Zendan–Minab fault system. Shaded relief from ETOPO 2022 (NOAA NCEI, 2022); inset: location '
      'of the map')
    R('Fig. 6 The Makran subduction zone as represented in the hazard model.',
      'with the overriding plate lifted to show the modelled interface M1 (EMME14/GEM geometry; white lines: depth contours at 30 '
      'and 45 km).',
      'with the overriding plate lifted to show the modelled interface M1 (EMME14/GEM geometry, ended in the west at the '
      'Zendan–Minab fault system; white lines: depth contours at 30 and 45 km).')
    R('Fig. 6 The Makran subduction zone as represented in the hazard model.',
      'depths are exaggerated 2× and the topography above sea level 8×.',
      'depths are exaggerated 2× and the topography above sea level 8×; the block extends from 53.6°E to 63.5°E.')
    R('Fig. 15 Sensitivity of the 2475-year', 'M1–M3 Makran representations with coupling value, ground-motion models',
      'M1–M3 Makran representations with coupling value, length of the trace of the Dibba fault, ground-motion models')


def tidy(d):
    """a bold label left in the submitted file"""
    a, b = d.find_par('Makran as an area zone only')
    d.xml = d.xml[:a] + d.xml[a:b].replace('<w:b/>', '').replace('<w:bCs/>', '') + d.xml[b:]


def fill_tables(d):
    T = mt.tables(V3)
    dib = T.pop('dibba rows', None)
    for cap, (r0, c0, rows) in T.items():
        d.set_rows(cap, rows, first_row=r0, first_col=c0)
    if dib:
        rows = d.rows('Table 20 ')
        i = [r[0] for r in rows].index('Without any fault source')
        d.add_row('Table 20 ', i, ['Dibba fault: central part only (64 km), relative to the mean of the two traces'] + dib[1])
        d.add_row('Table 20 ', i, ['Dibba fault: digitised trace only (293 km), relative to the mean of the two traces'] + dib[0])
    return T


def figures(d):
    for n in NEW_FIGS:
        d.set_picture(n, os.path.join(HERE, 'figures', 'Fig%d.png' % n))


def main():
    d = Doc(SRC)
    model_description(d)
    tidy(d)
    fill_tables(d)
    import text_edits
    text_edits.apply(d)
    figures(d)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    d.save(OUT)
    print('written', OUT)


if __name__ == '__main__':
    main()
