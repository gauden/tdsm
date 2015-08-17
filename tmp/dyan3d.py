
# coding: utf-8

# # Static Plots of Deformation

# **Date**: 3 January 2015  
# **Authors**: Gauden Galea, Gabriel L Galea  

# ## Abstract

# This Python notebook describes a method for visualizing the deformation of developing tissue using Delaunay triangulation. The general sequence of steps is:
# 
# 1. Import coordinate data from a set of points _before_ and _after_ deformation
# 2. Calculate the Delaunay triangulation of the points _before_ deformation
# 3. Calculate various coefficients for each of the triangles _after_ deformation
# 4. Plot visualizations that display the structure of the data, the movement of the points, and various coefficients mapped to colourings of the tiles and their edges

# ----

# ## User Configuration

# The global variables here can be used to alter the behaviour of the programme by the user:
# 
# - `DEBUG`: if set to `True`, the notebook will run a set of tests on dummy data, if set to `False` the file specified in `DATA_FILE` will be used as input data for the run
# - `DATA_FILE`: the filename of an Excel spreadsheet found in the `./data` directory to be used as source of before and after coordinates.

# In[1]:

DEBUG = False
DATA_FILE = 'MockPoints_09.xlsx'  # Note: this may be overwritten below
WORKSHEET_BEFORE = 'Before'
WORKSHEET_AFTER = 'After'
DEFAULT_IMG_FORMAT = 'jpeg'


# ### Over-ride DATA_FILE if needed
# 
# The default data file is named in the global variable `DATA_FILE`. In order to change it, directly edit the cell above or select a data file from the dropdown menu below.

# In[2]:

import os
from IPython.html import widgets # Widget definitions
from IPython.display import display # Used to display widgets in the notebook

DATA_DIR = os.path.join('.', 'data')
OUTPUT_DIR = os.path.join(DATA_DIR, 'output')
data_files = [fn for fn in os.listdir(DATA_DIR) 
              if fn.endswith('.xlsx') and not fn.startswith('~')]

#w = widgets.DropdownWidget(
#    values= data_files,
#    value = DATA_FILE,
#    description='Data file:',
#)
#display(w)


# In[3]:

#DATA_FILE = w.value
DATA_FILE


# ----

# ## Setup and Preliminaries

# In[4]:

get_ipython().magic(u'matplotlib inline')


# In[5]:

import os

import numpy as np
from numpy.linalg import norm
import pandas as pd
from scipy.spatial import Delaunay
import matplotlib as mpl
import matplotlib.pyplot as plt
import seaborn as sns


# ### Set Visualization Parameters and Global Variables

# In[6]:

sns.set_palette("deep", desat=.6)
sns.set_context(rc={"figure.figsize": (9, 7)})

# Select raw table display in pandas (enable or disable HTML tables)
pd.options.display.notebook_repr_html = False


# The global variables below should be constants and never changed by the user:

# In[7]:

DATA_DIR = os.path.join('.', 'data')
IMG_DIR = os.path.join('.', 'img')

if not DEBUG:
    TEST_TRIANGLES = [(15, 16, 22), (22, 16, 23)]
else:
    DATA_FILE = 'calibration_points.xlsx'
    TEST_TRIANGLES = [(0, 1, 2), (1, 2, 3), (2, 3, 4), (3, 4, 5)]

DATA_XLSX = os.path.join(DATA_DIR, DATA_FILE)
# if DATA_XLSX is '/path/to/foobar.ext'
# then DATA_EXPORT_FILE should be just 'foobar'
DATA_EXPORT_FILE = os.path.splitext( os.path.basename(DATA_XLSX) )[0]


# ### Utility Functions

# The next code block implements a triangle area calculator taken from a comment on [ActiveState code recipe](http://code.activestate.com/recipes/576896-3-point-area-finder/#c3).

# In[8]:

def area(vertices):
    """Given three vertex coordinates as numpy arrays, 
    return the area of a triangle."""
    
    a,b,c = vertices
    return 0.5 * norm(np.cross(b-a, c-a))


# In[9]:

def fig_setup(img_dir=IMG_DIR, filename='img',
              title_text=None, xlab='x', ylab='y',
              ext=DEFAULT_IMG_FORMAT, aspect='equal'):
    """Set up figure and axis with consistent settings,
    and return references to figure, main axis, 
    and pathname for saving the plot"""
    
    # Create a figure and collect references
    fig, ax = plt.subplots()
    
    # Set up main title text 
    # -- either provided in args
    #    or built up from pathname
    filename = '{}.{}'.format(filename, ext)
    pathname = os.path.join(IMG_DIR, filename)
    if title_text:
        ax.set_title(title_text + '\n')
    else:
        ax.set_title(pathname + '\n')
    
    # Set up labels, text, and aspect ratio
    ax.set_xlabel(xlab)
    ax.set_ylabel(ylab)
    ax.xaxis.grid(True, zorder=0)
    ax.yaxis.grid(True, zorder=0)
    
    if aspect:
        ax.set_aspect('equal', 'datalim')
    
    ax.margins( 0.05, 0.05 )
    
    return fig, ax, pathname


# In[10]:

def save_df_csv(df, descriptor):
    filename = '{}_{}.{}'.format(DATA_EXPORT_FILE, descriptor, 'csv')
    pathname = os.path.join(OUTPUT_DIR, filename)
    df.to_csv(pathname)


# In[11]:

def get_cmap(vmin=None, vmax=None, coefficient=[], 
             symmetrical=False, kind='diverging'):
    """Choose the colour palette and set boundary norms.
    
    vmin and vmax: if set, these keywords explicitly define the 
                   upper and lower bounds of the palette
    coefficient: a pandas data series or dataframe column. If present,
                 this over-rides vmin and vmax, which are set to the 
                 min and max of the sequence.
    symmetrical: if True, ensures a color palette centred around zero,
                 and vmin are adjusted accordingly
    kind: may be one of three values ['diverging', 'qualitative', 
          'sequential']. An appropriate palette is set for each.
          
    Returns a colormap and a norming object for plotting
    """
    if isinstance(coefficient, (pd.Series, pd.DataFrame)):
        vmin = coefficient.min()
        vmax = coefficient.max()
    if symmetrical:
        lim = max(abs(vmin), abs(vmax))
        vmin = -lim
        vmax = lim
    if kind == 'diverging':
        # from http://colorbrewer2.org/ diverging palette with 11 classes
        #pal = ['#a50026', '#ffffff', '#313695']
        pal = sns.color_palette("RdBu", 11)
    elif kind == 'qualitative':
        pal = sns.color_palette("Set2", 11)
    else: # assume kind is sequential
        pal = sns.color_palette("Blues", 11)
    
    cmap = sns.blend_palette(pal, 11, as_cmap=True)
    norm = mpl.colors.Normalize(vmin=vmin, vmax=vmax)
    return cmap, norm


# ## Import Data

# In[12]:

def import_coords(fn=DATA_XLSX, sheet='Before'):
    df = pd.read_excel(fn, sheet, index_col=None)
    df[['x', 'y']] = df[['x', 'y']].astype(float)
    # Subtract all y coords from their max in order to
    # retain the vertical orientation of the original image
    max_y = df.y.max()
    df.y = max_y - df.y
    return np.column_stack((df.x, df.y, df.z))


# In[13]:

ary_before = import_coords(sheet=WORKSHEET_BEFORE)
ary_after = import_coords(sheet=WORKSHEET_AFTER)


# ----

# ## Create Delaunay Triangulation

# Calculate the [Delaunay triangulation](http://docs.scipy.org/doc/scipy-0.14.0/reference/generated/scipy.spatial.Delaunay.html) for the points before the deformation and visualize it. The quiver diagram displays the location of each point before and after deformation.

# In[14]:

tri = Delaunay(ary_before[:,:2])


# ### Expand the DataFrame: Points, Edges, and Triangles

# For each of the simplices in the triangulation (`tri`) calculate the area of the triangle before and after the deformation, and the proportional change. Store these three values in a pandas DataFrame.

# In[15]:

areas = []
edges = []
for idx, simplex in enumerate(tri.simplices):
    # Calculate areas before and after
    v_before = np.array([ary_before[v] for v in simplex])
    area_before = area(v_before)
    v_after = np.array([ary_after[v] for v in simplex])
    area_after = area(v_after)
    
    # Calculate the coords of the bounding rect and centroid before and after
    def get_rect_dims(v):
        xmin, ymin, _ = v.min(axis=0)
        xmax, ymax, _ = v.max(axis=0)
        return xmax-xmin, ymax-ymin
    
    width_before, height_before = get_rect_dims(v_before)
    width_after, height_after = get_rect_dims(v_after)
    width_delta = (width_after-width_before) / width_before
    height_delta = (height_after-height_before) / height_before
    
    x_centroid_bfr, y_centroid_bfr = v_before.mean(axis=0)[:2]
    x_centroid_aft, y_centroid_aft = v_after.mean(axis=0)[:2]    
    
    # Calculate edge deltas
    x_deltas = []
    y_deltas = []
    for edge in [(0,1), (0,2), (1,2)]:
        i,j = edge
        
        # Calculate Euclidean distances before and after
        # From: http://stackoverflow.com/questions/1401712/
        euclid_before = norm(np.array(v_before[i]) - np.array(v_before[j]))
        euclid_after = norm(np.array(v_after[i]) - np.array(v_after[j]))

        # unpack x,y coordinates and toss the z
        xi_bfr, yi_bfr, _ = v_before[i]
        xj_bfr, yj_bfr, _ = v_before[j] 
        xi_aft, yi_aft, _ = v_after[i]
        xj_aft, yj_aft, _ = v_after[j]
        
        x_len_bfr = abs(xi_bfr - xj_bfr)
        x_len_aft = abs(xi_aft - xj_aft)
        denom = x_len_bfr if abs(x_len_bfr) > 0 else 1
        x_d = (x_len_aft - x_len_bfr) / denom
        x_deltas.append(x_d)
        
        y_len_bfr = abs(yi_bfr - yj_bfr)
        y_len_aft = abs(yi_aft - yj_aft)
        denom = y_len_bfr if abs(y_len_bfr) > 0 else 1
        y_d = (y_len_aft - y_len_bfr) / denom
        y_deltas.append(y_d)
        
        edge_rec = (idx, simplex, [i,j],
                    x_len_bfr, x_len_aft,
                    y_len_bfr, y_len_aft,
                    euclid_before, euclid_after)
        edges.append(edge_rec)
    
    x_delta = sum(x_deltas) / 3
    y_delta = sum(y_deltas) / 3
    
    rec = (idx, simplex, area_before, area_after, 
           (area_after - area_before)/area_before,
           x_delta, y_delta,
           width_before, height_before, 
           width_after, height_after, 
           width_delta, height_delta,
           x_centroid_bfr, y_centroid_bfr,
           x_centroid_aft, y_centroid_aft)
    areas.append(rec)


# ### Points DataFrame: Inspect and Save
# 
# **Note**: The record for each point includes a reference to its ImageJ ID (see the last column of the DataFrame)

# In[16]:

points_df = pd.DataFrame(np.column_stack((ary_before, ary_after)),
                         columns = ['x_before', 'y_before', 'z_before',
                                    'x_after', 'y_after', 'z_after'])
points_df['ImageJ_id'] = points_df.index + 1


# In[17]:

# put the ImageJ ID on left of DataFrame
cols = points_df.columns.tolist()
cols = cols[-1:] + cols[:-1]
points_df = points_df[cols]


# In[18]:

points_df.head()


# In[19]:

points_df[cols[1:]].describe()


# In[20]:

save_df_csv(points_df, 'points')


# ### Edges DataFrame: Inspect and Save
# 
# **Note**: The record for each edge includes a reference to the id of the respective simplex (see the first column of the DataFrame)

# In[21]:

edges_df = pd.DataFrame(edges, 
                        columns = ['simplex_id', 'simplex', 'edge',
                                   'x_len_bfr', 'x_len_aft',
                                   'y_len_bfr', 'y_len_aft',
                                   'euclid_before', 'euclid_after'])
edges_df.head()


# In[22]:

edges_df[edges_df.columns[1:]].describe()


# In[23]:

save_df_csv(edges_df, 'edges')


# ### Triangles DataFrame: Inspect and Save
# 
# **Note**: The record for each simplex includes its id as it appears on the labelled plot.

# In[24]:

df = pd.DataFrame(areas, columns=['simplex_id', 'simplex', 'area_before', 'area_after', 
                                  'percent_change', 
                                  'x_delta', 'y_delta',
                                  'width_before', 'height_before',
                                  'width_after', 'height_after',
                                  'width_delta', 'height_delta',
                                  'x_centroid_bfr', 'y_centroid_bfr',
                                  'x_centroid_aft', 'y_centroid_aft'])
df.head()


# A numerical and visual summary of the percentage change in areas follows (see below):

# In[25]:

df.describe()


# At this stage we can export the triangle dataset and all calculated indices.

# In[26]:

save_df_csv(df, 'triangles')


# In[27]:

fig, ax, pathname = fig_setup(filename='delaunay_triangulation_plain')

plt.triplot(ary_before[:,0], ary_before[:,1], tri.simplices.copy(), 
            zorder=1, alpha=0.5)

for idx, row in df[['x_centroid_bfr', 'y_centroid_bfr']].iterrows():
    plt.text(row[0], row[1], row.name, ha='center') # label triangles

plt.savefig(pathname)
plt.show()


# In[28]:

fig, ax, pathname = fig_setup(filename='delaunay_triangulation_quiver')

plt.triplot(ary_before[:,0], ary_before[:,1], tri.simplices.copy(), 
            zorder=1, alpha=0.5)
plt.triplot(ary_after[:,0], ary_after[:,1], tri.simplices.copy(), 
            zorder=2, alpha=0.2)
plt.quiver(ary_before[:,0], ary_before[:,1], 
           ary_after[:,0]-ary_before[:,0], 
           ary_after[:,1]-ary_before[:,1],
           color = sns.xkcd_rgb["pale red"], zorder=3,
           width=0.004, headwidth=3., headlength=4.,
           scale=1, scale_units='xy')

plt.savefig(pathname)
plt.show()


# ----

# ## Colour the Triangulation by Percent Change in Area

# In[29]:

fig, ax, pathname = fig_setup(filename='hist_area_delta',
                              xlab='$\delta Area$',
                              ylab='Number of Triangles',
                              aspect=None)

plt.hist(df.percent_change, bins=100)
plt.axvline(x=df.percent_change.mean(), linewidth=1, color='black')

plt.savefig(pathname)
plt.show()


# In[30]:

fig, ax, pathname = fig_setup(filename='triangulation_fill_by_pct_change_area')

# change symmetrical [True, False], kind ['diverging', 'sequential']
cmap, norm = get_cmap(vmax = 1, vmin = -1, 
                      symmetrical=True, kind='diverging')

plt.tripcolor(ary_before[:,0], ary_before[:,1], tri.simplices.copy(),
              facecolors=df.percent_change, 
              shading='flat', 
              cmap=cmap, norm=norm, edgecolors='k')
plt.colorbar()

plt.savefig(pathname)
plt.show()


# ----

# ## Colour the Triangulation by Width Delta

# In[31]:

fig, ax, pathname = fig_setup(filename='hist_width_delta',
                              xlab='Width $\delta$',
                              ylab='Number of Triangles',
                              aspect=None)

plt.hist(df.width_delta, bins=100)

plt.savefig(pathname)
plt.show()


# In[32]:

fig, ax, pathname = fig_setup(filename='triangulation_fill_by_width_delta')

# change symmetrical [True, False], kind ['diverging', 'sequential']
cmap, norm = get_cmap(vmax = 1, vmin = -1, 
                      symmetrical=True, kind='diverging')

plt.tripcolor(ary_before[:,0], ary_before[:,1], tri.simplices.copy(),
              facecolors=df.width_delta, 
              shading='flat', 
              cmap=cmap, norm=norm, edgecolors='k')
plt.colorbar()

plt.savefig(pathname)
plt.show()


# ----

# ## Colour the Triangulation by Height Delta

# In[33]:

fig, ax, pathname = fig_setup(filename='hist_height_delta',
                              xlab='Height $\delta$',
                              ylab='Number of Triangles',
                              aspect=None)

plt.hist(df.height_delta, bins=100)

plt.savefig(pathname)
plt.show()


# In[34]:

fig, ax, pathname = fig_setup(filename='triangulation_fill_by_height_delta')

# change symmetrical [True, False], kind ['diverging', 'sequential']
cmap, norm = get_cmap(vmax = 1, vmin = -1,
                      symmetrical=True, kind='diverging')

plt.tripcolor(ary_before[:,0], ary_before[:,1], tri.simplices.copy(),
              facecolors=df.height_delta, 
              shading='flat', 
              cmap=cmap, norm=norm, edgecolors='k')

plt.colorbar()

plt.savefig(pathname)
plt.show()


# ## Quiver Plots for movement along X and Y axes

# In[35]:

fig, ax, pathname = fig_setup(filename='delaunay_triangulation_plain_x_delta')

plt.triplot(ary_before[:,0], ary_before[:,1], tri.simplices.copy(), 
            zorder=1, alpha=0.5)
plt.quiver(ary_before[:,0], ary_before[:,1], 
           ary_after[:,0]-ary_before[:,0], 0,
           color = sns.xkcd_rgb["pale red"], zorder=2,
           width=0.004, headwidth=3., headlength=4.,
           scale=1, scale_units='x')

plt.savefig(pathname)
plt.show()


# In[36]:

fig, ax, pathname = fig_setup(filename='delaunay_triangulation_plain_y_delta')

plt.triplot(ary_before[:,0], ary_before[:,1], tri.simplices.copy(), 
            zorder=1, alpha=0.5)
plt.quiver(ary_before[:,0], ary_before[:,1], 
           0, ary_after[:,1]- ary_before[:,1],
           color = sns.xkcd_rgb["pale red"], zorder=2,
           width=0.004, headwidth=3., headlength=4.,
           scale=1, scale_units='y')

plt.savefig(pathname)
plt.show()


# ----

# # Annex

# ## Tests for membership and congruence
# 
# 1. Test whether a given triangle (defined as a tuple of the indices of its vertices) is to be found inside a set of triangles
# 2. For any two triangles (defined as a tuple of the indices of their vertices) are congruent, i.e. have the same vertices

# In[37]:

def tri_is_in(test, group):
    """Returns True if test (triangle) is in group"""
    result = False
    for tri in group:
        if (test[0] in tri) and (test[1] in tri) and (test[2] in tri):
            result = True
            break
    return result


# In[38]:

group = [(0, 1, 2), (1, 2, 3), (2, 3, 4), (3, 4, 5)]
test_true = (1, 2, 3)
test_false = (1, 2, 16)

assert tri_is_in(test_true, group) == True
assert tri_is_in(test_false, group) == False


# In[39]:

def tri_is_congruent(tri_a, tri_b):
    """Returns True if tri_a and tri_b have the same vertices."""
    if (tri_a[0] in tri_b) and (tri_a[1] in tri_b) and (tri_a[2] in tri_b):
        return True
    else:
        return False


# In[40]:

assert tri_is_congruent((0, 1, 2), (2, 1, 0)) == True
assert tri_is_congruent((10, 1, 2), (2, 1, 0)) == False


# ### Test for Area Function

# In[41]:

report = """Area of triangle:
    Vertex coords (before): {}
    Area before:            {}
    
    Vertex coords (after):  {}
    Area after:             {}
    
Percentage change area: {}
----
"""

for tng in TEST_TRIANGLES:
    v_before = [ary_before[v] for v in tng]
    area_before = area(v_before)
    v_after = [ary_after[v] for v in tng]
    area_after = area(v_after)
    pct = (area_before - area_after)/area_before
    
    print report.format(v_before, area_before, v_after, area_after, pct)


# ### Test for Euclidean Distance Function

# In[42]:

report = """Euclidean Distance:
    x,y,z coords (before): {}    
                  (after): {}
    Distance:              {}
----
"""

for tng in TEST_TRIANGLES:
    v_before = np.array([ary_before[v] for v in tng])
    v_after = np.array([ary_after[v] for v in tng])
    for vb, va in zip(v_before, v_after):
        vb = np.array(vb)
        va = np.array(va)
        dist = norm(vb - va)
        print report.format(vb, va, dist)


# ----

# ## TODO
# 
# - *Animate the movement* with shading and simplex labels included as well as recording parameter changes (e.g. chnages in area, width, or height) for a given simplex tracked and plotted over time
# - *Mask off triangles*: option to exclude from the plot those triangles that do not meet given criteria 
# - *Option to colour edges by some index value*: Calculate delta-x and delta-y for each edge and colour using `edgecolors` parameter
# - *Option to apply gradient shade by some index*: Use the delta-x and delta-y values to shade by point colour (Gouraud shading) as per the documentation:
# 
# > *shading* may be 'flat' (the default) or 'gouraud'. If *shading*
# > is 'flat' and C values are defined at points, the color values
# > used for each triangle are from the mean C of the triangle's
# > three points. If *shading* is 'gouraud' then color values must be
# > defined at points.  *shading* of 'faceted' is deprecated;
# > please use *edgecolors* instead.
# 
# ## Done
# 
# - *Colormaps should centre on zero*: Provide the option to set the maximum and minimum values in the heat map legend so that different graphs can be shown on the same colour scale. Ideally, 0 shows as white (if this is diffuclt I can change the LUT later). **See docmentation for `get_cmap()` function**
# - *Align ID of points between notebook and ImageJ export*: Ensure that the ID of the ImageJ import file is the same as the ID of the exported csv datasets -- **Workaround: export ID of each simplex with its respective record**
# - *Label each simplex*: option to add the ID of each simplex on the plot, locating the label on the centroid of the simplex
# - *Add arrows to show displacement of each point*: add arrows from each point before to the point coordinates after
# - *Test triangle function*: Check why all triangle areas are integers; is there a rounding error in the formula?
# - *Data export*: Export csv versions of the datasets: points, triangles, and edges

# ----

# # Annex 2
# 
# ## Exploration of Strain Calculation Errors

# In[ ]:

edges_df.head()


# In[ ]:

t_df = edges_df[edges_df.x_len_bfr >= 30]
t_df['x_strain'] = pd.Series((t_df.x_len_aft - t_df.x_len_bfr) / t_df.x_len_bfr)
t_df.x_strain.describe()


# In[ ]:

sns.regplot(t_df.x_len_bfr, t_df.x_strain)


# In[ ]:

t_df = edges_df[edges_df.y_len_bfr >= 30]
t_df['y_strain'] = pd.Series((t_df.y_len_aft - t_df.y_len_bfr) / t_df.y_len_bfr)
t_df.y_strain.describe()


# In[ ]:

sns.regplot(t_df.y_len_bfr, t_df.y_strain)

