# -*- coding: utf-8 -*-

from __future__ import (absolute_import, print_function,
                        division, unicode_literals)

import os
import numpy as np
import pandas as pd
from scipy.spatial import Delaunay, ConvexHull


class PathManager(object):

    def __init__(self, path):
        path = self._sanitize(path)

        self.source = path
        self.dir = os.path.dirname(self.source)
        self.filename = os.path.basename(self.source)[:-5]
        self.output_dir = self._get_or_create_output_dir()

    def make_path(self, *fn_args):
        """Create normalized absolute path.

        Path joined up using output dir and sequence of names in FN_ARGS.
        Function ensures that all intervening directories down to leaf
        directory already exist or are created on the fly.
        """

        path = os.path.join(self.output_dir, *fn_args)
        path = os.path.abspath(path)
        # ensure all intervening directories exist
        try:
            if not os.path.isdir(os.path.dirname(path)):
                os.makedirs(os.path.dirname(path))
        except IOError, e:
            error = 'Could not find or create path: {}'
            raise IOError(error.format(path))
        return path

    def _sanitize(self, path):
        """Check validity of path and return absolute path in the system."""

        assert path.endswith('.xlsx')  # is MS Excel file (has right extension)

        # if file is not found in current directory,
        # try the data directory at same level
        if not os.path.isfile(path):
            path = os.path.join('data', os.path.basename(path))
        assert os.path.isfile(path)  # File must exist or we give up

        return os.path.abspath(path)

    def _get_or_create_output_dir(self):
        """Ensure that output directory exists or fail."""
        output_dir = os.path.join(self.dir, self.filename + '_output')
        if not os.path.exists(output_dir):
            try:
                os.makedirs(output_dir)
            except:
                _ = ('Could not find or create output '
                     'directory; check permissions: {}')
                raise IOError(_.format(output_dir))
        return output_dir


class DataManager(object):

    def __init__(self, path_or_pm):
        if type(path_or_pm) == PathManager:
            self.pm = path_or_pm
        else:
            self.pm = PathManager(path_or_pm)
        self.sheets, self.panel = self.get_panel(self.pm.source)
        self.tet_vertices = self.get_tetrahedron_vertices()
        self.volumes_df = self.create_volumes_dataframe()

    def save(self):
        fn = '{}_results.xlsx'.format(self.pm.filename)
        path = self.pm.make_path('data', fn)
        writer = pd.ExcelWriter(path)

        # Save each sheet (a duplicate of the input data)
        for sheet in self.sheets:
            self.panel[sheet].to_excel(writer, sheet)

        # Save the list of volumes for each tetrahedron
        self.volumes_df.to_excel(writer, 'Volumes')
        writer.save()

    def array(self, sheet):
        """Access coordinates from each worksheet as a numpy array."""
        return self.panel[sheet].values

    def get_tetrahedron_vertices(self):
        """Get the vertices for Delaunay triangulation on the first frame.

        Tuples of these vertices are used in two ways:

        1. As keys for dicts of other values e.g. volumes
        2. As basis for visualization, keeping the same tetrahedra across 
           all deformations.
        """
        # get values in first sheet as numpy array
        array = self.array(self.sheets[0])
        tri = Delaunay(array)
        tet_vertices = [tuple(tet) for tet in tri.simplices]
        return tet_vertices

    def create_volumes_dataframe(self):
        """Compile the volume changes of each tetrahedron.

        Create a Pandas DataFrame with the following columns:
        1. 'tetrahedron': column of tuples containing the index of the vertices
                          of each tetrahedron from the Delaunay triangulation of 
                          the first frame.
        2. A column each of the volume of each tetrahedron for each of the 
                          worksheets in the dataset.
        """
        results = {'tetrahedron': [str(tet) for tet in self.tet_vertices]}
        for sheet in self.sheets:
            coords = self.array(sheet)[self.tet_vertices]
            vols = self.tetrahedron_volume(coords[:, 0], coords[:, 1],
                                           coords[:, 2], coords[:, 3])
            results[sheet] = vols
        df = pd.DataFrame(results,
                          columns=['tetrahedron',] + self.sheets)
        return df

    def tetrahedron_centroids(self, sheet):
        coords = self.array(sheet)[self.tet_vertices]
        centroids = np.mean(coords[:,:, :],
                            axis=1,
                            dtype=np.float64)
        return centroids

    # Get tetrahedron volume (from SO answer:
    # http://stackoverflow.com/a/24734583/1290420)
    def tetrahedron_volume(self, a, b, c, d):
        """Given coordinates of vertices, return volume of a tetrahedron."""
        return np.abs(np.einsum('ij,ij->i', a-d, np.cross(b-d, c-d))) / 6

    def get_panel(self, path):
        xlsx = pd.ExcelFile(path)
        sheets = xlsx.sheet_names
        panel = pd.Panel({sheet: xlsx.parse(sheet,
                                            parse_cols='A:D',
                                            index_col=0) 
                          for sheet in sheets})
        panel.axes[1].name = 'centroid'
        self._run_panel_checks(panel)
        return sheets, panel

    def _run_panel_checks(self, panel):
        """Perform sanity checks on the input spreadsheet.

        1. Check that all rows are present in all worksheets
        2. Check that all worksheets have three columns labelled x, y, z
        3. Check that all columns are numeric and can convert to float64 
        """
        base_index = []
        for frame, df in panel.iteritems():
            # print(frame)
            # print(df)

            # Check that there are no empty rows
            # (in a Pandas Panel of DataFrames, any empty rows mean that 
            #  not all rows are equal in all worksheets)
            try:
                assert not df.isnull().any().any()
            except:
                _ = 'Rows in frame "{}" differ from other frames.'
                raise KeyError(_.format(frame))

            # Check that there are three columns 
            try:
                assert sorted(list(df.columns)) == ['x', 'y', 'z']
            except:
                _ = 'Columns not labelled [x, y, z] in all frames.'
                raise KeyError(_.format(frame))

            # Check that all columns are float64
            try:
                for col in df.columns:
                    assert df[col].dtype == 'float64'
            except:
                _ = 'Columns not converting to floating point in frame "{}".'
                raise TypeError(_.format(frame))


if __name__ == '__main__':
    dm = DataManager('MockPoints_09.xlsx')
    dm.save()
    coords = dm.array('Before')[dm.tet_vertices]
    centroids = dm.tetrahedron_centroids('Before')
    print(zip(dm.tet_vertices, centroids))
