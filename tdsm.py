#! /usr/bin/env python
# -*- coding: utf-8 -*-

# Copyright (c) Gauden Galea  <gaudenmails@gmail.com>.
# Distributed under the terms of the Modified BSD License.

from __future__ import (absolute_import, print_function,
                        division)

import click

from data_manager import PathManager, DataManager
from visuals import Plot


def _extract_hilights(hilite):
    hilite = [s.strip() for s in hilite.split(',')]
    lyst = []
    try:
        lyst = [int(s) for s in hilite]
    except:
        _ = ('\Invalid list submitted; "{}" is not a number.\n'
             'Only accepting a comma-separated list of integers.\n'
             'Turning highlights off.')
        click.echo(_.format(s))
    return lyst

@click.command()
@click.option('--plot', default='', type=str,
              help='Name of worksheet to be plotted.')
@click.option('--dim', default='',
              help='Specifies the x, y, and z lengths of the '
                   'microscope field. Mandatory parameter, '
                   'program will exit if this is not provided. Should be '
                   'a comma-separated list of the form: "512, 1024, 20"')
@click.option('--neighbour', default='', type=str,
              help=('If not set, defaults to tetrahedron plot. Otherwise '
                    'displays triangle plot. In that case, NEIGHBOUR can '
                    'take values `edge` or `vertex` and this determines '
                    'how neighbouring triangles are selected.'))
@click.option('--hilite', default='',
              help=('If `NEIGHBOUR` is not set, `HILITE` contains a list '
                    'of tetrahedra to be highlighted in the plot. '
                    'Enter comma-separated string e.g. "7, 20, 32" '
                    'listing the indices of the desired tetrahedra. '
                    'If `NEIGHBOUR` is set, then `HILITE` should contain '
                    'just one index of one triangle to be highlighted, '
                    'e.g. "12".'))
@click.option('--quiver', is_flag=True, default=False,
              help='Flags whether a quiver layer is overlaid on the plot. '
                   'If `--quiver` is not set, centroids are marked by '
                   'circles.')
@click.option('--quiver_data', default='orig',
              help='Choose which dataset to use for arrows in quiver. '
                   'If "orig" is set, plot displacement relative to '
                   'the centroid closest to the origin. If "means", then '
                   'plot mean displacement. If "strains", then '
                   'plot normalised strains for each triangle.')
@click.option('--masking', default=None, type=int,
              help='Only used on quiver plots. Specifies the number '
                   'of arrows to be drawn.')
@click.option('--scale', default=1.0,
              help='Only used on quiver plots. Specifies the relative unit '
                   'of the arrows in relation to the units of the data.')
@click.option('--seed', default=1234,
              help='Set the seed for random number generator in plots '
                   'where random data points are being plotted.')
@click.option('--wireframe', is_flag=True,
              help='Draw the wireframe between arrows in quiver '
                   'plots.')
@click.option('--anim', default='',
              help='Set filename for animated GIF of the plot.')
@click.argument('source')
def analyze(plot, neighbour, hilite, source,
            quiver, quiver_data, dim, masking, scale, seed,
            wireframe, anim):
    """Read in coordinates from spreadsheet at SOURCE and
    conduct numerical and visual analysis."""
	
    dm = DataManager(source, dim)
    dm.save()  # save as a series of Excel worksheets

    if quiver or wireframe:
        highlights = _extract_hilights(hilite) if hilite else ''
        viz = Plot(dm=dm, sheet=plot,
                   neighbour=neighbour, highlights=highlights,
                   quiver=quiver, quiver_data=quiver_data,
                   masking=masking, scale=scale,
                   seed=seed, wireframe=wireframe, anim=anim)
        viz.show()
    click.echo('\nReference paths for project: {}\n'.format(dm.pm))


if __name__ == '__main__':
    analyze()
