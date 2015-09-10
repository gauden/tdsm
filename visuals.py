# -*- coding: utf-8 -*-

from __future__ import (absolute_import, print_function,
                        division, unicode_literals)

import os
import glob
import random

import matplotlib.pyplot as plt
import pylab
from mpl_toolkits.mplot3d import Axes3D

import numpy as np 

import click
import time
from wand.image import Image
from data_manager import PathManager, DataManager


CLR_WIREFRAME = '#d9544d'  # xkcd pale red
CLR_ARROWS = '#3b5b92'  # xkcd denim blue


class Plot(object):

    def __init__(self, dm, sheet, title='',
                 neighbour='', highlights=[],
                 quiver=False, quiver_data='orig', masking=None, scale=1.0,
                 seed=1234, wireframe=True, anim=False,
                 anim_fn=''):
        assert type(dm) == DataManager
        self.dm = dm
        self.sheet = sheet if sheet else 'Before'
        self.anim = anim

        np.random.seed(seed)

        self.coords = self.dm.array(self.sheet)
        self.highlights = (highlights or 
                           list(range(len(self.dm.simplices))))

        self.fig, self.ax = self._set_up_fig(title)

        if quiver:
            self.add_quiver(masking=masking,
                            scale=scale,
                            arrow_data=quiver_data)

        if wireframe:
            self.add_wireframe()

        if self.anim:
            self.create_anim(anim_fn)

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

        min_val, max_val = self.dm.dim.min, self.dm.dim.max
        ax.set_xlabel('x')
        ax.set_xticks([])
        # ax.set_xlim(min_val, max_val)
        ax.set_ylabel('y')
        ax.set_yticks([])
        # ax.set_ylim(min_val, max_val)
        ax.set_zlabel('z')
        ax.set_zticks([])
        # ax.set_zlim(min_val, max_val)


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
            nghbrs = self.dm.find_triangle_neighbours(self.dm.all_triangles[idx],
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
                   masking=None,
                   arrow_data='orig'):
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
            # after = self.dm.lengths_df[['x_centroid_After',
            #                             'y_centroid_After',
            #                             'z_centroid_After']].values
            # norm_strains = self.dm.strains_df[['norm_x_strain',
            #                                    'norm_y_strain',
            #                                    'norm_z_strain']].values
            # components = np.column_stack([norm_strains[:,0] * self.dm.dim.x,
            #                               norm_strains[:,1] * self.dm.dim.y,
            #                               norm_strains[:,2] * self.dm.dim.z])
            # before = after - components
            before, after, components = self._choose_quiver_data(arrow_data)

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
                           length=dist*scale, lw=2, color=CLR_ARROWS)

        max_range = np.array([x.max()-x.min(), y.max()-y.min(), z.max()-z.min()]).max() / 2.0
        mean_x = x.mean()
        mean_y = y.mean()
        mean_z = z.mean()
        self.ax.set_xlim(mean_x - max_range, mean_x + max_range)
        self.ax.set_ylim(mean_y - max_range, mean_y + max_range)
        self.ax.set_zlim(mean_z - max_range, mean_z + max_range)

    def add_wireframe(self):
        for tri in self.dm.all_triangle_vertices:
            coords = self.dm.array(self.sheet)[np.array(tri)]
            x_tri = coords[:, 0]
            y_tri = coords[:, 1]
            z_tri = coords[:, 2]
            self.ax.plot_wireframe(x_tri, y_tri, z_tri,
                                   color=CLR_WIREFRAME, alpha=0.3)

    def _choose_quiver_data(self, dataset='orig'):
        if dataset in ['orig', 'means']:
            df = (self.dm.displace_df_orig
                  if dataset == 'orig'
                  else self.dm.displace_df_mean)
            after = df[['x_After', 'y_After', 'z_After']].values
            disp_vals = df[['x_displacement',
                            'y_displacement',
                            'z_displacement']].values
            components = np.column_stack([disp_vals[:,0],
                                          disp_vals[:,1],
                                          disp_vals[:,2]])
        else:  # use 'strains' instead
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
        return before, after, components

    def create_anim(self, fn=''):
        if not fn:
            source_file = self.dm.pm.filename
            epoch = int(time.time())
            fn = '{}_{}.gif'.format(source_file, epoch)
        click.echo('Producing animation frames...')
        directory = os.path.splitext(fn)[0]
        cache = self.dm.pm.make_path('tmp', directory)
        self.ax.dist = 8
        for idx, elev in enumerate(range(-180, 180, 10)):
            frame = str(idx).zfill(3)
            self.ax.view_init(elev=elev, azim=90.)
            plt.savefig(os.path.join(cache, 'frame_{}.jpg'.format(frame)))
            click.echo('Saved frame {}'.format(idx))
            # # self.ax.view_init(elev=0., azim=90.)
        img_dir = self.dm.pm.make_path('img')
        target_fn = os.path.join(img_dir, fn)
        click.echo('Frames saved to {}'.format(cache))
        self._stitch_frames(cache, target_fn)

    def _stitch_frames(self, source_dir, target_fn):
        """Collate the Frames into an Animated GIF."""
        images = glob.glob(os.path.join(source_dir, '*.jpg'))
        with Image(filename=images[0]) as img:
            for the_file in images[1:]:
                try:
                    with Image(filename=the_file) as new_frame:
                        img.sequence.append(new_frame)
                except Exception, e:
                    print(e)
            img.save(filename=target_fn)
        # self._clear_cache(source_dir)

    def _clear_cache(self, cache):
        images = glob.glob(os.path.join(cache, '*.jpg'))
        for img in images:
            os.remove(img)

    def show(self):
        message = ('\nPlot will be shown in a separate, interactive window.\n'
                   'Close that window to end this session.\n')
        click.echo(message)
        pylab.show()
        click.echo('Plotting completed.\n')

if __name__ == '__main__':
    dm = DataManager('../neural_data/MockPoints_09.xlsx',
                     dim='512, 1024, 20')
    sheet = 'Before'
    highlights = [7, 8, 9]

    # plot = Plot(dm, sheet)
    for tri in dm.triangles:
        print(tri)
        print(tri[0])
        print(type(tri),type(tri[0]) )
        coords = dm.array('Before')[np.array(tri)]
        print(coords)
        print(coords[:, 0])
        print(coords[:, 1])
        print(coords[:, 2])
        print()
    # print(dm.array('Before')[dm.all_triangle_vertices][:, 0])
