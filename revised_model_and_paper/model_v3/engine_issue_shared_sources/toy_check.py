import sys, logging, numpy
logging.basicConfig(level=logging.ERROR)
from openquake.commonlib import readinput
from openquake.hazardlib import source_reader as sr
from openquake.hazardlib.calc.hazard_curve import calc_hazard_curves
from openquake.hazardlib import valid
from openquake.hazardlib.site import Site, SiteCollection
from openquake.hazardlib.geo import Point
def main():
    for tag in ('noext', 'ext'):
        oq = readinput.get_oqparam('job_%s.ini' % tag)
        csm = readinput.get_composite_source_model(oq)
        flt = csm.full_lt
        print('\n=== logic tree %s: %d source-model paths, %d source groups' % (
            'WITH extendModel' if tag == 'ext' else 'without extendModel', len(flt.sm_rlzs), len(csm.src_groups)))
        sites = SiteCollection([Site(Point(0., 0.), 760., 40., 1.0)])
        gs = {'Active Shallow Crust': valid.gsim('BooreAtkinson2008')}
        for r in flt.sm_rlzs:
            srcs = [s for g in csm.src_groups for s in g if r.ordinal in [int(x) % 2**24 for x in sr.trt_smrs(s)]]
            ids = sorted(s.source_id.split(';')[0] for s in srcs)
            hc = calc_hazard_curves(srcs, sites, {'PGA': [0.1]}, gs, truncation_level=3.0, maximum_distance=400.)
            print('  path %-6s sources used: %-28s  P(PGA>0.1g in 50 yr) = %.4f' % ('_'.join(r.lt_path), ids, hc['PGA'][0, 0]))

if __name__ == '__main__':
    main()
