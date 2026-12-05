# -*- coding: utf-8 -*-

# Copyright (c) Gauden Galea  <gaudenmails@gmail.com>.
# Distributed under the terms of the Modified BSD License.

from __future__ import (absolute_import, print_function,
                        division, unicode_literals)

import os
import cPickle as pickle
from os.path import expanduser, join
from itertools import combinations
import json

import numpy as np
from numpy.linalg import norm
import pandas as pd
from scipy.spatial import Delaunay
import click


class PathManager(object):
    """
    Manage the default and configurable paths used by the application.

    There are three types of path:

    1. The CONFIG path: this points by default to a `.tdsm` directory found
       or created in the user home directory. Within it, a `config.json` file
       holds all the configuration options of the program. This file is 
       loaded every time the program is run and stored again whenever a
       configuration option is changed.
    2. The HOME path: this points to the user-definable path where all data
       is stored and retrieved. Changes to the HOME directory are stored in
       the config settings so that they persist in between uses. The HOME 
       directory is where input spreadsheets are sought and where OUTPUT 
       directories are created. The default HOME is set to the current
       directory but is over-ridden by the PATH value if any is given.
    3. The OUTPUT directory: for any input spreadsheet, e.g. 
       `datapoints.xlsx`, an OUTPUT directory is created. This directory
       will be called `datapoints_output` and will be stored alongside the
       spreadsheet in the HOME directory. Thus, for our spreadsheet, the 
       data will be sought from `./datapoints.xlsx` and results
       will be stored in `./datapoints_output/` unless HOME has
       been changed, as above.

    One more key setting is retained:

    a. SOURCE: the absolute path to the source data file. This needs  
       to be an Excel spreadsheet with the .xlsx extension.
    """

    def __init__(self, source_path, home='.'):
        config_dir = join(expanduser('~'), '.tdsm')

        self.settings = {'config': config_dir}
        self._get_or_create_dir(self.settings['config'])

        self.settings.update(self._load_config())

        # Initialize HOME with default, or with input parameter
        self.settings['home'] = self._set_home(home)

        # Check input source_path and reset home if necessary
        self.settings['source'] = self._sanitize(source_path)

        dirname = os.path.dirname(self.settings['source'])
        # Over-ride HOME path if new path entered by user
        if not dirname == self.settings['home']:
            self.settings['home'] = self._set_home(dirname)

        filename = os.path.basename(self.settings['source'])[:-5]
        self.settings['filename'] = filename
        output_dir = os.path.join(self.settings['home'],
                                  filename + '_output')
        self.settings['output'] = self._get_or_create_dir(output_dir)
        self.settings['cache'] = self.make_path('.cache')

        # Create the absolute path to the results spreadsheet
        tmp_target = os.path.basename(self.settings['source'])
        target = '{}_results.xlsx'.format(os.path.splitext(tmp_target)[0])
        self.settings['target'] = join(self.make_path('data'), target)

        self._save_config()

    def make_path(self, *fn_args):
        """Create normalized absolute path.

        Path joined up using output dir and sequence of names in FN_ARGS.
        Function ensures that all intervening directories down to leaf
        directory already exist or are created on the fly.
        """

        path = os.path.join(self.settings['output'], *fn_args)
        path = os.path.abspath(path)
        # ensure all intervening directories exist
        try:
            if not os.path.isdir(path):
                os.makedirs(path)
        except IOError, e:
            error = 'Could not find or create path: {}'
            raise IOError(error.format(path))
        return path

    def _sanitize(self, path):
        """Check validity of path and return absolute path in the system."""
        # check that path ends in MS Excel file extension ('.xlsx')
        assert path.endswith('.xlsx')
        if path.startswith('~'):
            path = expanduser(path)
        else:
            path = os.path.abspath(path)

        if not os.path.isfile(path):
            # if file is not found in current directory
            #  try the home directory
            path = os.path.join(self.settings['home'],
                                os.path.basename(path))
        assert os.path.isfile(path)  # File must exist or we give up
        return path

    def _set_home(self, home):
        if home:
            home = os.path.abspath(home)
        else:
            home = join(expanduser('~'), 'tdsmdata')

        if not os.path.exists(home):
            home = self._get_or_create_dir(home)

        return home

    def _get_or_create_dir(self, dir):
        """Ensure that a directory exists and, if not, create it."""
        if not os.path.exists(dir):
            try:
                os.makedirs(dir)
            except:
                _ = ('Could not find or create '
                     'directory; check permissions: {}')
                raise IOError(_.format(dir))
        return dir

    def _load_config(self):
        """Load the configuration settings from JSON file.

        If this is first run, the config file is not found,
        and in that case it is created with empty settings.
        """
        config = join(self.settings['config'],
                      'config.json')
        try:
            with open(config, 'r') as fh:
                settings = json.load(fh)
        except:
            # No settings file found, 
            # therefore save current settings
            self._save_config()
            settings = self.settings
        return settings

    def _save_config(self):
        config = join(self.settings['config'],
                      'config.json')
        try:
            with open(config, 'w') as fh:
                json.dump(self.settings, fh)
        except:
            _ = 'Could not create config file: {}'
            raise IOError(_.format(config))

    def __getattr__(self, k):
        assert type(k) == str
        k = k.lower()
        return self.settings.get(k, '')

    def __str__(self):
        output = ''
        keys = ['filename', 'home', 'source',
                'output', 'target', 'config',
                'cache']
        for k in keys:
            row = '\n{key}: {value}'.format(key=k.upper(),
                                            value=self.settings[k])
            output += row
        return output


class Dimension(object):
    def __init__(self, dim):
        self.x, self.y, self.z = self._sanitize_dims(dim)

    def _sanitize_dims(self, dim):
        assert type(dim) == unicode
        try:
            dims = [int(item.strip())
                    for item in dim.split(',')]
            return dims
        except:
            msg = ('\nDIM value of "{}" is not a valid input. Should be '
                   'a comma-separated list of the form: "512, 1024, 20".\n')
            click.echo(msg.format(dim))
            exit()

    @property
    def max(self):
        return max(self.x, self.y, self.z)

    @property
    def min(self):
        return min(self.x, self.y, self.z)


class LookupManager(object):
    """
    Build up a lookup table for tetras, triangles, edges, vertices.

    The table is a Pandas dataFrame with easy accessor functions.
    """

    def __init__(self, delaunay, pm):
        assert type(delaunay) == Delaunay

        self.pm = pm
        self.delaunay = delaunay
        self.lookup_df = self.make_lookup_df()

    def find_group(self, needle, source_col, target_col, return_coords=False):
        """
        Search for `needle` inside `self.lookup_df`, under `source_col`,
        returning all values under `target_col`.
        """
        assert type(source_col) == unicode
        assert type(target_col) == unicode

        # ensure that `needle` is a tuple with with one `int` inside or
        # a list of tuples but not a tuple of tuples
        if type(needle) in [int, float]:
            # `dirty_ndl` may be an `int` if it is just one vertex
            needle = tuple(needle)
        elif type(needle) == tuple and type(needle[0]) == tuple:
            # if tuple of tuples convert to list of tuples
            needle = [row for row in needle]

        # at this stage, needle can be a list or array of tuples or just
        # a single tuple; ensure that all inner tuples are sorted
        if type(needle) in [list, np.ndarray]:
            # ensure that all input rows of `dirty_ndl` are sorted
            needle = self.sort_each_row(needle)
        elif (type(needle) == tuple and
                      type(needle[0]) != tuple):
            # ensure that all vertices in a bare tuple are sorted
            needle = tuple(np.sort(needle))

        source_col_idx = self.lookup_df.columns.get_loc(source_col)
        if type(needle[0]) == tuple:
            # `needle` is a list or array of tuples, therefore look for
            # any occurrence of each of its rows in the look-up table.
            mask = self.lookup_df.ix[:, source_col_idx].isin(needle)
            holder = self.lookup_df[mask]
        else:
            # `needle` is a bare tuple of vertices, look for it directly
            mask = self.lookup_df.ix[:, source_col_idx] == needle
            holder = self.lookup_df[mask]

        if return_coords:
            # convert the indices of vertices to point coordinates
            result = self.get_coords(found_set=holder)
        else:
            # return the indices of vertices in the found set
            result = holder[target_col].unique()

        return result

    def get_coords(self, found_set):
        """Convert a set of found shapes or edges retrieved by the
        `find_group()` method into an array of point coordinates.
        """
        # convert the found set into an np.ndarray of indices
        indices = np.array(list(found_set))

        # use it to index and extract the coordinates from delaunay
        coords_of_vertices = self.delaunay.points[indices]
        return coords_of_vertices

    def sort_each_row(self, ary):
        """Sort the columns of each row of a two-dimensional array."""
        if not isinstance(ary, np.ndarray):
            ary = np.array(ary)

        assert ary.ndim in [1, 2]

        rows = []
        if ary.ndim == 2:
            for row in ary:
                sorted_row = tuple(np.sort(row))
                rows.append(sorted_row)
        else:  # assumes ary is one-dimensional
            rows = tuple(np.sort(ary))

        return rows

    def get_unique_combinations(self, ary, n):
        """
        Given a list of tuples, ary, return a list of the
        the unique n combinations of the items in each row of ary
        as a new list of tuples.
        """
        assert type(n) == int

        rows = []
        for comb in combinations(ary, n):
            sorted_comb = tuple(np.sort(comb))
            rows.append(sorted_comb)
        return rows

    def get_unique(self, col_name):
        """Given a column name, return a dataframe of unique values in it."""
        if col_name in self.lookup_df.columns:
            col = self.lookup_df[col_name]
            col.drop_duplicates(inplace=True)
            col = col.reset_index(drop=True)
        else:
            # if unknown column name, simply return an empty Series
            col = pd.Series()
        return col

    def build_mapping(self, from_col, to_col, source):
        assert type(from_col) == unicode
        assert type(to_col) == unicode
        assert type(source) == pd.Series

        items_per_comb = len(source[0]) - 1
        holder_dict = {}
        for row in source:
            target = self.get_unique_combinations(row, items_per_comb)
            holder_dict[row] = target

        mapping_df = pd.DataFrame.from_dict(holder_dict, orient='index')
        mapping_df.index.name = from_col
        mapping_df = mapping_df.reset_index()
        target_df = pd.melt(mapping_df,
                            id_vars=[from_col],
                            value_vars=[
                                col for col in mapping_df.columns
                                if col != from_col],
                            value_name=to_col)
        target_df.drop('variable', axis=1, inplace=True)
        return target_df

    def make_lookup_df(self):
        df = self._load_from_cache('Mapping')
        if isinstance(df, pd.DataFrame):
            return df

        tetras = self.sort_each_row(self.delaunay.simplices)
        lookup_df = pd.DataFrame({'tetras': tetras})

        maps = [('tetras', 'triangles'),
                ('triangles', 'edges'),
                ('edges', 'vertices')]

        for from_col, to_col in maps:
            map_df = self.build_mapping(from_col,
                                        to_col,
                                        lookup_df[from_col])
            lookup_df = lookup_df.merge(map_df)

        return lookup_df

    def __str__(self):
        return str(self.lookup_df.head())

    def _load_from_cache(self, pkl_name):
        try:  # try and load from cache
            fn = '{}.pkl'.format(pkl_name)
            path = os.path.join(self.pm.settings['cache'], fn)
            df = pickle.load(open(path, 'rb'))
            print(pkl_name, 'loaded')
            return df
        except:  # no cache found, return empty DataFrame
            return None


class DataManager(object):
    """
    Read in the coordinates of tissue centroids and manage the numerical analysis.

    Given a path to a standard spreadsheet:

    1. Read in the coordinates into a Pandas Panel.
    2. Calculate the Delaunay trinagulation of the first worksheet.
    3. Provide simple means of accessing simplices, and 
       arrays of coordinates and vertices.
    """

    def __init__(self, path_or_pm, dim):
        self.pm = self._make_pm(path_or_pm)
        """Manage physical location of data, including output of results."""

        self.dim = Dimension(dim)
        """Specifies the x, y,and z lengths of the microscope field.
        Mandatory parameter, program will exit if this is not provided."""

        self.sheets, self.panel = self.get_panel(self.pm.source)
        """List of worksheets in the original spreadsheet, and 
        Pandas panel of DataFrames, one per worksheet."""

        self.centroid_coords = self.panel[self.sheets[0]].values
        """Numpy array of vertex coordinates from first frame of the 
        dataset. This are the base coordinates of vertices used in the
        calculation of Delaunay. Only derived from the first worksheet."""

        self.delaunay = Delaunay(self.centroid_coords)
        """Delaunay triangulation of the vertices in the first 
        worksheet. All analyses are calculated as the transformation of 
        these tetrahedra."""

        self.map = LookupManager(self.delaunay, self.pm)
        """Defines a lookup table and methods for relating and searching
        tetras, triangles, edges, vertices.
        """

        self.simplices = self.delaunay.simplices
        """Provide convenient access to arrays of vertices of the tetrahedra. 
        Each row contains four vertices. Each cell of the row
        is the index of that vertex, pointing to the row in 
        the original worksheet that contains its x,y,z coordinates."""

        self.all_triangle_vertices = self._get_vertices_of_all_triangles()
        """Store all the triangles in the base triangulation 
        in a numpy array."""

        self.displace_df_orig = self.create_displacement_df(by='origin')
        self.displace_df_mean = self.create_displacement_df(by='mean')
        """DataFrame of x, y, x displacement (After-Before) around
        the mean position of all centroids in each sheet or by
        coordinates of the point closest to the origin in the 'Before'
        input worksheet."""

        self.edges_df = self.get_edge_lengths()
        """DataFrame of edges with idx, vertices, coords,
        and Euclidean distances"""

        self.areas_df = self.create_areas_dataframe()
        """DataFrame of area of each triangle and of Euclidean
        strain as an average of the three edges of each triangle"""

        self.lengths_df = self._get_xyz_lengths()
        """DataFrame of centroids of triangles and dimensions
        of their bounding boxes"""

        self.strains_df = self._get_xyz_strains(self.lengths_df)
        """DataFrame of normal strains for each triangle."""

        self.shear_df = self._get_shear(self.lengths_df)
        """Pandas DataFrame holding the After-Before shear for 
        each triangle."""

        self.volumes_df = self.create_volumes_dataframe()
        """Pandas DataFrame holding the volume of each tetrahedron (rows)
        in each worksheet of the input spreadsheet (columns)"""

    def save(self):
        # fn = '{}_results.xlsx'.format(self.pm.filename)
        path = self.pm.target
        writer = pd.ExcelWriter(path)

        def tuple_to_str(df):
            for col in df.columns:
                if df[col].dtype == 'O':
                    df[col] = df[col].apply(str)
            return df

        def save_df(df, worksheet, xl_writer=writer):
            df = tuple_to_str(df)
            df.to_excel(xl_writer, worksheet)

        # Save each sheet (a duplicate of the input data)
        for sheet in self.sheets:
            save_df(self.panel[sheet], sheet)

        self.panel.to_pickle(os.path.join(self.pm.settings['cache'],
                                          '{}.pkl'.format('Panel')))

        dataframes_to_save = [
               # Save the in x, y, z strains for each triangle
            (self.strains_df, 'Strain'),

            # Save the After-Before shear for each triangle
            (self.shear_df, 'Shear'),

            # Save the in x, y, z max dimension for each triangle
            (self.lengths_df, 'Lengths'),

            # Save the attributes in each edge of all triangles
            (self.edges_df, 'Edges'),

            # Save the list of areas for each triangle
            (self.areas_df, 'Areas'),

            # Save the list of volumes for each tetrahedron
            (self.volumes_df, 'Volumes'),

            # Save the displacement of each centred centroid
            (self.displace_df_orig, 'Displacement_Origin'),
            (self.displace_df_mean, 'Displacement_Mean'),

            # Save the mapping from tetras->triangles->edges->vertices
            (self.map.lookup_df, 'Mapping'),

             ]

        for df, sheet_name in dataframes_to_save:
            save_df(df, sheet_name)
            df.to_pickle(os.path.join(self.pm.settings['cache'],
                                      '{}.pkl'.format(sheet_name)))

        writer.save()

    def _get_shear(self, lengths_df):
        df = self._load_from_cache('Shear')
        if isinstance(df, pd.DataFrame):
            return df

        df = lengths_df  # just to keep it short

        holder = pd.DataFrame()
        holder['triangles'] = self.map.get_unique('triangles')
        holder.index.name = 'idx'

        for u, v in [('x', 'y'), ('z', 'y'), ('z', 'x')]:
            bfr_num_label = '{}_diff_Before'.format(u)
            bfr_denom_label = '{}_diff_Before'.format(v)
            bfr = np.arctan(df[bfr_num_label] / df[bfr_denom_label])

            aft_num_label = '{}_diff_After'.format(u)
            aft_denom_label = '{}_diff_After'.format(v)
            aft = np.arctan(df[aft_num_label] / df[aft_denom_label])

            shear = aft - bfr
            holder['{}_{}_shear'.format(u, v)] = shear

        holder['area'] = self.areas_df.areas.values
        holder = self._get_normalized_shear(holder)
        return holder

    def _get_normalized_shear(self, shear_df):
        """Add three columns of normalized shear: shear / area."""

        norm_shear = []
        for idx in range(len(self.all_triangle_vertices)):
            record = {'idx': idx}
            nghbrs = self.find_triangle_neighbours(self.all_triangle_vertices[idx])
            group_selector = shear_df.triangles.isin(nghbrs)
            group_df = shear_df.ix[group_selector]

            group_area = group_df.area.sum()
            factors = group_df.area / group_area

            for u, v in [('x', 'y'), ('z', 'y'), ('z', 'x')]:
                new_label = '{}_{}_shear_norm'.format(u, v)
                numerator = '{}_{}_shear'.format(u, v)
                record[new_label] = sum(group_df[numerator] * factors)
            norm_shear.append(record)

        norm_shear_df = pd.DataFrame(norm_shear)
        norm_shear_df.set_index('idx', inplace=True)
        shear_df = pd.merge(shear_df, norm_shear_df,
                            left_index=True, right_index=True)
        return shear_df

    def _get_xyz_strains(self, df):
        """

        TODO: Make this robust to having more than two worksheets and 
              independent of the assumption that they are called 
              'Before' and 'After'
        """
        loaded_df = self._load_from_cache('Strain')
        if isinstance(loaded_df, pd.DataFrame):
            return loaded_df

        strains_df = pd.DataFrame()
        tri_verts = [str(tuple(tri)) for tri in self.all_triangle_vertices]
        strains_df['triangles'] = tri_verts

        col_names = [col for col in df.columns if 'diff' in col]
        df = df[col_names]
        for dim in 'xyz':
            cols = df[[col for col in df.columns if col.startswith(dim)]]
            col_before = '{}_diff_Before'.format(dim)
            col_after = '{}_diff_After'.format(dim)
            delta = (cols[col_after] - cols[col_before]) / cols[col_before]

            label = '{}_strain'.format(dim)
            strains_df[label] = delta
        strains_df.index.name = 'idx'

        norm_strains_df = self._get_norm_strains(self.lengths_df, strains_df)
        all_strains_df = pd.merge(strains_df, norm_strains_df,
                                  left_index=True, right_index=True)

        return all_strains_df

    def _get_norm_strains(self, lengths_df, strains_df):
        """Create a DataFrame of normalised strains comparing worksheets
        'Before' and 'After'.

        TODO:
        1. Refactor lengths_df, strains_df, full_strains_df as properties
           as they are being calculated repeatedly
        2. Check if there is a vectorised form of this calcuation possible
           as there seem to be too many loops!
        """
        full_strains_df = pd.merge(lengths_df, strains_df,
                                   left_on='triangles',
                                   right_on='triangles')
        holder = []
        for idx in range(len(self.all_triangle_vertices)):
            triangle = self.all_triangle_vertices[idx]
            nghbrs = self.find_triangle_neighbours(triangle, by='edge')

            group_list = [str(tuple(n)) for n in nghbrs]
            group_selector = full_strains_df.triangles.isin(group_list)
            group_df = full_strains_df.ix[group_selector]

            norm_strain = {'idx': idx}
            for dim in 'xyz':
                diff_label = '{}_diff_Before'.format(dim)
                strain_label = '{}_strain'.format(dim)

                sum_of_diffs = group_df[diff_label].sum()
                factors = group_df[strain_label] / sum_of_diffs
                norm_strain[dim] = sum(group_df[diff_label] * factors)
            holder.append(norm_strain)
        norm_strains_df = pd.DataFrame(holder)
        norm_strains_df.rename(columns={'x': 'norm_x_strain',
                                        'y': 'norm_y_strain',
                                        'z': 'norm_z_strain'},
                               inplace=True)
        norm_strains_df.set_index('idx', inplace=True)
        return norm_strains_df

    def _get_xyz_lengths(self):
        df = self._load_from_cache('Lengths')
        if isinstance(df, pd.DataFrame):
            return df

        tri_verts = [str(tuple(tri)) for tri in self.all_triangle_vertices]
        cols = ['x_centroid_{}', 'y_centroid_{}', 'z_centroid_{}',
                'x_max_{}', 'y_max_{}', 'z_max_{}',
                'x_min_{}', 'y_min_{}', 'z_min_{}',
                'x_diff_{}', 'y_diff_{}', 'z_diff_{}',
                ]
        holder_df = pd.DataFrame()
        holder_df['triangles'] = tri_verts
        # holder_df.set_index(['triangles',], inplace=True)

        for sheet in self.sheets:
            sheet_cols = [col.format(sheet) for col in cols]

            sheet_coords = self.array(sheet)[self.all_triangle_vertices]
            sheet_minima = sheet_coords.min(axis=1)
            sheet_maxima = sheet_coords.max(axis=1)
            sheet_diffs = sheet_maxima - sheet_minima

            vertex_coords = self.array(sheet)[self.all_triangle_vertices]
            centroid_coords = np.mean(vertex_coords, axis=1)

            holder = np.hstack((centroid_coords, sheet_maxima,
                                sheet_minima, sheet_diffs))
            sheet_df = pd.DataFrame(holder, columns=sheet_cols)
            sheet_df['triangles'] = tri_verts
            # sheet_df.set_index(['triangles',], inplace=True)

            holder_df = pd.merge(holder_df, sheet_df,
                                 left_on='triangles',
                                 right_on='triangles')
            # holder_df = pd.concat((holder_df, sheet_df), axis=1)
        holder_df.index.names = ['idx']
        return holder_df

    def array(self, sheet):
        """Access coordinates from each worksheet as a numpy array."""
        return self.panel[sheet].values

    def find_triangle_neighbours(self, triangle,
                                 by='edge', return_coords=False):
        """For a given triangle, find all its neighbours,
        the search being conducted by `vertex` or by `edge`,
        which are the two possible values of the `by` parameter.
        """
        assert type(triangle) in [np.ndarray, tuple]

        if by == 'vertex':
            vertex_set = self.map.find_group(needle=triangle,
                                             source_col='triangles',
                                             target_col='vertices')
            triangle_set = self.map.find_group(needle=vertex_set,
                                               source_col='vertices',
                                               target_col='triangles',
                                               return_coords=return_coords)
        elif by == 'edge':
            edge_set = self.map.find_group(needle=triangle,
                                           source_col='triangles',
                                           target_col='edges')
            triangle_set = self.map.find_group(needle=edge_set,
                                               source_col='edges',
                                               target_col='triangles',
                                               return_coords=return_coords)
        else:
            msg = 'Neighbour search can only be done by "vertex" or by "edge".'
            raise ValueError(msg)

        return triangle_set

    def get_edge_lengths(self):
        """
        Prepare DataFrame with listing of edges by index and
        various attributes.

        Attributes:
        1. `idx`: index of the edge in DF and unique id for that edge
        2. `edge`: tuple containing the index of the vertices
           (in ascending order)
        3. `length_{sheet}`: for each sheet, record the Euclidean distance
                             between the two vertices that make up the edge.
        """
        df = self._load_from_cache('Edges')
        if isinstance(df, pd.DataFrame):
            return df

        edges = self.map.get_unique('edges')

        df = pd.DataFrame(edges)
        df[['vertex_start', 'vertex_end']] = df.edges.apply(pd.Series)
        df = df[['vertex_start', 'vertex_end', 'edges']]
        df.index.name = 'idx'
        for sheet in self.sheets:
            distances_series = self._calc_euclidean_distances(sheet, df)
            df = pd.merge(df, distances_series,
                          left_index=True, right_index=True)
        df['euclidean_strain'] = ((df.euclid_After - df.euclid_Before)
                                  / df.euclid_Before)
        df = df.sort(['vertex_start', 'vertex_end'])
        return df

    def _calc_euclidean_distances(self, sheet, edges_df):
        vertices_array = edges_df[['vertex_start', 'vertex_end']].values
        vertex_coords = self.array(sheet)[vertices_array]

        holder = []
        for idx in range(len(vertex_coords)):
            dist = norm(vertex_coords[idx, 0] - vertex_coords[idx, 1])
            holder.append(dist)
        edges = pd.DataFrame(holder, columns=['euclid_{}'.format(sheet)])
        edges.index.names = ['idx']
        return edges

    def _unique_rows(self, a):
        """Given a numpy array, a, eliminate duplicate rows.
        
        Reference: http://stackoverflow.com/a/8564438/1290420
        """
        order = np.lexsort(a.T)
        a = a[order]
        diff = np.diff(a, axis=0)
        ui = np.ones(len(a), 'bool')
        ui[1:] = (diff != 0).any(axis=1)
        return a[ui]

    def _get_vertices_of_all_triangles(self):
        def str_to_array(s):
            lyst = [int(n) for n in s[1:-1].split(', ')]
            return np.array(lyst)

        trgls = self.map.get_unique('triangles')
        if type(trgls[0]) in (unicode, str):
            trgls = [str_to_array(tri) for tri in trgls]
        else:
            trgls = [np.array(tri) for tri in trgls]
        array = np.array(trgls)
        return array

    def create_areas_dataframe(self):
        df = self._load_from_cache('Areas')
        if isinstance(df, pd.DataFrame):
            return df

        # build DataFrame
        areas_df = pd.DataFrame([],
                                columns=['triangles', 'areas',
                                         'mean_area_strain',
                                         'norm_area_strain'])

        areas_df['triangles'] = self.triangles
        areas_df.reset_index(drop=True, inplace=True)
        areas_df.index.name = 'idx'

        areas_df['areas'] = self._get_area_of_triangles()

        # add column of mean strains
        mean_strains = self._get_mean_area_strain(areas_df)
        areas_df['mean_area_strain'] = mean_strains

        # add column of normalised strains
        norm_strains = self._get_norm_area_strain(areas_df)
        areas_df['norm_area_strain'] = norm_strains
        return areas_df

    def _get_area_of_triangles(self):
        def area(vertices):
            """Given three vertex coordinates as numpy arrays,
            return the area of a triangle."""
            a, b, c = vertices
            return 0.5 * norm(np.cross(b - a, c - a))

        # calculate area of each triangle
        vertex_array = np.array(list(self.triangles))
        vertex_coords = self.centroid_coords[vertex_array]
        areas = [area(tri_coords)
                 for tri_coords in vertex_coords[:, ]]
        return areas

    def _get_mean_area_strain(self, areas_df):
        def mean_strain(tri):
            edge_grp = self.map.find_group(needle=tri,
                                           source_col='triangles',
                                           target_col='edges')
            selector = self.edges_df.edges.isin(edge_grp)
            strains = self.edges_df[selector].euclidean_strain
            return strains.mean()

        mean_area_strain = areas_df.triangles.apply(mean_strain)
        return mean_area_strain

    def _get_norm_area_strain(self, areas_df):
        def norm_area_strain(tri):
            edge_group = self.map.find_group(needle=tri,
                                           source_col='triangles',
                                           target_col='edges')
            tri_group = self.map.find_group(needle=edge_group,
                                          source_col='edges',
                                          target_col='triangles')
            selector = areas_df.triangles.isin(tri_group)
            group_areas = areas_df[selector]
            norm_area = group_areas.areas / group_areas.areas.sum()
            norm_e_strain = group_areas.mean_area_strain * norm_area
            return norm_e_strain.sum()

        norm_strain = areas_df.triangles.apply(norm_area_strain)
        return norm_strain

    def create_displacement_df(self, by='origin'):
        """
        Calculate displacements either by 'origin' or by 'mean' where:

        - 'origin' implies adjusting by point closest to the origin
        - 'mean' adjusts for the mean position of all coordinates
        """
        pkl_name = 'Origin' if by == 'origin' else 'Mean'
        df = self._load_from_cache('Displacement_{}'.format(pkl_name))
        if isinstance(df, pd.DataFrame):
            return df

        displace = {}

        orig_coords = self.array('Before')
        origin_index = self._find_point_closest_to_origin(orig_coords)

        for sheet in self.sheets:
            vals = self.array(sheet)

            if by == 'origin':
                centred = vals - vals[origin_index]
            elif by == 'mean':
                means = vals.mean(axis=0)
                centred = vals - means
            else:
                msg = ("Can only calculate displacement "
                       "relative to 'origin' or 'mean'")
                raise ValueError(msg)

            displace[sheet] = centred

            df_name = 'df_{}'.format(sheet)
            cols = ['{}_{}'.format(axis, sheet)
                    for axis in ['x', 'y', 'z']]

            displace[df_name] = pd.DataFrame(vals, columns=cols)
            centred_df = pd.DataFrame(centred, columns=cols)
            displace[df_name] = displace[df_name].join(centred_df,
                                                       rsuffix='_centred')

        displace_df = displace['df_Before'].join(displace['df_After'])

        for axis in ['x', 'y', 'z']:
            col = '{}_displacement'.format(axis)
            after = displace_df['{}_After_centred'.format(axis)]
            before = displace_df['{}_Before_centred'.format(axis)]
            displace_df[col] = after - before

        displace_df.index = self.panel.Before.index
        return displace_df

    def _find_point_closest_to_origin(self, coords):
        def euclid_dist(a,b):
            return np.linalg.norm(a - b)

        origin = np.zeros_like(coords)
        distances = np.apply_along_axis(euclid_dist, 1, coords, origin)
        # find the index of the minimum value of distances
        index = np.argmin(distances)
        return index

    def create_volumes_dataframe(self):
        """Compile the volume changes of each tetrahedron.

        Create a Pandas DataFrame with the following columns:
        1. 'tetrahedron': column of tuples containing the index of the vertices
                          of each tetrahedron from the Delaunay triangulation of 
                          the first frame.
        2. A column each of the volume of each tetrahedron for each of the 
                          worksheets in the dataset.

        TODO: Make this robust to having more than two worksheets and 
              independent of the assumption that they are called 
              'Before' and 'After'
        """
        df = self._load_from_cache('Volumes')
        if isinstance(df, pd.DataFrame):
            return df

        def tetrahedron_volume(a, b, c, d):
            """Given coordinates of vertices, return volume of a tetrahedron.
            Reference: http://stackoverflow.com/a/24734583/1290420
            """
            vol = np.abs(np.einsum('ij,ij->i', a - d,
                                   np.cross(b - d, c - d))) / 6
            return vol

        results = {'tetras': [tuple(np.sort(tet))
                              for tet in self.simplices]}
        for sheet in self.sheets:
            coords = self.array(sheet)[self.simplices]
            vols = tetrahedron_volume(coords[:, 0], coords[:, 1],
                                      coords[:, 2], coords[:, 3])
            results[sheet] = vols
        df = pd.DataFrame(results,
                          columns=['tetras'] + self.sheets)
        vol_strain = abs(df.After - df.Before) / df.Before
        df['volume_strain'] = vol_strain
        df.index.name = 'idx'
        df = df.sort('tetras')
        df['norm_volume_strain'] = self._get_norm_volume_strains(df)
        return df

    def _get_norm_volume_strains(self, df):
        def norm_vol_strain(tetra):
            tri_surfaces = self.map.find_group(needle=tetra,
                                               source_col='tetras',
                                               target_col='triangles')
            tetra_group = self.map.find_group(needle=tri_surfaces,
                                              source_col='triangles',
                                              target_col='tetras')
            selector = df.tetras.isin(tetra_group)
            group_volumes = df[selector]
            norm_vol = group_volumes.Before / group_volumes.Before.sum()
            norm_strains = group_volumes.volume_strain * norm_vol
            return norm_strains.sum()

        norm_volume_strains = df.tetras.apply(norm_vol_strain)
        return norm_volume_strains

    def tetrahedron_centroids(self, sheet):
        coords = self.array(sheet)[self.simplices]
        centroids = np.mean(coords[:, :, :],
                            axis=1,
                            dtype=np.float64)
        return centroids

    def get_panel(self, path):
        xlsx = pd.ExcelFile(path)
        sheets = xlsx.sheet_names

        panel = self._load_from_cache('Panel')
        if not isinstance(panel, pd.Panel):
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
            # Check that there are no empty rows
            # (in a Pandas Panel of DataFrames, any empty rows mean that 
            # not all rows are equal in all worksheets)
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
                    df[col] = df[col].astype(float)
            except:
                msg = 'Columns not converting to floating point in frame "{}".'
                raise TypeError(msg.format(frame))

    def _make_pm(self, path_or_pm):
        """Initialise the PathManager for this instance."""

        if type(path_or_pm) == PathManager:
            pm = path_or_pm
        else:
            pm = PathManager(path_or_pm)
        return pm

    def _load_from_cache(self, pkl_name):
        try:  # try and load from cache
            fn = '{}.pkl'.format(pkl_name)
            path = os.path.join(self.pm.settings['cache'], fn)
            df_or_panel = pickle.load(open(path, 'rb'))
            print(pkl_name, 'loaded')
            return df_or_panel
        except:  # no cache found, return empty DataFrame
            return None

    def __getattr__(self, item):
        return self.map.lookup_df[item]


if __name__ == '__main__':
    pm = PathManager('../neural_data/MockPoints_09.xlsx')
    dm = DataManager(pm, dim='512, 1024, 20')
    dm.save()
