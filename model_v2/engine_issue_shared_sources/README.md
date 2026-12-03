# OpenQuake 3.26.2: a source shared by several sourceModel branches is dropped when the tree has an extendModel level

Written for: the OpenQuake engine developers (to be posted as an issue).

## Summary

If the same source (same id, same content) is present in the files of two or
more `sourceModel` branches, and the source-model logic tree also contains an
`extendModel` branch set, the source is attached to the realisations of the
first `sourceModel` branch only. The other branches are computed without it.
There is no error and no warning. Without the `extendModel` level the same
files give the correct result.

## Reproduction (this folder, a few seconds)

Two source models `ssm/smA.xml` and `ssm/smB.xml` each contain the identical
point source `COMMON` close to the site, plus one distant source of their own.
`ssmLT_noext.xml` has the two `sourceModel` branches only; `ssmLT_ext.xml` adds
an `extendModel` branch set with two distant sources (`ssm/ext1.xml`,
`ssm/ext2.xml`).

    set OQ_DISTRIBUTE=no
    python toy_check.py

Output with engine 3.26.2 (Windows installer):

    === logic tree without extendModel: 2 source-model paths, 3 source groups
      path A      sources used: ['COMMON', 'ONLY_A']          P(PGA>0.1g in 50 yr) = 0.5812
      path B      sources used: ['COMMON', 'ONLY_B']          P(PGA>0.1g in 50 yr) = 0.5812

    === logic tree WITH extendModel: 4 source-model paths, 4 source groups
      path A_e1   sources used: ['COMMON', 'EXT1', 'ONLY_A']  P(PGA>0.1g in 50 yr) = 0.5812
      path A_e2   sources used: ['COMMON', 'EXT2', 'ONLY_A']  P(PGA>0.1g in 50 yr) = 0.5812
      path B_e1   sources used: ['EXT1', 'ONLY_B']            P(PGA>0.1g in 50 yr) = 0.0000
      path B_e2   sources used: ['EXT2', 'ONLY_B']            P(PGA>0.1g in 50 yr) = 0.0000

`toy_check.py` builds the composite source model with
`readinput.get_composite_source_model` and lists, for every source-model path,
the sources whose `trt_smrs` contain the path. `job_ext.ini` and `job_noext.ini`
are complete classical jobs for the same two trees.

## Probable cause

`openquake/hazardlib/source_reader.py`, `reduce_sources`:

    for srcs in general.groupby(unique, checksum).values():
        src = srcs[0]
        if len(srcs) > 1 and len(src.sampling) == 1:
            src.sampling = numpy.concatenate([s.sampling for s in srcs])
        out.append(src)

With an `extendModel` level each `sourceModel` branch spans several
source-model realisations, so `src.sampling` of every copy already holds several
records and `len(src.sampling) == 1` is false. The records of the other copies
are then not concatenated and only the first copy survives, attached to the
realisations of its own branch.

## Effect in a real model

Logic tree: 4 `sourceModel` branches x 9 `extendModel` branches (alternative
representations of a subduction interface), 2,160 realisations. Intraslab area
zones and two fault sources were identical in all four source-model files, six
area zones were identical in two of them and 40 faults in two others. The
calculation reported 14 source groups instead of 17, and the mean hazard was
low by roughly 10-40 % depending on the site; one of the four source models ran
with four area zones only. The run finished normally and the city and grid
calculations agreed with each other, so the usual consistency checks did not
reveal it. Giving every source an id unique to its file avoids the problem.

## Suggestion

Concatenate the sampling records of all copies regardless of their length, or
raise an error when sources with the same id and checksum belong to different
`sourceModel` branches of a tree with `extendModel`.
