import unittest
from fluidfoam import create1dprofilDFSEM
import os

sol = "output_samples/DFSEM/"

case3d = "3D/"
case1d = "1D/"

sol1d = os.path.join(sol, case1d)
sol3d = os.path.join(sol, case3d)

timename = "200"
boundary_name = "inlet/"
axis = "Y"


class SimpleTestCase(unittest.TestCase):
    def test_functions(self):
        create1dprofilDFSEM(
            sol1d,
            sol3d,
            boundary_name,
            "200",
            axis,
            "U",
            "k",
            "omega",
            "R",
            "Y",
        )


def test_swapped_axes_exchange_tensor_components(tmp_path, monkeypatch):
    """With axis="Y" and axisW="Z" the Y and Z components are exchanged."""
    import numpy as np
    import fluidfoam.processing1d as processing1d

    original_readfield = processing1d.readfield

    def readfield(path, time_name, name, *args, **kwargs):
        field = original_readfield(path, time_name, name, *args, **kwargs)
        if name == "R":
            # XX, XY, XZ, YY, YZ, ZZ with a distinct value for each component
            field = np.arange(1.0, 7.0)[:, None] * np.ones(field.shape[1])
        return field

    monkeypatch.setattr(processing1d, "readfield", readfield)
    boundary = tmp_path / "constant" / "boundaryData" / "inlet" / "0"
    boundary.mkdir(parents=True)

    create1dprofilDFSEM(
        sol1d, str(tmp_path), "inlet", "200", "Y", "U", "k", "omega", "R", "Z"
    )

    def read_rows(name):
        lines = (boundary / name).read_text().split("\n")[1:-2]
        return np.array(
            [line.strip("()").split() for line in lines], dtype=float
        )

    # XX, XZ, XY, ZZ, YZ, YY of the 1D case
    np.testing.assert_array_equal(read_rows("R")[0], [1, 3, 2, 6, 5, 4])

    velocity = original_readfield(sol1d, "200", "U")
    np.testing.assert_allclose(
        read_rows("U"), velocity[[0, 2, 1]].T, rtol=1e-12
    )
