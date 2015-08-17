# -*- coding: utf-8 -*-

from __future__ import (absolute_import, print_function,
                        division, unicode_literals)

import matplotlib.pyplot as plt
import pylab
from mpl_toolkits.mplot3d import Axes3D

import click

from data_manager import PathManager, DataManager

class Plot(object):

    def __init__(self, dm, sheet, highlights=[]):
        assert type(dm) == DataManager
        self.dm = dm
        self.sheet = sheet
        self.highlights = (highlights or 
                           list(range(len(self.dm.tet_vertices))))
        self.fig, self.ax = self.create_fig()

    def create_fig(self):
        fig = plt.figure()
        ax = fig.add_subplot(111, projection='3d')
        ary = self.dm.array(self.sheet)

        ax.set_xlabel('x')
        ax.set_ylabel('y')
        ax.set_zlabel('z')

        ax.scatter(xs=ary[:, 0],
                   ys=ary[:, 1],
                   zs=ary[:, 2])

        tets = self.dm.array(self.sheet)[self.dm.tet_vertices]

        for tet in tets[self.highlights]:
            ax.plot_trisurf(tet[:, 0],
                            tet[:, 1],
                            tet[:, 2],
                            alpha=0.1)

        tet_centroids = self.dm.tetrahedron_centroids(self.sheet)
        for idx, coords in enumerate(tet_centroids):
            if idx in self.highlights:
                x, y, z = coords
                label = '{}'.format(idx)
                ax.text(x, y, z, label)
        return fig, ax

    def show(self):
        message = ('\nPlot will be shown in a separate, interactive window.\n'
                   'Close that window to terminate this program.\n')
        click.echo(message)
        pylab.show()
        click.echo('Plotting completed.\n')

if __name__ == '__main__':
    dm = DataManager('./data/MockPoints_09.xlsx')
    sheet = 'Before'
    highlights = [7, 8, 9]

    plot = Plot(dm, sheet, highlights)
    plot.show()
