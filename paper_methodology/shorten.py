"""
Short version of the article for submission: detailed derivations move to
Online Resource 1 ("Detailed methods") and are replaced by a summary in the
article. Used by make_paper_doc.py on the HTML of the article, before tables,
figures and equations are renumbered; table, figure and equation numbers in the
summaries below are therefore the ORIGINAL numbers of the long version.

    main, notes = shorten.apply(main)

Numbers quoted in the summaries (17 %, chi = 0.66, Mmax 6.86-7.75, 0.51, 2 %,
20 %) are those of the final model run; check them if the model is rerun.
"""
import re

# every table and figure stays in the article (decision of the author, 2026-12-01)
MOVE_TABLES = []

_FLOAT = re.compile(r'<p class="cap"><b>Table \d+\.</b>.*?</table>\n(?:<p class="tnote">.*?</p>\n)?'
                    r'|<p class="figp">.*?</p>\n<p class="cap"><b>Fig\. \d+\.</b>.*?</p>\n', re.S)

# (unique phrase inside the first block to cut, unique phrase inside the block
#  that follows the cut, title of the note in Online Resource 1 or None to
#  delete, summary that replaces the cut text)
OPS = [
    ('This study does not add one more source model', '<p class="cap"><b>Table 1.', None, ''),

    ('A catalogue is only', '<p class="figp"><img src="Fig2_seismicity',
     'Completeness of the catalogue',
     '<p>The completeness periods are those of Sawires et al. (2019), checked against the annual number of events '
     'in each magnitude class: M<sub>w</sub> 4.5 from 2007, M<sub>w</sub> 5.0 from 1960, and M<sub>w</sub> 5.5 and above '
     'from 1920 (Table 2, Fig. 3a). The historical events before 1920 constrain the maximum magnitudes, not the rates. '
     'The frequency–magnitude distribution of the shallow crust follows the Gutenberg–Richter law with b ≈ 1.1 (Fig. 3b).</p>\n'),

    ('<b>Activity rates for the test.</b>', '<h3>3.3.2',
     'Activity rates of the area zones and conversion to the OpenQuake a-value',
     '<p>For the test of Section 3.4 the activity rate of each shallow zone is re-estimated from the catalogue to 2010 '
     'by maximum likelihood over the completeness windows (Weichert 1980), with the published b and M<sub>max</sub>. '
     'The same estimate on the whole catalogue reproduces the published rates of the zones with most data within 17 % '
     '(Table 3).</p>\n'),

    ('Faults are modelled as planar sources', '<h3>3.3.4',
     'Fault sources',
     '<p>Faults are modelled as planar sources (Online Resource 1, Table S1). The 40 fault traces of the GEM Global Active Faults database '
     '(Styron and Pagani 2020) that lie in the crustal zones outside the Makran interface are used with the geometry and slip '
     'rates of the database; M<sub>max</sub> follows from the fault area (Wells and Coppersmith 1994) and ranges from '
     'M<sub>w</sub> 6.86 to 7.75. The moment rate of each fault is distributed over a truncated Gutenberg–Richter distribution '
     'between M<sub>w</sub> 6.5 and M<sub>max</sub>. A single regional factor χ scales the moment rates so that the faults '
     'together reproduce the observed rate of M<sub>w</sub> ≥ 6.5 earthquakes outside the Makran since 1920 (8 events), which '
     'gives χ = 0.66; χ is a calibration factor, not a measured coupling.</p>\n'
     '<p>The Dibba and Oman Range Frontal faults inside the UAE are not in that database. They are added to all four crustal '
     'models with the traces, slip rates (0.3 and 0.5 mm/yr) and mean M<sub>max</sub> (6.99 and 6.85) of Barakat et al. (2024) '
     'and a characteristic recurrence model (Youngs and Coppersmith 1985) (Tables 4 and 5). Their moment rate is computed for the full '
     'mapped trace, while the ruptures of each magnitude float along the fault with the dimensions of the magnitude–area '
     'relation. These two faults are the least constrained sources of the model and are part of every branch, so the test of '
     'Section 3.4 does not address them; their influence is bounded in Section 4.5 by removing them altogether.</p>\n'),

    ('Eq. (2) is a deliberate tempering', '<p><b>Result.</b>',
     'Weighting rule and status of the test',
     '<p>Eq. (2) deliberately tempers the likelihood ratio. The untempered posterior would treat eight years as a complete '
     'sample of the future and give one model a weight of 0.51, although the differences are dominated by a few cells. '
     'The choice of the rule is itself a judgement, and Online Resource 1, Table S2 gives the weights for alternative rules '
     'and priors. The test is pseudo-prospective for everything estimated from the catalogue (rates, smoothing and coupling), '
     'but the published zone geometry, b-values, M<sub>max</sub> and fault data were compiled with knowledge of later events '
     '(Online Resource 1, Table S3). The tested models use the rates re-estimated to 2010 and the hazard model the published '
     'rates; both give the same 2475-year hazard within 2 %% (Section 4.5), so the relative weights are transferred.</p>\n'),

    ('<b>Crustal earthquakes.</b>', 'The weights of the ground-motion models are set by judgement',
     'Ground-motion models',
     '<p>For crustal earthquakes three models are used: the Iranian model of Zafarani et al. (2018), the global NGA-West2 '
     'model of Abrahamson et al. (2014) with its California attenuation, and the European–Middle Eastern backbone model of '
     'Kotha et al. (2020) with three branches of the anelastic attenuation. Attenuation matters for the UAE, which lies '
     '100–300 km from the main Iranian sources: at these distances ASK14 predicts much lower motions than the Iranian model, '
     'which is the main reason for the spread between the crustal branches (Section 4.5). Crustal sources are integrated to '
     '300 km, beyond the 200 km limit of Zafarani et al. (2018); the effect of this extrapolation is small except at Abu Dhabi '
     '(Online Resource 1, Table S6). For the Makran interface and for intraslab earthquakes the NGA-Sub models of Parker et al. '
     '(2020), Kuehn et al. (2020) and Abrahamson and Gülerce (2020) are used with their global coefficients, with Zhao et al. '
     '(2006) in addition for intraslab events. No regional or backarc adjustment exists for the Makran, which is an '
     'unquantified uncertainty at long periods.</p>\n'),

    ('<b>Verification of the calculations.</b>', '<p class="figp"><img src="Fig5_logic_tree',
     'Verification of the OpenQuake calculations',
     '<p>All runs were checked to contain the complete source model, identical logic trees and 2,160 realisations '
     '(Table 12).</p>\n'),

    ('The quantities in Eq. (3) are defined as follows', '<h2>3.9',
     'Numerical evaluation of the risk-targeted ground motion',
     '<p>Here λ(x) is the annual frequency of exceedance from the mean hazard curve of the logic tree, and the collapse '
     'fragility is lognormal with dispersion β = 0.6 and a 10 %% probability of collapse at the RTGM, the generic fragility '
     'of the ASCE 7-16 procedure. The RTGMs are multiplied by the maximum-direction factors of ASCE 7-16 (1.1 at 0.2 s, '
     '1.3 at 1.0 s) to give the risk-targeted maximum considered earthquake (MCE<sub>R</sub>) parameters S<sub>S</sub> and '
     'S<sub>1</sub>, and with the site coefficients of ASCE 7-16 with Supplement 1 the design parameters S<sub>DS</sub> and '
     'S<sub>D1</sub>. The implementation was verified with an independent integration; the numerical details and a worked '
     'example for Dubai are given in Table 14.</p>\n'),

    ('<b>Model parameters and Makran priors.</b>', '<p><b>Faults of the UAE.</b>',
     'Sensitivity to the model parameters and the Makran priors',
     '<p><b>Model parameters.</b> Separate runs and re-weightings bound the influence of the main parameters (Table 20). '
     'The fault coupling at the bounds of its 95 %% interval, the fault M<sub>max</sub> ± 0.3, the zone rates re-estimated '
     'from the catalogue and the Makran priors change the 2475-year short-period motions by at most 20 %%, and mostly by a '
     'few percent. All these effects are smaller than that of the crustal ground-motion model.</p>\n'),

    ('<h2>4.8', '<h1>5. Discussion</h1>', None, ''),
]


def _block_start(s, i):
    """start of the block element (p, ul, ol, h1-h3) that contains position i"""
    best = -1
    for m in re.finditer(r'<(?:p|ul|ol|h[123])\b', s[:i + 3]):
        best = m.start()
    assert best >= 0
    # a paragraph inside a list item belongs to the list
    for tag in ('ul', 'ol'):
        o = s.rfind('<' + tag, 0, best + 1)
        if o >= 0 and s.find('</%s>' % tag, o) > best:
            best = min(best, o)
    return best


def apply(main):
    notes = []
    for first, nxt, title, summary in OPS:
        assert main.count(first) == 1, (first, main.count(first))
        i = main.index(first)
        a = i if first.startswith('<h') else _block_start(main, i)
        assert main.count(nxt, a) >= 1, nxt
        j = main.index(nxt, a)
        b = j if nxt.startswith('<') else _block_start(main, j)
        assert a < b, (first, a, b)
        chunk = main[a:b]
        # tables and figures never leave the article: they follow the summary
        kept = ''.join(m.group(0) for m in _FLOAT.finditer(chunk)) if title else ''
        if title:
            notes.append('<h3>%s</h3>\n%s' % (title, _FLOAT.sub('', chunk)))
        main = main[:a] + summary.replace('%%', '%') + kept + main[b:]
    return main, ''.join(notes)
