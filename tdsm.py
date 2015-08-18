#! /usr/bin/env python
# -*- coding: utf-8 -*-

from __future__ import (absolute_import, print_function,
                        division, unicode_literals)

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
@click.option('--neighbour', default='', type=str,
              help=('If not set, defaults to tetrahedron plot. Otherwise '
                    'displays triangle plot. In that case, NEIGHBOUR can '
                    'take values `edge` or `vertex` and this determines '
                    'how neighbouring triangles are selected.'))
@click.option('--hilite', default='',
              help=('Indices of tetrahedra to be highlighted in plot. '
                    'Enter comma-separated string e.g. "7, 20, 32"'))
@click.argument('path')
def analyze(plot, neighbour, hilite, path):
    """Read in coordinates from spreadsheet at PATH and 
    conduct numerical and visual analysis."""
    dm = DataManager(path)
    dm.save()
    if plot in dm.sheets:
        highlights = _extract_hilights(hilite) if hilite else ''
        viz = Plot(dm=dm, sheet=plot, neighbour=neighbour, highlights=highlights)
        viz.show()
    click.echo('Analyses saved to: {}\n'.format(dm.pm.output_dir))


if __name__ == '__main__':
    analyze()