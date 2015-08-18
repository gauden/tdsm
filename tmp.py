# -*- coding: utf-8 -*-

from __future__ import (absolute_import, print_function,
                        division, unicode_literals)

from pprint import pprint
from itertools import combinations

import matplotlib.pyplot as plt
import pylab
from mpl_toolkits.mplot3d import Axes3D

import numpy as np

from data_manager import DataManager

def create_triangle_plot(dm, idx=0, by='edge'):
    fig = plt.figure()
    ax = fig.add_subplot(111, projection='3d')
    
    nghbrs = dm.find_neighbours(dm.all_triangles[idx],
                                by=by)
    nghbr_coords = dm.vertices[nghbrs]

    ax.set_xlabel('x')
    ax.set_ylabel('y')
    ax.set_zlabel('z')

    ax.scatter(xs=dm.vertices[:, 0],
               ys=dm.vertices[:, 1],
               zs=dm.vertices[:, 2])

    for neighbour in nghbr_coords:
        ax.plot_trisurf(neighbour[:, 0],
                        neighbour[:, 1],
                        neighbour[:, 2],
                        alpha=0.1)

    highlighted_tri = dm.vertices[dm.all_triangles[idx]]
    # print(highlighted_tri[:, 0],highlighted_tri[:, 1], highlighted_tri[:, 2])
    ax.plot_trisurf(highlighted_tri[:, 0],
                    highlighted_tri[:, 1],
                    highlighted_tri[:, 2],
                    alpha=1)

    # tet_centroids = self.dm.tetrahedron_centroids(self.sheet)
    # for idx, coords in enumerate(tet_centroids):
    #     if idx in self.highlights:
    #         x, y, z = coords
    #         label = '{}'.format(idx)
    #         ax.text(x, y, z, label)
    return fig, ax


if __name__ == '__main__':
    path = './data/MockPoints_09.xlsx'
    sheet = 'Before'
    dm = DataManager(path)
    ary = dm.array(sheet)
    idx = 200

    # get the first triangle
    # test_tri = dm.all_triangles[idx]

    # find all neighbours by vertex
    # nghbrs = dm.find_neighbours(test_tri, by='edge')
    
    create_triangle_plot(dm, idx)
    pylab.show()

    # print(idx)
    # print(dm.all_triangles[idx])
    # print(len(dm.find_neighbours(dm.all_triangles[idx])))
    # print(dm.all_triangles[100])
    # print(dm.find_neighbours(dm.all_triangles[idx], by='vertex'))
