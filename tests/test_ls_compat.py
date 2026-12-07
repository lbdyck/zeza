import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import zeza


class LsCompatibilityTests(unittest.TestCase):
    def run_zeza(self, *args):
        output = io.StringIO()
        with patch.object(sys, 'argv', ['zeza', '--color=never', *map(str, args)]):
            with redirect_stdout(output):
                zeza.main()
        return output.getvalue()

    def test_short_option_mappings_are_documented(self):
        help_output = io.StringIO()
        with patch.object(sys, 'argv', ['zeza', '--help']):
            with redirect_stderr(io.StringIO()), redirect_stdout(help_output):
                with self.assertRaises(SystemExit) as exc:
                    zeza.main()

        self.assertEqual(exc.exception.code, 0)
        help_text = help_output.getvalue()
        self.assertIn('-i, --inode', help_text)
        self.assertIn('-R, --recursive', help_text)
        self.assertIn('-T, --tags', help_text)
        self.assertIn('--tabsize COLS', help_text)
        self.assertIn('-L, --dereference', help_text)

    def test_t_displays_zos_tag_column(self):
        with tempfile.TemporaryDirectory() as directory:
            output = self.run_zeza('-T', '--oneline', directory)

        self.assertIn('Tag Info', output)

    def test_all_and_almost_all_dot_entries(self):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, 'visible').touch()
            Path(directory, '.hidden').touch()

            normal = self.run_zeza('--oneline', directory).splitlines()[1:]
            almost_all = self.run_zeza('-A', '--oneline', directory).splitlines()[1:]
            all_entries = self.run_zeza('-a', '--oneline', directory).splitlines()[1:]

        self.assertEqual(normal, ['visible'])
        self.assertEqual(set(almost_all), {'visible', '.hidden'})
        self.assertEqual(set(all_entries), {'.', '..', 'visible', '.hidden'})

    def test_recursive_listing_includes_nested_directories(self):
        with tempfile.TemporaryDirectory() as directory:
            child = Path(directory, 'child')
            child.mkdir()
            Path(directory, 'root.txt').touch()
            Path(child, 'nested.txt').touch()

            output = self.run_zeza('-R', '--oneline', directory)

        self.assertIn(f'{directory}:', output)
        self.assertIn(f'{child}:', output)
        self.assertIn('root.txt', output)
        self.assertIn('nested.txt', output)

    def test_extension_and_natural_version_sorting(self):
        with tempfile.TemporaryDirectory() as directory:
            for name in ('file10.txt', 'file2.txt', 'z.py', 'a.txt'):
                Path(directory, name).touch()

            by_extension = self.run_zeza('-1', '-X', directory).splitlines()
            by_version = self.run_zeza('-1', '--version-sort', directory).splitlines()

        self.assertLess(by_extension.index('z.py'), by_extension.index('a.txt'))
        self.assertLess(by_version.index('file2.txt'), by_version.index('file10.txt'))

    def test_default_preserves_filesystem_order_and_name_sort_is_explicit(self):
        with tempfile.TemporaryDirectory() as directory:
            names = ['z-last', 'a-first']
            for name in names:
                Path(directory, name).touch()
            with patch.object(zeza.os, 'listdir', return_value=names):
                unsorted = self.run_zeza('--oneline', directory).splitlines()[1:]
            with patch.object(zeza.os, 'listdir', return_value=names):
                sorted_by_name = self.run_zeza('--sort=name', '--oneline', directory).splitlines()[1:]

        self.assertEqual(unsorted, names)
        self.assertEqual(sorted_by_name, ['a-first', 'z-last'])

    def test_file_type_indicators_and_directory_slash(self):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, 'child').mkdir()
            Path(directory, 'plain').touch()

            classified = self.run_zeza('-F', '--oneline', directory).splitlines()
            slash_only = self.run_zeza('-p', '--oneline', directory).splitlines()

        self.assertIn('child/', classified)
        self.assertIn('plain', classified)
        self.assertIn('child/', slash_only)
        self.assertIn('plain', slash_only)

    def test_tabsize_expands_tabs_in_names(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, 'file')
            path.touch()
            args = SimpleNamespace(
                icons=False, inode=False, git=False, tags=False, extattr=False,
                dsn=False, long=False, octal=False, numeric=False, access=False,
                ctime=False, blocks=False, tree=False, oneline=False,
                tabsize=4, classify=False, slash_dirs=False
            )
            st = os.stat(path)

            rendered, _ = zeza.format_entry(
                'a\tb', st, str(path), 'a\tb', {}, {}, {}, {}, args
            )

        self.assertIn('a   b', rendered)

    def test_dereference_options_control_symlink_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory, 'target')
            link = Path(directory, 'link')
            target.touch()
            try:
                os.symlink(target, link)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"symbolic links are unavailable: {exc}")

            no_follow = self.run_zeza('-P', '-F', '--oneline', directory)
            follow_all = self.run_zeza('-L', '-F', '--oneline', directory)

        self.assertIn('link@', no_follow)
        self.assertIn('link\n', follow_all)
        self.assertNotIn('link@', follow_all)


if __name__ == '__main__':
    unittest.main()
