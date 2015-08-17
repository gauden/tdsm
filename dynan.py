# -*- coding: utf-8 -*-

from __future__ import (absolute_import, print_function,
                        division, unicode_literals)

import click

from data_manager import PathManager, DataManager


@click.command()
@click.argument('path')
def analyze(path):
    """Read in coordinates from spreadsheet at PATH and conduct numerical and visual analysis."""
    dm = DataManager(path)
    dm.save()
    click.echo('Analysis completed.')


if __name__ == '__main__':
    analyze()