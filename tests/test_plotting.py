import re
import tempfile
import unittest
from pathlib import Path

from utils.plotting import stack_eps


def write_panel(path, width, height, llx=0, lly=0):
    path.write_text('%!PS-Adobe-3.0 EPSF-3.0\n'
                    f'%%BoundingBox: {llx} {lly} {llx + width} {lly + height}\n'
                    '%%EndComments\n'
                    f'% panel {path.stem}\n'
                    'showpage\n')
    return path


def bounding_box(path):
    return [float(v) for v in re.search(r'^%%BoundingBox: (.*)$', path.read_text(), re.M).group(1).split()]


def offsets(path):
    return {name: (float(x), float(y)) for x, y, name in
            re.findall(r'^(\S+) (\S+) translate\n%%BeginDocument: (\S+)$', path.read_text(), re.M)}


class StackEpsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def stack(self, *sizes, gap=200):
        panels = [write_panel(self.dir / f'{name}.eps', *size) for name, size in zip('abc', sizes)]
        out = self.dir / 'out.eps'
        stack_eps(panels, out, gap=gap, dpi=1200)
        return out

    def test_should_make_bounding_box_as_wide_as_widest_panel(self):
        out = self.stack((300, 200), (400, 100))

        self.assertEqual(bounding_box(out)[2], 400)

    def test_should_make_bounding_box_as_tall_as_panels_plus_gap(self):
        out = self.stack((300, 200), (400, 100), gap=200)  # 200 px at 1200 dpi = 12 pt

        self.assertEqual(bounding_box(out)[3], 312)

    def test_should_put_first_panel_on_top(self):
        out = self.stack((300, 200), (400, 100))

        self.assertEqual(offsets(out)['a.eps'], (0, 112))

    def test_should_put_last_panel_at_bottom(self):
        out = self.stack((300, 200), (400, 100))

        self.assertEqual(offsets(out)['b.eps'], (0, 0))

    def test_should_shift_panel_whose_bounding_box_is_off_origin(self):
        panel = write_panel(self.dir / 'a.eps', 300, 200, llx=10, lly=20)
        out = self.dir / 'out.eps'

        stack_eps([panel], out)

        self.assertEqual(offsets(out)['a.eps'], (-10, -20))

    def test_should_include_each_panel_once(self):
        out = self.stack((300, 200), (400, 100))

        self.assertEqual([out.read_text().count(f'% panel {name}') for name in 'ab'], [1, 1])


if __name__ == '__main__':
    unittest.main()
