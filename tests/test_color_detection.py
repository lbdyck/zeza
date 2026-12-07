import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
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

    def test_listing_omits_ansi_on_3270_tty(self):
        output = io.StringIO()
        original_colors = zeza.COLORS.copy()
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, 'entry').touch()
            with patch.dict(os.environ, {'TERM': '3270'}, clear=True):
                with patch.object(sys, 'argv', ['zeza', '-al', directory]):
                    with patch.dict(zeza.COLORS, original_colors):
                        with redirect_stdout(output):
                            with patch.object(sys.stdout, 'isatty', return_value=True):
                                zeza.main()

        self.assertIn('Permissions', output.getvalue())
        self.assertNotIn('\033[', output.getvalue())


if __name__ == '__main__':
    unittest.main()
