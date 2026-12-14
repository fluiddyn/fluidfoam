"""Visualisation of 2D OpenFoam Mesh with Python
================================================
This module provides functions to read 2D OpenFoam Mesh:

.. autoclass:: MeshVisu

.. automethod:: MeshVisu.get_xlim

.. automethod:: MeshVisu.get_ylim

.. automethod:: MeshVisu.get_zlim

.. automethod:: MeshVisu.get_all_edgesInBox

.. automethod:: MeshVisu.update_box

.. automethod:: MeshVisu.get_box

.. automethod:: MeshVisu.set_box_to_mesh_size

"""

from fluidfoam import OpenFoamFile
import os
import numpy as np


class MeshVisu(object):
    """
    List the projected edges of a planar or wedge OpenFOAM mesh.

    For planar meshes, select faces in the coordinate plane through the
    first mesh point. If two wedge patches have identical projected edges,
    use the first wedge patch instead. The box applies to the selected
    faces in 3D, before projection.

    Args:
        path: str\n

        box:  tuple of box's dimension: ((xmin, ymin, zmin), (xmax, ymax, zmax))\n
               (if None, includes the whole mesh)\n

        plane: str  coordinate plane onto which edges are projected, either:\n
               'xy': the xy-plane of outgoing normal z (default value)\n
               'xz': the xz-plane of outgoing normal -y\n
               'yz': the yz-plane of outgoing normal x \n
        time_name: str ('latestTime' is supported)\n
        region: optional OpenFOAM mesh region.
        boundary: optional patch name. Project only this patch, e.g. to
            choose a wedge side when the two projections differ.
        verbose : True or False (default: True)\n

    A way you might use me is:
        MyMesh = fluidfoam.MeshVisu(path = 'path_of_OpenFoam_case')

    Then a minimal example to generate and save vectorial mesh figure could be:
        import matplotlib.pyplot as plt\n
        from  matplotlib.collections import LineCollection\n
        fig, ax = plt.subplots()

        ln_coll = LineCollection(MyMesh.get_all_edgesInBox())

        ax.add_collection(ln_coll, autolim=True)\n
        plt.savefig('./myMesh.svg', dpi=fig.dpi, transparent = True, bbox_inches = 'tight')

    """

    def __init__(
        self,
        path: str,
        box: tuple | None = None,
        plane: str = "xy",
        time_name: str | None = None,
        verbose: bool = True,
        *,
        region: str | None = None,
        boundary: str | None = None,
    ) -> None:
        mesh_dir = os.path.join(region or "", "polyMesh")
        constant_mesh = os.path.join(path, "constant", mesh_dir)
        self.__facefile = OpenFoamFile(constant_mesh, name="faces", verbose=verbose)
        self.__pointfile = OpenFoamFile(
            path=path,
            time_name=time_name if time_name is not None else "constant",
            name=os.path.join(mesh_dir, "points"),
            verbose=verbose,
        )

        if box is not None:
            # box = ((xmin, ymin, zmin), (xmax, ymax, zmax))
            if len(box[0]) != 3 or len(box[1]) != 3:
                raise ValueError(
                    "box mins and maxs must be float tuples of lenght 3"
                )
            self.__box = box
        else:
            # if no box is given, the default size is the whole mesh
            self._set_box_to_mesh_size(verbose=verbose)

        self.__plane = plane
        self._set_plane_coord(plane)
        self.__patch_faces = self._select_patch(constant_mesh, boundary, verbose)
        self._set_edges_in_box(verbose=verbose)

    def update_box(self, box: tuple, verbose: bool = True) -> None:
        """updates the mesh visualization box

        Args:
            box: tuple ((xmin, ymin, zmin), (xmax, ymax, zmax))

        A way you might use me is:\n
            MyMesh.update(box = ((0, 0, -1), (0.05, 0.05, 1)))

        """
        if len(box[0]) != 3 or len(box[1]) != 3:
            raise ValueError("box mins and maxs must be float tuples of lenght 3")
        self.__box = box
        # update egdes in box
        self._set_edges_in_box(verbose=verbose)

    def get_box(self) -> tuple:
        """return the mesh visualization box

        Returns:
            tuple: ((xmin, ymin, zmin), (xmax, ymax, zmax))"""
        return self.__box

    def get_xlim(self) -> tuple[float, float]:
        """returns the x limits of the mesh visualization box.

        Returns:
            tuple of floats: (xmin, xmax)
        """
        return (self.__box[0][0], self.__box[1][0])

    def get_ylim(self) -> tuple[float, float]:
        """returns the y limits of the mesh visualization box.

        Returns:
            tuple of floats: (ymin, ymax)
        """
        return (self.__box[0][1], self.__box[1][1])

    def get_zlim(self) -> tuple[float, float]:
        """returns the z limits of the mesh visualization box.

        Returns:
            tuple of floats: (zmin, zmax)
        """
        return (self.__box[0][2], self.__box[1][2])

    def set_box_to_mesh_size(self, verbose: bool = False) -> None:
        """Set the mesh visualization box to mesh size and update the edges
        in the box."""
        self._set_box_to_mesh_size(verbose=verbose)
        self._set_edges_in_box(verbose=verbose)

    def _set_box_to_mesh_size(self, verbose=False):
        """Set the mesh visualization box to mesh size (the edges in the box
        are not updated)."""
        minx = np.min(self.__pointfile.values_x)
        miny = np.min(self.__pointfile.values_y)
        minz = np.min(self.__pointfile.values_z)
        maxx = np.max(self.__pointfile.values_x)
        maxy = np.max(self.__pointfile.values_y)
        maxz = np.max(self.__pointfile.values_z)
        self.__box = ((minx, miny, minz), (maxx, maxy, maxz))
        if verbose:
            print(
                f"Box set to mesh size: \n (minx, miny, minz) = {self.__box[0]} \
                \n (maxx, maxy, maxz) = {self.__box[1]}"
            )

    def _select_patch(self, mesh_dir, boundary, verbose):
        """Return face indices for a patch, or None to use the planar check."""
        try:
            patches = OpenFoamFile(
                mesh_dir, name="boundary", verbose=verbose
            ).boundaryface
        except FileNotFoundError:
            if boundary is not None:
                raise
            # Minimal planar cases can contain just points and faces.
            return None

        def face_range(patch):
            start = int(patch[b"startFace"])
            return range(start, start + int(patch[b"nFaces"]))

        if boundary is not None:
            patch = patches.get(boundary.encode())
            if patch is None:
                raise ValueError(f"Unknown boundary patch: {boundary!r}")
            return face_range(patch)

        sides = [
            face_range(patch)
            for patch in patches.values()
            if patch.get(b"type") == b"wedge"
        ]
        if len(sides) == 2:
            first, second = sides
            projected = self._projected_edges(first)
            if projected and projected == self._projected_edges(second):
                return first
        return None

    def _face_edges(self, faces, point_in_plane=None):
        """Yield successive vertex pairs, including the closing edge."""
        for i in faces:
            vertices = self._get_face(i)["id_pts"]
            if point_in_plane is not None and not all(point_in_plane[vertices]):
                continue
            for index, vertex in enumerate(vertices):
                yield vertices[index - 1], vertex

    def _projected_edges(self, faces):
        """Compare wedge sides independently of vertex IDs and face winding."""
        x, y = self._projection_coordinates(self.__plane)
        edges = set()
        for i, j in self._face_edges(faces):
            a, b = (x[i], y[i]), (x[j], y[j])
            if a != b:
                edges.add((a, b) if a < b else (b, a))
        return edges

    def _set_edges_in_box(self, verbose=False):
        """Collect unique edges with at least one endpoint inside the 3D box."""
        plane = self.__plane
        box = self.get_box()

        x = self.__pointfile.values_x
        y = self.__pointfile.values_y
        z = self.__pointfile.values_z
        box_min, box_max = box
        point_in_box = (
            (x >= box_min[0])
            & (x <= box_max[0])
            & (y >= box_min[1])
            & (y <= box_max[1])
            & (z >= box_min[2])
            & (z <= box_max[2])
        )

        faces = self.__patch_faces
        point_in_plane = None
        if faces is None:
            faces = range(self.__facefile.nfaces)
            normal_coordinate = {"xy": z, "xz": y, "yz": x}[plane]
            point_in_plane = normal_coordinate == self._get_plane_coord()

        edges = set()
        for i, j in self._face_edges(faces, point_in_plane):
            if point_in_box[i] or point_in_box[j]:
                edges.add((i, j) if i < j else (j, i))
        self._build_edges(edges, plane)

    def _projection_coordinates(self, plane):
        if plane == "xy":
            return (self.__pointfile.values_x, self.__pointfile.values_y)
        elif plane == "xz":
            return (self.__pointfile.values_x, self.__pointfile.values_z)
        elif plane == "yz":
            return (self.__pointfile.values_y, self.__pointfile.values_z)
        else:
            raise ValueError(
                f"Unknown plane: {plane}. Must be 'xy', 'xz', or 'yz'."
            )

    def _build_edges(self, id_edges, plane):
        coords = self._projection_coordinates(plane)
        self.__edgesInBox = [
            ((coords[0][i], coords[1][i]), (coords[0][j], coords[1][j]))
            for i, j in id_edges
        ]

    def get_all_edgesInBox(self) -> list:
        """
         return the list of all edges in box. \n
         Eatch edge is describe by a tuple of tuples of float: ((x0, y0), (x1, y1)). \n
         (x0, y0) being the coordonates of the fisrt point, (x1, y1), the
         coordinates of the second point. \n
         This list can be given as an argument to the matplotlib LineCollection
         function, which allows to display a large number of segments on an image.

        Returns:
            list of tuples
        """
        return self.__edgesInBox

    def _set_plane_coord(self, plane):
        """we assume mesh is 2D planar. Therefore there is only
        one cell in the third direction (normal to mesh), so the 3rd coordinates
        of the mesh points have only two possible values. We choose one of them
        arbitrarily, named it __plane_coord.
        We will only draw the segments belonging to the plane at __plane_coord.

        """
        if plane == "xy":
            self.__plane_coord = self.__pointfile.values_z[0]
        elif plane == "xz":
            self.__plane_coord = self.__pointfile.values_y[0]
        elif plane == "yz":
            self.__plane_coord = self.__pointfile.values_x[0]
        else:
            raise ValueError(
                f"Unknown plane: {plane}. Must be 'xy', 'xz', or 'yz'."
            )

    def _get_plane_coord(self):
        """we assume mesh is 2D planar,
        return the plan coordonate in normal direction"""
        return self.__plane_coord

    def _get_face(self, i):
        """get the dictionnary describing the face i"""
        return self.__facefile.faces[i]

    def _is_point_in_box(self, i, box):
        """return a booleen, True if the point of indice i in inside
        the box, False otherwise.
        """
        x = self.__pointfile.values_x[i]
        y = self.__pointfile.values_y[i]
        z = self.__pointfile.values_z[i]
        # box[0] = (xmin, ymin, zmin)
        # box[1] = (xmax, ymax, zmax)
        if box[0][0] > x or box[1][0] < x:
            return False
        elif box[0][1] > y or box[1][1] < y:
            return False
        elif box[0][2] > z or box[1][2] < z:
            return False
        else:
            return True

    def _is_face_in_plane(self, face, plane, plane_coord):
        """
        check if all points of the face belong to the plane

        Note: This method is kept for backward compatibility but is now
        less used due to optimization in _set_edges_in_box().
        """
        if plane == "xy":
            z = self.__pointfile.values_z
            for j in face["id_pts"]:
                if z[j] != plane_coord:
                    return False

        elif plane == "xz":
            y = self.__pointfile.values_y
            for j in face["id_pts"]:
                if y[j] != plane_coord:
                    return False

        elif plane == "yz":
            x = self.__pointfile.values_x
            for j in face["id_pts"]:
                if x[j] != plane_coord:
                    return False
        else:
            raise ValueError(
                f"Unknown plane: {plane}. Must be 'xy', 'xz', or 'yz'."
            )

        return True
