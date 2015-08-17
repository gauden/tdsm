# -*- coding: utf-8 -*-

from __future__ import (absolute_import, print_function,
                        division, unicode_literals)

import matplotlib.pyplot as plt
import pylab
from mpl_toolkits.mplot3d import Axes3D

from data_manager import DataManager


path = './data/MockPoints_09.xlsx'
sheet = 'Before'
highlighted_tets = [5,]
dm = DataManager(path)
ary = dm.array(sheet)



fig = plt.figure()
ax = fig.add_subplot(111, projection='3d')

ax.set_xlabel('x')
ax.set_ylabel('y')
ax.set_zlabel('z')

ax.scatter(xs=ary[:, 0],
           ys=ary[:, 1],
           zs=ary[:, 2])

tets = dm.array(sheet)[dm.tet_vertices]

for tet in tets[highlighted_tets]:
    ax.plot_trisurf(tet[:, 0],
                    tet[:, 1],
                    tet[:, 2],
                    alpha=0.1)

for idx, coords in enumerate(dm.tetrahedron_centroids(sheet)):
    if idx in highlighted_tets:
        x, y, z = coords
        label = '{}'.format(idx)
        ax.text(x, y, z, label)

pylab.show()

