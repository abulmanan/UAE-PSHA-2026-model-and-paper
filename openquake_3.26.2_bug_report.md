### Summary

In a `classical` calculation with engine 3.26.2, the mean hazard comes out about **3 times lower** as soon as the number of sites exceeds `max_sites_disagg`, for the same model and the same sites. Raising `max_sites_disagg` above the site count restores the original values. There is no error and no warning, so the wrong numbers are easy to take at face value.

### Observed

Same source model, same GMPE logic tree, same IMTLs. The quantity is the mean PGA hazard at one site (Dubai, lon 55.2708 lat 25.2048, Vs30 760 m/s) for a 475-yr return period:

| Run | Sites in the job | `max_sites_disagg` | Dubai PGA, 475 yr |
|---|---|---|---|
| A | 8 cities | 100 | **0.046 g** |
| B | the same 8 cities + 300 grid sites | 100 (default-like, < N) | **0.015 g** |
| C | the same 308 sites as B | 400 (>= N) | **0.046 g** |

So the result at an unchanged site depends on how many other sites are in the job, and on `max_sites_disagg`, which I would expect to affect only disaggregation and storage, not the mean hazard curves. B is a factor of ~3 low.

Run B also reported fewer source groups than runs A and C (11 against 14 for this model). I noted that at the time rather than saving the log; I can re-run and attach both logs if that is useful.

### Model

| | |
|---|---|
| `calculation_mode` | `classical`, `number_of_logic_tree_samples = 0` |
| Source model LT | 4 `sourceModel` branches x 9 `extendModel` branches (alternative Makran representations) |
| Source groups | 14 (Active Shallow Crust, Subduction IntraSlab, Subduction Interface) |
| GMPE LT | 2,160 realizations |
| Sources | area zones, 42 simple faults, multi-point smoothed seismicity, one complex fault (3-D subduction interface) |
| `maximum_distance` | `{'Active Shallow Crust': 300., 'Subduction IntraSlab': 300., 'Subduction Interface': 500., 'default': 300.}` |
| `ps_grid_spacing` | 25.0 |
| IMTLs | 11 IMTs (PGA to SA(4.0)), 30 levels each |

The sites are spread over about 5 degrees of longitude, and the dominant long-period contribution comes from the Makran interface source roughly 400-500 km away.

### Possible cause

This looks like the reduced prefiltering that is used when the job has more sites than `max_sites_disagg`. In `openquake/calculators/preclassical.py`, `populate_csm`:

```python
if sites and not self.few_sites:
    # in SAM from 539,831 -> 11,430 sites
    lowres = sites.lower_res(res=4)[0]  # res=4 ~39 km
    sf = SourceFilter(lowres, oq.maximum_distance)
    sf.multiplier = len(sites) / len(lowres)
elif sites:
    sf = SourceFilter(sites, oq.maximum_distance)
```

with `few_sites == len(sitecol.complete) <= oq.max_sites_disagg` (`calculators/base.py`). The source weights and `nsites` are then derived from that collapsed collection (`filter_weight`: `src.nsites = len(sf.close_sids(src))`, with the comment that it is approximate because the sites are sampled), and `ContextMaker.estimate_weight` returns `EPS` for `src.nsites == 0` ("was discarded by the prefiltering"). Groups that end up with no weight are skipped in `CompositeSourceModel.split` (`hazardlib/source_group.py`):

```python
if sg.weight == 0:
    continue
```

If a distant source or a whole group survives the real filter but not the ~39 km hexagon-collapsed one, it would be dropped from the calculation with no message, which would match both the missing groups and the factor of 3. That is a hypothesis from reading the code, not something I have confirmed.

### Environment

- engine 3.26.2 (installer package), Windows 11, single machine, `oq engine --run`
- also seen with the jobs split into 10 chunks of 281 sites each; every chunk needed `max_sites_disagg >= 281` to agree with the 8-site run

### Notes

Whatever the cause, it would help a lot if the engine either used the full site collection for the prefiltering, or warned when a source group is discarded at this step. A silent factor of 3 in the mean hazard is hard to catch in a national-scale run; I only found it because the grid values disagreed with a city run at the same coordinates.

Happy to provide the complete model (source model files, both logic trees, job files, site files) and the engine logs for the three runs above. The model is not public yet, so tell me where to send it, or I can attach a cut-down version here.
