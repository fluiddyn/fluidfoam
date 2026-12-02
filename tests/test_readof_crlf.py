"""ASCII files with CRLF (Windows) line endings must be read exactly like
LF files (regression test for the CRLF fix of PR #82: the ASCII face parser
compares whole lines, so files written on Windows used to fail)."""

import os
import tempfile
import unittest

import numpy as np

try:
    from fluidfoam import readof
except ImportError:  # standalone use
    import readof

HEADER = """FoamFile
{{
    version     2.0;
    format      ascii;
    class       {cls};
    object      {obj};
}}

"""

FIELD = """dimensions [0 0 0 0 0 0 0];

internalField nonuniform List<scalar>
4
(1.1
2.2
3.3
4.4)
;

"""


class CrlfTestCase(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.path = self._tmpdir.name
        os.makedirs(os.path.join(self.path, "0"))

    def _write_field(self, name, newline):
        text = HEADER.format(cls="volScalarField", obj=name) + FIELD
        target = os.path.join(self.path, "0", name)
        with open(target, "wb") as f:
            f.write(text.replace("\n", newline).encode("ascii"))

    def test_ascii_crlf_read_like_lf(self):
        self._write_field("alpha_lf", "\n")
        self._write_field("alpha_crlf", "\r\n")
        lf = readof.OpenFoamFile(
            self.path, time_name="0", name="alpha_lf", verbose=False
        )
        crlf = readof.OpenFoamFile(
            self.path, time_name="0", name="alpha_crlf", verbose=False
        )
        self.assertTrue(crlf.is_ascii)
        self.assertNotIn(b"\r\n", crlf.content)
        self.assertEqual(crlf.type_data, "scalar")
        np.testing.assert_allclose(crlf.values, [1.1, 2.2, 3.3, 4.4])
        np.testing.assert_allclose(crlf.values, lf.values)


if __name__ == "__main__":
    unittest.main()
