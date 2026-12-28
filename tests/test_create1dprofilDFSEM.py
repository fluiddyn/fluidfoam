import unittest
import numpy as np
import pytest
from fluidfoam import (
    create1dprofilDFSEM,
    read1dprofilDFSEM,
    readfield,
    readmesh,
)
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


@pytest.mark.parametrize(
    "axisW, order_R",
    [("Y", [0, 1, 2, 3, 4, 5]), ("Z", [0, 2, 1, 5, 4, 3])],
)
def test_write_then_read(tmp_path, axisW, order_R):
    """read1dprofilDFSEM gives back what create1dprofilDFSEM wrote."""
    (tmp_path / "constant" / "boundaryData" / "inlet" / "0").mkdir(
        parents=True
    )
    status = create1dprofilDFSEM(
        sol1d, str(tmp_path), "inlet", "200", "Y", "U", "k", "omega", "R", axisW
    )
    assert status == "create 1D profiles DFSEM: done"

    coord, U, L, R, size1d = read1dprofilDFSEM(
        str(tmp_path), "inlet", "0", axisW
    )

    _, Y, _ = readmesh(sol1d)
    k = readfield(sol1d, "200", "k")
    omega = readfield(sol1d, "200", "omega")
    assert size1d == Y.size
    np.testing.assert_allclose(coord, Y, rtol=1e-12)
    np.testing.assert_allclose(U, readfield(sol1d, "200", "U")[0], rtol=1e-12)
    np.testing.assert_allclose(
        L, np.minimum(np.sqrt(k) / omega, 0.41 * (Y.max() - Y)), rtol=1e-12
    )
    np.testing.assert_allclose(
        R, readfield(sol1d, "200", "R")[order_R].T, rtol=1e-12
    )


@pytest.mark.parametrize(
    "axis, axisW", [("Z", "Y"), ("X", "Y"), ("Y", "X")]
)
def test_unsupported_axes(tmp_path, axis, axisW):
    """Unsupported axes raise before any file is written."""
    boundary = tmp_path / "constant" / "boundaryData" / "inlet"
    (boundary / "0").mkdir(parents=True)
    with pytest.raises(ValueError, match="not implemented"):
        create1dprofilDFSEM(
            sol1d,
            str(tmp_path),
            "inlet",
            "200",
            axis,
            "U",
            "k",
            "omega",
            "R",
            axisW,
        )
    assert [p for p in boundary.rglob("*") if p.is_file()] == []
