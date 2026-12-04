"""
The numbers and result statements of the text of the manuscript for the
revised model (model_v3), written from build/numbers_v3.txt (paper_numbers.py)
and the result tables. Each edit names the paragraph (its first words), the
text of the submitted manuscript and the new text; an edit fails if the old
text is not found exactly once in that paragraph.
"""


def apply(d):
    E = d.replace

    # ------------------------------------------------------------ abstract
    A = 'Published probabilistic seismic hazard assessments'
    E(A, 'one logic tree of 2,160 branches', 'one logic tree of 4,320 branches')
    E(A, 'by at most ±6%, whereas the crustal ground-motion model changes it by a factor of 1.3–2.7',
      'by at most ±5%, whereas the crustal ground-motion model changes it by a factor of 1.3–2.9')
    E(A, 'to 0.148 g (Ras Al Khaimah)', 'to 0.145 g (Ras Al Khaimah)')
    E(A, 'are 0.13–0.71 g at 0.2 s and 0.06–0.21 g at 1.0 s. For Dubai these are 89% and 101% of',
      'are 0.13–0.69 g at 0.2 s and 0.06–0.20 g at 1.0 s. For Dubai these are 87% and 95% of')

    # ------------------------------------------------------------ 3.3 Makran weights
    E('Only one such earthquake (1945) is on record.', 'from 0.24 to 0.60', 'from 0.23 to 0.57')

    # ------------------------------------------------------------ 3.5 Table 12
    rows = d.rows('Table 12 ')
    k = {r[0]: i for i, r in enumerate(rows)}
    d.set_cell('Table 12 ', k['Source groups'], 1, '19 in every run (four crustal models, the intraslab zones of each, nine Makran '
                                                  'interface branches, two traces of the Dibba fault)')
    d.set_cell('Table 12 ', k['Realisations'], 1, '4,320 in every run')
    d.set_cell('Table 12 ', k['City run vs nearest grid site'], 1,
               'full mean hazard curves of PGA, SA(0.2 s), SA(1.0 s); ground motion at annual rates of 0.01 to 0.0001 within 8.6% (mean '
               'absolute difference 1.1%); distance 0.1–2.8 km')

    # ------------------------------------------------------------ 4.1
    E('Lowest: Abu Dhabi', '0.045 g', '0.044 g')
    d.set_par('Highest: Ras Al Khaimah',
              'Highest: Ras Al Khaimah (0.286 g), followed by Umm Al Quwain, Fujairah and Al Ain (0.227–0.231 g). Al Ain and Ras Al '
              'Khaimah lie closest to the Dibba and Oman Range Frontal faults, which contribute 65% and 45% of their hazard; at Umm '
              'Al Quwain and Fujairah the distributed seismicity of the crust dominates (94% and 77%).')
    P = 'The ratio of the 2475-year to the 475-year PGA'
    E(P, 'increases from 1.6 at Abu Dhabi to 2.1 at Al Ain', 'increases from 1.5 at Abu Dhabi to 2.2 at Al Ain')
    E(P, 'mean distance 170 km at Abu Dhabi and 64 km at Dubai', 'mean distance 170 km at Abu Dhabi and 58 km at Dubai')
    E(P, 'mean distance 18 km at Al Ain', 'mean distance 17 km at Al Ain')
    E('Weighted percentiles of the hazard curves', '2,160', '4,320')
    E('The highest values follow the Dibba and Oman Range Frontal faults', 'reaches 0.50 g within the UAE',
      'reaches 0.48 g within the UAE')

    # ------------------------------------------------------------ 4.2
    E('Table 17 gives, for the 2475-year mean hazard', '2,160', '4,320')
    P = 'At PGA the mean magnitude is'
    E(P, '5.6–6.3 at all cities, but the mean distance ranges from 18 km at Al Ain to 170 km at Abu Dhabi. Crustal earthquakes '
         'dominate everywhere (84–99% of the 2475-year PGA hazard).',
      '5.5–6.2 at all cities, but the mean distance ranges from 17 km at Al Ain and Ras Al Khaimah to 170 km at Abu Dhabi. Crustal '
      'earthquakes dominate everywhere (95–100% of the 2475-year PGA hazard).')
    E(P, 'contributes 34–91%, and the Dibba and Oman Range Frontal faults 3–65%: most at Al Ain (65%) and Ras Al Khaimah (42%)',
      'contributes 35–94%, and the Dibba and Oman Range Frontal faults 3–65%: most at Al Ain (65%) and Ras Al Khaimah (45%)')
    P = 'At 1.0 s and 2.0 s the mean magnitude rises to'
    E(P, '6.6–7.2. The share of the Dibba and Oman Range Frontal faults grows to 32–88% of the 1.0-s hazard, and the Makran '
         'interface contributes 4–27% of the 1.0-s hazard and 7–31% of the 2.0-s hazard',
      '6.4–7.0. The share of the Dibba and Oman Range Frontal faults grows to 33–89% of the 1.0-s hazard, and the Makran '
      'interface contributes 2–14% of the 1.0-s hazard and 4–19% of the 2.0-s hazard')
    E(P, 'contribute at most 4% of the 2475-year hazard', 'contribute at most 5% of the 2475-year hazard')
    P = 'Abu Dhabi lies far from every source with significant activity'
    E(P, 'ground motions 2.2 standard deviations', 'ground motions 2.3 standard deviations')
    E(P, 'differ by a factor of 2.7 at Abu Dhabi', 'differ by a factor of 2.9 at Abu Dhabi')
    E(P, '(0.024–0.055 g around the mean of 0.045 g)', '(0.022–0.054 g around the mean of 0.044 g)')
    P = 'Figure 13 shows the magnitude–distance deaggregation for four cities.'
    E(P, 'At PGA, 91% of the hazard of Ras Al Khaimah and 83% of that of Fujairah', 'At PGA, 96% of the hazard of Ras Al Khaimah and '
                                                                                  '94% of that of Fujairah')
    E(P, '94% of the hazard of Dubai comes from within 150 km, and 94% of that of Abu Dhabi from beyond 100 km',
      '97% of the hazard of Dubai comes from within 150 km, and 93% of that of Abu Dhabi from beyond 100 km')
    E(P, 'which contribute 12–27% of the hazard at the four cities: mostly within 150 km of Ras Al Khaimah and Fujairah, where the '
         'western end of the 3-D interface M1 passes at 40–50 km, and beyond about 130 km from Dubai and 250 km from Abu Dhabi. The '
         'large positive ε at Abu Dhabi and Dubai (2.2 and 2.0)',
      'which contribute 5–15% of the hazard at the four cities, from distances beyond about 100 km at Fujairah, 125 km at Ras Al '
      'Khaimah, 200 km at Dubai and 250 km at Abu Dhabi; the western end of the 3-D interface M1 lies 105 km from Fujairah and about '
      '150 km from Ras Al Khaimah. The large positive ε at Abu Dhabi and Dubai (2.3 and 2.1)')

    # ------------------------------------------------------------ 4.3
    E('Tall buildings in the UAE have fundamental periods of several seconds',
      'gives 0.70–0.85 times the 2475-year values of the main tree (0.73–0.85 at 475 years)',
      'gives 0.69–0.84 times the 2475-year values of the main tree (0.72–0.85 at 475 years)')
    E('Values beyond 4 s are conditional on the reduced ground-motion logic tree.', '(1.18–1.37)', '(1.19–1.39)')

    # ------------------------------------------------------------ 4.4
    d.set_par('Re-weighting the same branches as earlier studies did',
              'Re-weighting the same branches as earlier studies did changes the 2475-year PGA by 1–14% between the extreme '
              'scenarios. The difference is largest at Fujairah and Ras Al Khaimah.')
    d.set_par('Highest values:', 'Highest values: the Aldama-Bustos-type weighting at Abu Dhabi, Al Ain and Dubai; the tested '
                                 'weighting at Sharjah, Ajman and Ras Al Khaimah; the Sawires-type weighting at Umm Al Quwain; the '
                                 'fault-dominant weighting at Fujairah.')
    d.set_par('Lowest values:', 'Lowest values: the Barakat-type weighting at Sharjah, Ajman, Umm Al Quwain, Ras Al Khaimah and '
                                'Fujairah; the Sawires-type weighting at Abu Dhabi; the fault-dominant weighting at Al Ain and Dubai.')
    E('Random weight sets drawn around the tested weights', 'by only ±1–6%', 'by only ±1–5%')
    d.set_par('The crustal ground-motion model has the largest influence on the 2475-year PGA',
              'The crustal ground-motion model has the largest influence on the 2475-year PGA at all eight cities: its branches '
              'differ by a factor of 1.3–2.9. The factor is largest at Abu Dhabi (2.9) and Dubai (1.8), whose hazard comes from the '
              'most distant sources (mean distances 170 and 58 km), where the models differ in their attenuation with distance, and '
              'smallest (1.3–1.7) at Al Ain, Sharjah, Ajman, Umm Al Quwain, Ras Al Khaimah and Fujairah, whose hazard comes from '
              'sources at 17–36 km on average. The Kotha et al. (2020) backbone gives the lowest values at every city.')
    d.set_par('The Makran branch changes the 2475-year PGA by a factor of',
              'The crustal source model is second: its four alternatives change the 2475-year PGA by a factor of 1.03–1.24. Built '
              'from the same catalogue and combined with the same UAE faults, zones, smoothed seismicity and regional faults give '
              'nearly the same hazard at the cities.')
    d.set_par('The crustal source model has the smallest influence of the three decisions',
              'The Makran branch changes the 2475-year PGA by a factor of 1.00–1.06 only and SA(1.0 s) by a factor of 1.04–1.22, most '
              'at Fujairah; its influence grows with period (Section 5.3), because long-period hazard depends on how the Makran '
              'megathrust is represented.')
    d.insert_after('The Makran branch changes the 2475-year PGA by a factor of 1.00–1.06 only',
                   'The trace of the Dibba fault changes the 2475-year PGA at the cities by a factor of 1.00–1.05 and SA(1.0 s) by a '
                   'factor of 1.02–1.06; with the central part of the trace alone the 3-s motions are 4–10% lower than with the '
                   'digitised trace (Online Resource 1, Table S12). The effect is larger on the grid close to the southern part of '
                   'the digitised trace.')
    E('Separate runs and re-weightings bound the influence of the main parameters', 'by at most 19%', 'by at most 18%')
    d.set_par('The Dibba and Oman Range Frontal faults are the least constrained sources of the model (Section 3.2.3)',
              'The Dibba and Oman Range Frontal faults are the least constrained sources of the model (Section 3.2.3). Removing them '
              'altogether lowers the 2475-year PGA by 34% at Al Ain, 18% at Ras Al Khaimah and 1–9% at the other cities; at 1.0 s the '
              'reduction is 59% at Al Ain and 12–32% elsewhere. Shifting their traces by 5 km changes the 2475-year motions by up to '
              '14% at Al Ain and by at most 9% at the other cities (Online Resource 1, Table S7), and using only the central part of '
              'the Dibba trace lowers them by at most 10% at the cities (Online Resource 1, Table S12). After the crustal '
              'ground-motion model, the existence, position and activity of these two faults are therefore the largest uncertainty '
              'of the hazard, above all at Al Ain and at long periods; of this uncertainty the logic tree represents only the '
              'length of the Dibba trace, and the values given here are conditional on the fault parameters of Barakat et al. (2024).')

    # ------------------------------------------------------------ 4.5
    E('SS ranges from', '0.132 g (Abu Dhabi) to 0.709 g (Ras Al Khaimah)', '0.129 g (Abu Dhabi) to 0.687 g (Ras Al Khaimah)')
    E('SS ranges from', '0.064 g to 0.211 g', '0.061 g to 0.200 g')
    P = 'The deterministic limit of ASCE 7-16 (Section 21.2.2) is checked.'
    E(P, '= 1.17 g', '= 1.12 g')
    E(P, '= 0.41 g', '= 0.38 g')
    P = 'For the Emirate of Dubai the Dubai Building Code (Dubai Municipality, 2021) gives two sets'
    E(P, '= 0.295 g and', '= 0.288 g and')
    E(P, '= 0.111 g, are 89% and 101% of the 2%-in-50-year values of the code and 58% and 62% of its enhanced values; the 2475-year '
         'PGA (0.113 g) is 87% of the code value.',
      '= 0.105 g, are 87% and 95% of the 2%-in-50-year values of the code and 56% and 58% of its enhanced values; the 2475-year '
      'PGA (0.110 g) is 85% of the code value.')
    E(P, '(0.067, 0.085 and 0.113 g)', '(0.066, 0.083 and 0.110 g)')
    E(P, 'return periods of about 20,000 and 12,000 years', 'return periods of about 23,000 and 17,000 years')
    E(P, '0.699 g and 0.226 g in its eastern exclave of Hatta', '0.688 g and 0.218 g in its eastern exclave of Hatta')
    d.set_par('Site Class D (stiff soil, common in the coastal cities):',
              'Site Class D (stiff soil, common in the coastal cities): Abu Dhabi in SDC B; Dubai, Sharjah and Ajman in SDC C; Al '
              'Ain, Umm Al Quwain, Ras Al Khaimah and Fujairah in SDC D. Seismic detailing is therefore required in most of the UAE.')
    d.set_par('Site Classes B and C:',
              'Site Classes B and C: Abu Dhabi in SDC A; Dubai and Sharjah in SDC B; Al Ain, Ajman and Fujairah in SDC B–C; Umm Al '
              'Quwain in SDC C; Ras Al Khaimah in SDC C–D.')
    P = 'S1 reaches 0.2 g at Ras Al Khaimah'
    E(P, '(0.211 g) and at 173 of the 2,412 grid sites within the UAE (7%; maximum 0.41 g), in parts of the emirates of Ras Al '
         'Khaimah, Sharjah, Fujairah, Abu Dhabi, Dubai and Umm Al Quwain',
      '(0.200 g) and at 133 of the 2,412 grid sites within the UAE (6%; maximum 0.38 g), in parts of the emirates of Ras Al '
      'Khaimah, Fujairah, Sharjah, Abu Dhabi, Umm Al Quwain and Dubai')

    # ------------------------------------------------------------ 4.6
    d.set_par('Level at 475 years:',
              'Level at 475 years: compared with Sawires et al. (2020) the present values are 12–42% lower at Abu Dhabi, Dubai, '
              'Sharjah and Ajman, within 10% at Umm Al Quwain and Fujairah and 12–49% higher at Al Ain and Ras Al Khaimah. Compared '
              'with Barakat et al. (2024) they are within 9% at Dubai and Sharjah and 11–45% higher at Abu Dhabi, Al Ain, Ajman, Umm '
              'Al Quwain, Ras Al Khaimah and Fujairah. For Dubai, the present 475-year PGA (0.066 g) lies between the 0.054 g '
              'reported by Dubai Municipality (2008) and the 0.09 g of Sawires et al. (2020).')
    d.set_par('Level at 2475 years:',
              'Level at 2475 years: compared with Barakat et al. (2024) the present values are within 6% at Dubai, Sharjah and Ajman '
              'and 10–33% higher at Abu Dhabi, Al Ain, Umm Al Quwain, Ras Al Khaimah and Fujairah.')
    E('Source-model weights (zones 0.6, smoothed seismicity 0.4):', '−2 to +4%', '−3 to +5%')
    E('Makran as an area zone only:', '−4 to −1%', '−1 to 0%')
    P = 'Together these choices change the present 475-year PGA'
    E(P, 'from 58–153% to 69–169% of the published values', 'from 58–148% to 68–165% of the published values')
    E(P, 'the present values remain 5–31% below the published ones; at Al Ain, Umm Al Quwain and Ras Al Khaimah they are 109–169% of',
      'the present values remain 5–32% below the published ones; at Al Ain, Umm Al Quwain and Ras Al Khaimah they are 109–165% of')

    # ------------------------------------------------------------ 5.1
    E('The published activity rates of the hazard model were fitted to the whole catalogue to 2019',
      'contribute 29–86% of the 2475-year PGA hazard at the cities. If the 2011–2019 rate of Mw 5–6 events, 1.55 times the '
      'long-term rate, persists, the 2475-year hazard would be 5–14% higher',
      'contribute 30–90% of the 2475-year PGA hazard at the cities. If the 2011–2019 rate of Mw 5–6 events, 1.55 times the '
      'long-term rate, persists, the 2475-year hazard would be 5–15% higher')

    # ------------------------------------------------------------ 5.2
    P = 'The present values are of the same order as those of the two most recent studies'
    E(P, 'it is within 8% at Dubai, Sharjah and Ajman and 12–38% higher', 'it is within 6% at Dubai, Sharjah and Ajman and 10–33% higher')
    E(P, 'the 475-year PGA (0.067 g)', 'the 475-year PGA (0.066 g)')
    E('The ground-motion models. The tornado analysis shows', 'a factor of 1.8 at Dubai and 2.7 at Abu Dhabi',
      'a factor of 1.8 at Dubai and 2.9 at Abu Dhabi')
    E('The source representation. The choice between zones', 'differ by at most 22%', 'differ by at most 24%')
    E('Re-weighting the same branches in the manner of earlier studies', 'by 5–25%', 'by 1–14%')
    P = 'Within this model the result is robust to the crustal weights'
    E(P, 'by only ±1–6%', 'by only ±1–5%')
    E(P, 'removing the two UAE faults lowers it by up to 35% (at Al Ain), and the choice of crustal ground-motion model changes it '
         'by a factor of 1.3–2.7',
      'removing the two UAE faults lowers it by up to 34% (at Al Ain), and the choice of crustal ground-motion model changes it '
      'by a factor of 1.3–2.9')

    # ------------------------------------------------------------ 5.3
    d.set_par('The Makran representation affects short-period hazard modestly',
              'With the 3-D interface ended at the Zendan–Minab fault system, the Makran representation hardly affects the '
              'short-period hazard at the cities and is of second order at long periods: at 1 s, the Makran branches change the '
              'hazard at Dubai by a factor of 1.1. Over the eight cities the factor between the nine Makran branches is 1.0–1.2 at '
              '1 s and 1.1–1.3 at 4 s in the main logic tree, and 1.2–1.5 at 3–5 s in the long-period tree (Online Resource 1, Table '
              'S11). The western limit of the interface matters more than its weights: if the interface is continued to Musandam, as '
              'in the EMME14/GEM geometry, the factor between the Makran branches at 1 s rises to 1.1–1.8, and the 2475-year PGA is '
              'about 5% higher at Fujairah and 3% higher at Ras Al Khaimah. This matters for the many tall buildings of the UAE, '
              'whose fundamental periods are several seconds.')
    E('The Makran weights rest on a single large earthquake (1945)',
      'the 2475-year hazard at the cities rises by 0–7%, mostly at long periods; excluding the 1945 event lowers it by 0–3%',
      'the 2475-year hazard at the cities rises by 0–2%, mostly at long periods; excluding the 1945 event lowers it by 0–2%')

    # ------------------------------------------------------------ 5.4
    E('The values are mapped regional values on reference rock.', 'at Ras Al Khaimah and at 7% of the grid sites',
      'at Ras Al Khaimah and at 6% of the grid sites')
    P = 'For the Emirate of Dubai the code gives'
    E(P, '0.295 g and 0.111 g, are 89% and 101% of the former and 58% and 62% of the latter',
      '0.288 g and 0.105 g, are 87% and 95% of the former and 56% and 58% of the latter')
    E(P, 'a margin of a factor of about 1.6–1.7 with respect to the mean hazard of this study, corresponding to return periods of '
         'about 12,000 years or more',
      'a margin of a factor of about 1.7–1.8 with respect to the mean hazard of this study, corresponding to return periods of '
      'about 17,000 years or more')

    # ------------------------------------------------------------ 5.5 limitations
    E('Recent rate of moderate earthquakes.', 'by up to 14%', 'by up to 15%')
    d.set_par('Faults of the UAE.',
              'Faults of the UAE. The Dibba and Oman Range Frontal faults are the least constrained sources of the model: their slip '
              'rates are small and uncertain and their traces are digitised from a published figure. The test does not address them, '
              'and no branch represents the possibility that they are less active or inactive; only the length of the Dibba trace '
              'is a branch of the logic tree, with weights set by judgement. They contribute 3–65% of the 2475-year PGA hazard at the '
              'cities; without them the 2475-year PGA is lower by 34% at Al Ain, 18% at Ras Al Khaimah and 1–9% at the other cities, '
              'and shifting the traces by 5 km changes it by up to 14% (Section 4.4; Online Resource 1, Tables S7 and S12). The '
              'values near the two faults, including the grid maxima, are therefore conditional on the fault parameters of Barakat '
              'et al. (2024).')
    d.insert_after('Faults of the UAE.',
                   'Sources outside the zones and the western limit of the Makran. The crustal models contain no source outside the '
                   'published zones. Seven of the 66 earthquakes of magnitude 5 and above of the test period lie outside them and are '
                   'not part of the test (Online Resource 1, Table S13), among them the 2013 Balochistan earthquake (moment magnitude 7.8), a strike-slip '
                   'rupture of the overriding wedge about 900 km from the nearest of the eight cities; it lies beyond the '
                   'integration distance, but the model has no source for such earthquakes nearer to the UAE. The 3-D interface is '
                   'ended at the Zendan–Minab fault system by judgement; continuing it to Musandam raises the 2475-year PGA by about '
                   '5% at Fujairah and 3% at Ras Al Khaimah (Section 5.3).')

    # ------------------------------------------------------------ 6 conclusions
    E('Hazard levels: the mean PGA on rock', '(0.029–0.045 g) to Ras Al Khaimah (0.148–0.296 g)',
      '(0.029–0.044 g) to Ras Al Khaimah (0.145–0.286 g)')
    E('Hazard levels: the mean PGA on rock', 'reaches 0.50 g on the national grid', 'reaches 0.48 g on the national grid')
    P = 'Effect of the weights:'
    E(P, 'changes the 2475-year PGA by 5–25%, and random perturbations of the tested weights by at most ±6%',
      'changes the 2475-year PGA by 1–14%, and random perturbations of the tested weights by at most ±5%')
    E(P, 'by at most 19% and the 3-s motions by at most 29%', 'by at most 18% and the 3-s motions by at most 30%')
    P = 'Dominant uncertainties:'
    E(P, '(a factor of 1.3–2.7 between its branches', '(a factor of 1.3–2.9 between its branches')
    E(P, 'The Dibba and Oman Range Frontal faults, which are part of every branch, contribute 3–65% of the 2475-year PGA hazard; '
         'without them the PGA would be 35% lower at Al Ain.',
      'The Dibba and Oman Range Frontal faults contribute 3–65% of the 2475-year PGA hazard; without them the PGA would be 34% '
      'lower at Al Ain. The representation of the Makran changes the 2475-year PGA at the cities by at most 6% once the interface '
      'is ended at the Zendan–Minab fault system.')
    P = 'Design parameters: the ASCE 7-16 risk-targeted parameters'
    E(P, '= 0.13–0.71 g and', '= 0.13–0.69 g and')
    E(P, '= 0.06–0.21 g at the eight main cities and reach 1.17 g and 0.41 g on the national grid. On Site Class D and for Risk '
         'Categories I–III, Al Ain, Ajman, Umm Al Quwain, Ras Al Khaimah and Fujairah fall into SDC D; Dubai and Sharjah into SDC C',
      '= 0.06–0.20 g at the eight main cities and reach 1.12 g and 0.38 g on the national grid. On Site Class D and for Risk '
      'Categories I–III, Al Ain, Umm Al Quwain, Ras Al Khaimah and Fujairah fall into SDC D; Dubai, Sharjah and Ajman into SDC C')
    P = 'Relation to the Dubai Building Code:'
    E(P, 'are 89% and 101% of the 2%-in-50-year values', 'are 87% and 95% of the 2%-in-50-year values')
    E(P, 'and 58% and 62% of its enhanced design values', 'and 56% and 58% of its enhanced design values')
