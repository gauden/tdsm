# -*- coding: utf-8 -*-
"""Python 2.7 driver: run the published DataManager on each fixture workbook
and dump every result table to CSV. Run inside the legacy container by
make_golden.sh; not part of the Python 3 package.
"""
from __future__ import print_function, unicode_literals

import glob
import os
import shutil
import sys

import numpy
import pandas
import scipy

sys.path.insert(0, '/published')
from data_manager import DataManager  # noqa: E402

print('python', sys.version.split()[0], 'numpy', numpy.__version__,
      'scipy', scipy.__version__, 'pandas', pandas.__version__)

for src in sorted(glob.glob('/fixtures/*.xlsx')):
    name = os.path.splitext(os.path.basename(src))[0]
    work = os.path.join('/tmp/run', name)
    os.makedirs(work)
    path = os.path.join(work, name + '.xlsx')
    shutil.copy(src, path)

    dm = DataManager(path, dim='512, 1024, 20')
    out = os.path.join('/golden', name)
    if not os.path.isdir(out):
        os.makedirs(out)
    tables = [
        (dm.strains_df, 'Strain'), (dm.shear_df, 'Shear'),
        (dm.lengths_df, 'Lengths'), (dm.edges_df, 'Edges'),
        (dm.areas_df, 'Areas'), (dm.volumes_df, 'Volumes'),
        (dm.displace_df_orig, 'Displacement_Origin'),
        (dm.displace_df_mean, 'Displacement_Mean'),
    ]
    for df, sheet in tables:
        df.to_csv(os.path.join(out, sheet + '.csv'), float_format='%.17g')
    print(name, 'ok:', ', '.join('%s=%d' % (s, len(d)) for d, s in tables))
