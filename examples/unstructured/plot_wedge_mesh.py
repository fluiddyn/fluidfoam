"""
Plot a wedge mesh from a named region
=====================================

This two-cell mesh has two inclined patches named ``front`` and ``back``.
They overlap when viewed along x. Viewed along y, they appear on opposite
sides of x = 0.
"""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection

from fluidfoam import MeshVisu

# %%
# Set ``region="fluid"`` to read the mesh in ``constant/fluid/polyMesh/``.
# The two sides have identical yz projections, so MeshVisu draws one side.
# Sphinx-Gallery runs in the example directory without defining __file__.
example_dir = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
case = example_dir.parents[1] / "output_samples" / "wedge"
side_view = MeshVisu(case, region="fluid", plane="yz")

# %%
# In the xz view, use ``boundary`` to draw the whole front patch. Omitting it
# here would select only the wall in the plane through the first mesh point.
front_view = MeshVisu(case, region="fluid", plane="xz", boundary="front")

fig, axes = plt.subplots(1, 2, figsize=(7, 3), constrained_layout=True)
for ax, mesh, horizontal, title in [
    (axes[0], side_view, "y", "Coincident wedge sides"),
    (axes[1], front_view, "x", "Front patch"),
]:
    ax.add_collection(LineCollection(mesh.get_all_edgesInBox(), linewidths=2))
    ax.autoscale()
    ax.set(aspect="equal", xlabel=horizontal, ylabel="z", title=title)

# Label the ends of the narrow x projection in mesh coordinates.
axes[1].set_xticks([1 / 16, 3 / 16])
axes[1].set_xticklabels(["1/16", "3/16"])
plt.show()
