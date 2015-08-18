# -*- coding: utf-8 -*-

from __future__ import (absolute_import, print_function,
                        division, unicode_literals)

import matplotlib.pyplot as plt
import pylab
from mpl_toolkits.mplot3d import Axes3D

import click

from data_manager import PathManager, DataManager

class Plot(object):

    def __init__(self, dm, sheet, neighbour='', highlights=[]):
        assert type(dm) == DataManager
        self.dm = dm
        self.sheet = sheet
        self.highlights = (highlights or 
                           list(range(len(self.dm.simplices))))
        if neighbour == '':
            self.fig, self.ax = self.create_fig()
        else:
            self.fig, self.ax = self.create_triangle_plot(idx=highlights[0],
                                                          by=neighbour)

    def create_fig(self):
        fig = plt.figure()
        ax = fig.add_subplot(111, projection='3d')

        ax.set_xlabel('x')
        ax.set_ylabel('y')
        ax.set_zlabel('z')

        ax.scatter(xs=self.dm.vertices[:, 0],
                   ys=self.dm.vertices[:, 1],
                   zs=self.dm.vertices[:, 2])

        tets = self.dm.array(self.sheet)[self.dm.simplices]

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

    def create_triangle_plot(self, idx=0, by='edge'):
        fig = plt.figure()
        ax = fig.add_subplot(111, projection='3d')

        ax.set_xlabel('x')
        ax.set_ylabel('y')
        ax.set_zlabel('z')

        ax.scatter(xs=self.dm.vertices[:, 0],
                   ys=self.dm.vertices[:, 1],
                   zs=self.dm.vertices[:, 2])
        
        nghbrs = self.dm.find_neighbours(self.dm.all_triangles[idx],
                                         by=by)
        nghbr_coords = self.dm.vertices[nghbrs]

        for neighbour in nghbr_coords:
            ax.plot_trisurf(neighbour[:, 0],
                            neighbour[:, 1],
                            neighbour[:, 2],
                            alpha=0.1)

        highlighted_tri = self.dm.vertices[self.dm.all_triangles[idx]]
        ax.plot_trisurf(highlighted_tri[:, 0],
                        highlighted_tri[:, 1],
                        highlighted_tri[:, 2],
                        alpha=1)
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
