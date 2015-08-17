import os
from glob import glob

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import scipy.spatial
import seaborn as sns
from wand.image import Image
#from gooey import Gooey, GooeyParser
from argparse import ArgumentParser


__author__ = 'Gauden Galea and Gabriel Galea'


class FrameSequence(object):
    def __init__(self, data_file='',
                 title='', data_dir='data',
                 output_dir='data/img',
                 tmp_dir='tmp', frames_per_tick=5,
                 verbose=True, retain=False):

        self.data_dir = data_dir  # containing data files
        self.tmp_dir = tmp_dir  # used only for temp files
        self.output_dir = output_dir  # location to save animation
        self.data_xlsx = os.path.join(data_dir, data_file)

        self.verbose = verbose
        self.retain = retain

        # title that will appear on the animation
        if title:
            self.title = title
        else:
            self.title = 'Data source: {}'.format(data_file)
        # no. of frames per unit time in animation
        self.frames_per_tick = frames_per_tick

        # a list of pandas DataFrames, one per worksheet
        self.data_sheets = self._import_data()
        self.DF = pd.concat(self.data_sheets)
        self.DF.columns = ['x', 'y', 'z', 'ticks']

        # Initialise the Delaunay triangulation. This creates the
        # set of simplices that will be animated throughout all the frames.
        self.ticks = self.DF.ticks.unique()
        f1 = self.DF.loc[self.DF.ticks == self.ticks[0], ['x', 'y']]
        self.tri = scipy.spatial.Delaunay(f1)
        # Initialise frame dimensions
        self.tot_frames = (self.ticks[-1] - self.ticks[0]) * self.frames_per_tick
        self.frame_index = 0  # initialise frame counter
        # Initialise the dimensions of the plot and axis limits
        self.xmin = self.DF.x.min()
        self.xmax = self.DF.x.max()
        self.xpad = (self.xmax - self.xmin) / 20
        self.ymin = self.DF.y.min()
        self.ymax = self.DF.y.max()
        self.ypad = (self.ymax - self.ymin) / 20

        # prepare names of key files
        self.title_gif = '_'.join(self.title.split()) + '.gif'
        self.fn_gif = os.path.join(self.output_dir, self.title_gif)

        sns.set_palette("deep", desat=.6)
        sns.set_context(rc={"figure.figsize": (9, 9)})
        self.fig, self.ax = plt.subplots()

        self._clear_tmp_folder()  # start with clean slate
        self._generate_frames()
        self.start_img = self._get_start_image()
        self._stitch_frames()
        if not self.retain:
            self._clear_tmp_folder()  # end with clean workspace

    def _get_start_image(self):
        images = glob(os.path.join(self.tmp_dir, '*.png'))
        return images[0]

    def _import_data(self):
        """Generate a list of Pandas DataFrames,
        one per worksheet in the data file."""
        data_sheets = []
        sheets = pd.ExcelFile(self.data_xlsx).sheet_names
        for sheet in sheets:
            if self.verbose:
                print('Importing data for worksheet #{}'.format(sheet))
            df = pd.DataFrame(self._import_sheet_coords(sheet=sheet))
            df['tick'] = int(sheet)
            data_sheets.append(df)
        return data_sheets

    def _import_sheet_coords(self, sheet='Before'):
        """Data is imported into one pandas DataFrame with
        an extra column identifying the sheet of origin."""

        sheet_df = pd.read_excel(self.data_xlsx,
                                 sheet,
                                 index_col=None)
        sheet_df[['x', 'y']] = sheet_df[['x', 'y']].astype(float)
        # Subtract all y coords from their max in order to
        # retain the vertical orientation of the original image
        max_y = sheet_df.y.max()
        sheet_df.y = max_y - sheet_df.y
        return np.column_stack((sheet_df.x, sheet_df.y, sheet_df.z))

    def _set_up_ax(self, xlab='x', ylab='y'):
        """Set up the current axis for next frame to be plotted"""
        self.ax.set_aspect('equal', 'datalim')
        self.ax.set_xlim([self.xmin - self.xpad,
                          self.xmax + self.xpad])
        self.ax.set_ylim([self.ymin - self.ypad,
                          self.ymax + self.ypad * 2])
        self.ax.set_xlabel(xlab)
        self.ax.set_ylabel(ylab)
        self.ax.xaxis.grid(True, zorder=0)
        self.ax.yaxis.grid(True, zorder=0)
        self.ax.set_title(self.title + '\n')

    def _clear_tmp_folder(self):
        """Empty the tmp directory of all files."""
        for my_file in os.listdir(self.tmp_dir):
            the_path = os.path.join(self.tmp_dir, my_file)
            try:
                if os.path.isfile(the_path):
                    os.unlink(the_path)
            except Exception, e:
                print(e)

    def _stitch_frames(self):
        """Collate the Frames into an Animated GIF."""
        if self.verbose:
            print('Starting to stitch frames together...')
        with Image(filename=self.start_img) as img:
            for the_file in os.listdir(self.tmp_dir):
                f_path = os.path.join(self.tmp_dir, the_file)
                try:
                    if os.path.isfile(f_path) and f_path.endswith('.png'):
                        with Image(filename=f_path) as new_frame:
                            img.sequence.append(new_frame)
                except Exception, e:
                    print(e)

            img.save(filename=self.fn_gif)
        if self.verbose:
            print('...animation completed and saved.')
            print('File saved in: {}'.format(self.fn_gif))

    def _generate_frames(self):
        ntd = pd.DataFrame()  # Next Tick Data

        for idx, this_tick in enumerate(self.ticks[:-1]):
            if ntd.empty:
                ttd = self.DF[self.DF.ticks == this_tick]
            else:
                ttd = ntd.copy()

            next_tick = self.ticks[idx + 1]
            ntd = self.DF[self.DF.ticks == next_tick].copy()
            steps = (next_tick - this_tick) * self.frames_per_tick

            x1 = ttd.x
            y1 = ttd.y
            x2 = ntd.x
            y2 = ntd.y
            x_step = (x2 - x1) / steps
            y_step = (y2 - y1) / steps
            line_scale = (self.xmax - self.xmin) / self.tot_frames

            for f in range(self.frame_index, self.frame_index + steps):
                if self.verbose:
                    print('Generating frame {} of {}'.format(f+1, self.tot_frames))
                pathname = os.path.join(self.tmp_dir,
                                        str(f).zfill(4) + '.png')
                self._set_up_ax()

                # Draw the triangulation
                plt.triplot(x1, y1, self.tri.simplices,
                            zorder=1, alpha=0.5)
                x1 += x_step
                y1 += y_step

                # Draw slider to indicate frame position in total frames
                plt.plot([self.xmin, self.xmin + self.tot_frames * line_scale],
                         [self.ymax + self.ypad, self.ymax + self.ypad],
                         lw=1)
                plt.plot([self.xmin, self.xmin + (f + 1) * line_scale],
                         [self.ymax + self.ypad, self.ymax + self.ypad],
                         lw=3)

                # Save the current frame
                plt.savefig(pathname)
                plt.cla()

            self.frame_index += steps


def parse_fn(fn):
    if not os.path.isfile(fn):
        raise IOError('{} is not a file'.format(fn))
    elif not fn.endswith('.xlsx'):
        raise IOError('{} is not an Excel file'.format(fn))
    return fn, os.path.dirname(fn), os.path.basename(fn)


#@Gooey(advanced=True)
def main():
    parser = ArgumentParser(description="Analyse Tissue Deformation Datasets")
    parser.add_argument('filename',
                        help='Path to the Excel file to be processed.')
    parser.add_argument('title',
                        action="store",
                        help=("Title of completed project archive. "
                              "Put quotation marks around the title"
                              "if there are spaces in the text."))
    parser.add_argument("-f", "--frames_per_tick", type=int,
                        help="No. of frames for each step in relative time",
                        action="store")
    parser.add_argument("-r", "--retain",
                        help="Retain intermediate results in temp directory",
                        action="store_true",
                        default=False)
    parser.add_argument("-v", "--verbose",
                        help="Increase output verbosity",
                        action="store_true",
                        default=True)
    args = parser.parse_args()
    # print(args)
    pathname, data_dir, data_fn = parse_fn(args.filename)
    # print(pathname, data_dir, data_fn)
    FrameSequence(data_file=data_fn,
                  data_dir=data_dir,
                  title=args.title,
                  verbose=args.verbose,
                  retain=args.retain)


if __name__ == '__main__':
    main()