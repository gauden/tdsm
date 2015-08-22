# -*- coding: utf-8 -*-

from __future__ import (absolute_import, print_function,
                        division, unicode_literals)

import random

import matplotlib.pyplot as plt
import pylab
from mpl_toolkits.mplot3d import Axes3D

import numpy as np

import click

from data_manager import PathManager, DataManager

class Plot(object):

    def __init__(self, dm, sheet, title='',
                 neighbour='', highlights=[],
                 quiver=False, masking=None):
        assert type(dm) == DataManager
        self.dm = dm
        self.sheet = sheet
        self.coords = self.dm.array(self.sheet)
        self.highlights = (highlights or 
                           list(range(len(self.dm.simplices))))

        self.fig, self.ax = self._set_up_fig(title)

        if quiver:
            self.add_quiver(masking=masking)

        # if neighbour == '':
        #     self.fig, self.ax = self.create_fig(quiver=quiver)
        # else:
        #     hi = highlights[0] if highlights else []
        #     self.fig, self.ax = self.create_triangle_plot(idx=hi,
        #                                                   by=neighbour,
        #                                                   quiver=quiver)

    def _set_up_fig(self, title=''):
        fig = plt.figure()
        ax = fig.add_subplot(111, projection='3d')

        ax.set_xlabel('x')
        ax.set_xticks([])
        ax.set_ylabel('y')
        ax.set_yticks([])
        ax.set_zlabel('z')
        ax.set_zticks([])

        if title:
            ax.set_title(title)

        return fig, ax

    def add_tetra_layer(self):
        tets = self.coords[self.dm.simplices]

        for tet in tets[self.highlights]:
            self.ax.plot_trisurf(tet[:, 0],
                                 tet[:, 1],
                                 tet[:, 2],
                                 alpha=0.1)

        tet_centroids = self.dm.tetrahedron_centroids(self.sheet)
        for idx, coords in enumerate(tet_centroids):
            if idx in self.highlights:
                x, y, z = coords
                label = str(idx)
                self.ax.text(x, y, z, label)

    def add_triangle_layer(self,
                           idx=[], by='edge',
                           quiver=False):
        if idx:
            nghbrs = self.dm.find_neighbours(self.dm.all_triangles[idx],
                                             by=by)
            nghbr_coords = self.coords[nghbrs]
            # nghbr_coords = self.dm.vertices[nghbrs]

            for neighbour in nghbr_coords:
                self.ax.plot_trisurf(neighbour[:, 0],
                                     neighbour[:, 1],
                                     neighbour[:, 2],
                                     alpha=0.1)

            highlighted_tri = self.coords[self.dm.all_triangles[idx]]
            self.ax.plot_trisurf(highlighted_tri[:, 0],
                                 highlighted_tri[:, 1],
                                 highlighted_tri[:, 2],
                                 alpha=1)

    def add_scatter(self, xs=[], ys=[], zs=[],
                    color='steelblue'):
        if type(xs) == list and xs == []:
            xs = self.dm.array('Before')[:, 0]
            ys = self.dm.array('Before')[:, 1]
            zs = self.dm.array('Before')[:, 2]
        self.ax.scatter(xs, ys, zs, color=color)

    def add_quiver(self,
                   before=np.array([]),
                   after=np.array([]),
                   components=np.array([]),
                   scale=1,
                   masking=None):
        # TODO: modify the CLI to allow parameters to be passed to the Quiver function
        if after.size != 0 and components.size != 0: 
            # print('Using After and Components')
            before = after - components
        elif components.size != 0 and before.size != 0: 
            # print('Using Before and Components')
            after = before + components
        elif after.size != 0 and before.size != 0: 
            # print('Using Before and Components')
            components = after - before
        else:
            # print('Not enough coordinates submitted. Using defaults')
            after = self.dm.lengths_df[['x_centroid_After',
                                        'y_centroid_After',
                                        'z_centroid_After']].values
            norm_strains = self.dm.strains_df[['norm_x_strain',
                                               'norm_y_strain',
                                               'norm_z_strain']].values
            components = np.column_stack([norm_strains[:,0] * self.dm.dim.x,
                                          norm_strains[:,1] * self.dm.dim.y,
                                          norm_strains[:,2] * self.dm.dim.z])
            before = after - components
            scale = 0.1

        if masking:
            index_array = np.arange(len(after))
            np.random.shuffle(index_array)
            before = before[index_array[:masking]]
            after = after[index_array[:masking]]
            components = components[index_array[:masking]]
        
        x = after[:,0]
        y = after[:,1]
        z = after[:,2]
        u = components[:,0]
        v = components[:,1]
        w = components[:,2]
        for idx, arrow in enumerate(zip(x, y, z, u, v, w)):
            xa, ya, za, ua, va, wa = arrow
            dist = np.linalg.norm(after[idx] - before[idx])
            self.ax.quiver(xa, ya, za, ua, va, wa,
                           length=dist*scale, lw=2)

    def show(self):
        message = ('\nPlot will be shown in a separate, interactive window.\n'
                   'Close that window to end this session.\n')
        click.echo(message)
        pylab.show()
        click.echo('Plotting completed.\n')

if __name__ == '__main__':
    dm = DataManager('/Users/gauden/Desktop/neural/XY10degRotation.xlsx',
                     dim='512, 1024, 20')
    sheet = 'Before'
    highlights = [7, 8, 9]

    plot = Plot(dm, sheet)
    plot.add_quiver(masking=100)
    plot.show()