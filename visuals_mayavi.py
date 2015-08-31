# -*- coding: utf-8 -*-

from __future__ import (absolute_import, print_function,
                        division, unicode_literals)

# import matplotlib.pyplot as plt
# import pylab
# from mpl_toolkits.mplot3d import Axes3D

from mayavi import mlab

import click

from data_manager import PathManager, DataManager

class Plot(object):

    def __init__(self, dm, sheet, neighbour='', highlights=[], quiver=False):
        assert type(dm) == DataManager
        self.dm = dm
        self.sheet = sheet
        self.coords = self.dm.array(self.sheet)
        self.highlights = (highlights or 
                           list(range(len(self.dm.simplices))))
        if neighbour == '':
            self.fig, self.ax = self.create_fig(quiver=quiver)
        else:
            self.fig, self.ax = self.create_triangle_plot(idx=highlights[0],
                                                          by=neighbour,
                                                          quiver=quiver)

    def create_fig(self, quiver=False):
        fig = plt.figure()
        ax = fig.add_subplot(111, projection='3d')

        ax.set_xlabel('x')
        ax.set_ylabel('y')
        ax.set_zlabel('z')

        self._quiver_or_scatter(ax, quiver)

        tets = self.coords[self.dm.simplices]

        for tet in tets[self.highlights]:
            ax.plot_trisurf(tet[:, 0],
                            tet[:, 1],
                            tet[:, 2],
                            alpha=0.1)

        tet_centroids = self.dm.tetrahedron_centroids(self.sheet)
        for idx, coords in enumerate(tet_centroids):
            if idx in self.highlights:
                x, y, z = coords
                label = str(idx)
                ax.text(x, y, z, label)
        return fig, ax

    def create_triangle_plot(self, idx=0, by='edge', quiver=False):
        fig = plt.figure()
        ax = fig.add_subplot(111, projection='3d')

        ax.set_xlabel('x')
        ax.set_ylabel('y')
        ax.set_zlabel('z')

        self._quiver_or_scatter(ax, quiver)
        
        nghbrs = self.dm.find_triangle_neighbours(self.dm.all_triangles[idx],
                                         by=by)
        nghbr_coords = self.coords[nghbrs]
        # nghbr_coords = self.dm.vertices[nghbrs]

        for neighbour in nghbr_coords:
            ax.plot_trisurf(neighbour[:, 0],
                            neighbour[:, 1],
                            neighbour[:, 2],
                            alpha=0.1)

        highlighted_tri = self.coords[self.dm.all_triangles[idx]]
        # highlighted_tri = self.dm.vertices[self.dm.all_triangle_vertices[idx]]
        ax.plot_trisurf(highlighted_tri[:, 0],
                        highlighted_tri[:, 1],
                        highlighted_tri[:, 2],
                        alpha=1)

        return fig, ax

    def _quiver_or_scatter(self, ax, quiver):
        if quiver:
            # TODO: have we found a bug in mpl3d quiver plot
            x = self.dm.array('Before')[:,0]
            y = self.dm.array('Before')[:,1]
            z = self.dm.array('Before')[:,2]
            u = self.dm.array('After')[:,0] - self.dm.array('Before')[:,0]
            v = self.dm.array('After')[:,1] - self.dm.array('Before')[:,1]
            w = self.dm.array('After')[:,2] - self.dm.array('Before')[:,2]
            mlab.quiver(x, y, z, u, v, w, length=1, lw=2)
        else:
            mlab.scatter(xs=self.dm.array('Before')[:, 0],
                       ys=self.dm.array('Before')[:, 1],
                       zs=self.dm.array('Before')[:, 2], color='steelblue')
            mlab.scatter(xs=self.dm.array('After')[:, 0],
                       ys=self.dm.array('After')[:, 1],
                       zs=self.dm.array('After')[:, 2], color='red')

    def show(self):
        message = ('\nPlot will be shown in a separate, interactive window.\n'
                   'Close that window to end this session.\n')
        click.echo(message)
        pylab.show()
        click.echo('Plotting completed.\n')

if __name__ == '__main__':
    dm = DataManager('./data/MockPoints_09.xlsx')
    sheet = 'Before'
    highlights = [7, 8, 9]

    plot = Plot(dm, sheet, highlights)
    plot.show()
