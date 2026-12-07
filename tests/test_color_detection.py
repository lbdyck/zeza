import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import zeza


class TerminalColorDetectionTests(unittest.TestCase):
    def test_auto_color_supports_3270_family_terminal_names(self):
        for term in ('3270', 'ibm3278-2', 'IBM-3279'):
            with self.subTest(term=term), patch.dict(os.environ, {'TERM': term}):
                self.assertFalse(zeza.terminal_supports_ansi_colors())

    def test_auto_color_disables_dumb_terminal(self):
        with patch.dict(os.environ, {'TERM': 'dumb'}):
            self.assertFalse(zeza.terminal_supports_ansi_colors())

    def test_auto_color_keeps_ansi_for_other_terminals(self):
        for term in ('xterm-256color', ''):
            with self.subTest(term=term), patch.dict(os.environ, {'TERM': term}):
                self.assertTrue(zeza.terminal_supports_ansi_colors())

    def test_local_zos_without_ssh_disables_auto_color_even_if_term_is_xterm(self):
        with patch.dict(os.environ, {'TERM': 'xterm'}, clear=True):
            with patch.object(sys, 'platform', 'zos'):
                self.assertFalse(zeza.terminal_supports_ansi_colors())

    def test_ssh_zos_terminal_keeps_auto_color(self):
        with patch.dict(os.environ, {
                'TERM': 'xterm', 'SSH_TTY': '/dev/pts/0'}, clear=True):
            with patch.object(sys, 'platform', 'zos'):
                self.assertTrue(zeza.terminal_supports_ansi_colors())

    def test_tui_is_rejected_on_local_zos_terminal(self):
        error = io.StringIO()
        with patch.dict(os.environ, {'TERM': 'xterm'}, clear=True):
            with patch.object(sys, 'platform', 'zos'):
                with patch.object(sys, 'argv', ['zeza', '--tui']):
                    with redirect_stderr(error):
                        with self.assertRaises(SystemExit) as exc:
                            zeza.main()

        self.assertEqual(exc.exception.code, 2)
        self.assertIn('--tui is not supported on 3270/line-mode terminals',
                      error.getvalue())

    def test_listing_omits_ansi_on_local_zos_tty_reported_as_xterm(self):
        output = io.StringIO()
        original_colors = zeza.COLORS.copy()
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, 'entry').touch()
            with patch.dict(os.environ, {'TERM': 'xterm'}, clear=True):
                with patch.object(sys, 'argv', ['zeza', '-al', directory]):
                    with patch.dict(zeza.COLORS, original_colors):
                        with patch.object(sys, 'platform', 'zos'):
                            with redirect_stdout(output):
                                with patch.object(sys.stdout, 'isatty', return_value=True):
                                    zeza.main()

        self.assertIn('Permissions', output.getvalue())
        self.assertNotIn('\033[', output.getvalue())


if __name__ == '__main__':
    unittest.main()
