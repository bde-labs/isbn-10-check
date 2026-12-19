import io
import os
import stat
import sys
import unittest
from unittest import mock

from isbn_10_check import cli


class CliTests(unittest.TestCase):
    def invoke(self, args, data=None):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(sys, "argv", ["program"] + args), \
             mock.patch.object(sys, "stdout", out), mock.patch.object(sys, "stderr", err):
            if data is None:
                result = cli.main()
            else:
                with mock.patch.object(cli.os, "lstat", return_value=mock.Mock(st_mode=stat.S_IFREG)), \
                     mock.patch.object(cli.os, "open", return_value=42), \
                     mock.patch.object(cli.os, "read", return_value=data) as read, \
                     mock.patch.object(cli.os, "close"):
                    result = cli.main()
                    read.assert_called_once_with(42, 65)
        return result, out.getvalue(), err.getvalue()

    def usage(self, args):
        with mock.patch.object(cli.os, "lstat") as lookup:
            self.assertEqual(self.invoke(args), (2, "", "usage\n"))
            lookup.assert_not_called()

    def judge(self, data, line, code=1):
        self.assertEqual(self.invoke(["file"], data), (code, line + "\n", ""))

    def module(self, module):
        out_r, out_w = os.pipe()
        err_r, err_w = os.pipe()
        pid = os.fork()
        if pid == 0:
            os.close(out_r)
            os.close(err_r)
            os.dup2(out_w, 1)
            os.dup2(err_w, 2)
            os.close(out_w)
            os.close(err_w)
            os.execlp("python3", "python3", "-B", "-m", module)
            os._exit(127)
        os.close(out_w)
        os.close(err_w)
        out = os.read(out_r, 4096)
        err = os.read(err_r, 4096)
        os.close(out_r)
        os.close(err_r)
        _, status = os.waitpid(pid, 0)
        return os.waitstatus_to_exitcode(status), out, err

    def test_no_args_usage(self): self.usage([])
    def test_extra_arg_usage(self): self.usage(["a", "b"])
    def test_help_short(self): self.assertEqual(self.invoke(["-h"]), (0, "usage: isbn-10-check <path>\nchecks one saved ISBN-10\n", ""))
    def test_help_long(self): self.assertEqual(self.invoke(["--help"]), (0, "usage: isbn-10-check <path>\nchecks one saved ISBN-10\n", ""))
    def test_help_with_path_is_usage(self): self.usage(["-h", "path"])
    def test_unknown_option_usage(self): self.usage(["--version"])
    def test_dash_prefix_usage(self): self.usage(["-n"])
    def test_filename_dash_is_opened(self):
        with mock.patch.object(cli.os, "lstat", side_effect=OSError) as lookup:
            self.assertEqual(self.invoke(["-"]), (1, "error unreadable\n", ""))
            lookup.assert_called_once_with("-")
    def test_newline_argument_usage_is_one_line(self): self.usage(["-bad\nmarker"])
    def test_missing_unreadable(self):
        with mock.patch.object(cli.os, "lstat", side_effect=FileNotFoundError):
            self.assertEqual(self.invoke(["missing"]), (1, "error unreadable\n", ""))
    def test_directory_unreadable(self): self.assertEqual(self.invoke(["."]), (1, "error unreadable\n", ""))
    def test_permission_unreadable(self):
        with mock.patch.object(cli.os, "lstat", return_value=mock.Mock(st_mode=stat.S_IFREG)), mock.patch.object(cli.os, "open", side_effect=PermissionError):
            self.assertEqual(self.invoke(["file"]), (1, "error unreadable\n", ""))
    def test_read_oserror_unreadable(self):
        with mock.patch.object(cli.os, "lstat", return_value=mock.Mock(st_mode=stat.S_IFREG)), mock.patch.object(cli.os, "open", return_value=42), mock.patch.object(cli.os, "read", side_effect=OSError), mock.patch.object(cli.os, "close") as close:
            self.assertEqual(self.invoke(["file"]), (1, "error unreadable\n", ""))
            close.assert_called_once_with(42)
    def test_symlink_before_open(self):
        with mock.patch.object(cli.os, "lstat", return_value=mock.Mock(st_mode=stat.S_IFLNK)), mock.patch.object(cli.os, "open") as opened:
            self.assertEqual(self.invoke(["link"]), (1, "error symlink\n", ""))
            opened.assert_not_called()
    def test_too_large_65(self): self.judge(b"0843610727" + b"-" * 55, "error too-large")
    def test_too_large_wins_over_bad_char(self): self.judge(b"!" + b"-" * 64, "error too-large")
    def test_sixty_four_hyphen_tail_passes(self): self.judge(b"0843610727" + b"-" * 54, "isbn-10 0843610727", 0)
    def test_printed_example_hyphen(self): self.judge(b"0-8436-1072-7\n", "isbn-10 0843610727", 0)
    def test_printed_example_digits(self): self.judge(b"0843610727", "isbn-10 0843610727", 0)
    def test_printed_example_spaces(self): self.judge(b"0 8436 1072 7", "isbn-10 0843610727", 0)
    def test_double_hyphen_passes(self): self.judge(b"0--8436-1072-7", "isbn-10 0843610727", 0)
    def test_leading_and_trailing_separators_pass(self): self.judge(b"-0-8436-1072-7-", "isbn-10 0843610727", 0)
    def test_mixed_space_and_hyphen_pass(self): self.judge(b"0 8436-1072 7", "isbn-10 0843610727", 0)
    def test_bad_check_eight(self): self.judge(b"0-8436-1072-8", "error bad-check")
    def test_x_value_ten_passes(self): self.judge(b"0-8436-1062-X", "isbn-10 084361062X", 0)
    def test_lowercase_x_bad_char(self): self.judge(b"0-8436-1062-x", "error bad-char")
    def test_x_in_body_bad_char(self): self.judge(b"X843610727", "error bad-char")
    def test_single_x_bad_length(self): self.judge(b"X", "error bad-length")
    def test_single_lowercase_x_bad_char(self): self.judge(b"x", "error bad-char")
    def test_empty_bad_length(self): self.judge(b"", "error bad-length")
    def test_lone_lf_bad_length(self): self.judge(b"\n", "error bad-length")
    def test_crlf_bad_char(self): self.judge(b"0843610727\r\n", "error bad-char")
    def test_second_lf_bad_char(self): self.judge(b"0843610727\n\n", "error bad-char")
    def test_tab_bad_char(self): self.judge(b"0843610727\t", "error bad-char")
    def test_nbsp_bad_char(self): self.judge(b"0843610727\xc2\xa0", "error bad-char")
    def test_slash_bad_char(self): self.judge(b"0843610727/", "error bad-char")
    def test_en_dash_bad_char(self): self.judge(b"0843610727\xe2\x80\x93", "error bad-char")
    def test_fullwidth_digit_bad_char(self): self.judge(b"0843610727\xef\xbc\x90", "error bad-char")
    def test_isbn_prefix_bad_char(self): self.judge(b"ISBN 0-8436-1072-7", "error bad-char")
    def test_nine_digits_bad_length(self): self.judge(b"084361072", "error bad-length")
    def test_eleven_digits_bad_length(self): self.judge(b"08436107270", "error bad-length")
    def test_only_hyphens_bad_length(self): self.judge(b"----", "error bad-length")
    def test_only_spaces_bad_length(self): self.judge(b"   ", "error bad-length")
    def test_all_zero_passes(self): self.judge(b"0000000000", "isbn-10 0000000000", 0)
    def test_all_zero_with_x_bad_check(self): self.judge(b"000000000X", "error bad-check")
    def test_body_000000031_check_zero(self):
        self.judge(b"0000000310", "isbn-10 0000000310", 0)
        self.judge(b"0000000311", "error bad-check")
    def test_all_nines_check_nine(self):
        self.judge(b"9999999999", "isbn-10 9999999999", 0)
        self.judge(b"9999999990", "error bad-check")
    def test_x_required_but_zero_bad_check(self): self.judge(b"0843610620", "error bad-check")
    def test_marker_not_echoed(self):
        result = self.invoke(["file"], b"MARKER\n")
        self.assertEqual(result, (1, "error bad-char\n", ""))
        self.assertNotIn("MARKER", result[1])
    def test_clean_sample_bytes(self):
        with open("samples/clean.txt", "rb") as sample:
            self.assertEqual(sample.read(), b"0-8436-1072-7\n")
        self.assertEqual(self.invoke(["samples/clean.txt"]), (0, "isbn-10 0843610727\n", ""))
    def test_failing_sample_bytes(self):
        with open("samples/bad-check.txt", "rb") as sample:
            self.assertEqual(sample.read(), b"0-8436-1072-8\n")
        self.assertEqual(self.invoke(["samples/bad-check.txt"]), (1, "error bad-check\n", ""))
    def test_module_package(self): self.assertEqual(self.module("isbn_10_check"), (2, b"", b"usage\n"))
    def test_module_cli(self): self.assertEqual(self.module("isbn_10_check.cli"), (2, b"", b"usage\n"))
    def test_import_does_not_run(self):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(sys, "stdout", out), mock.patch.object(sys, "stderr", err), mock.patch.object(cli.os, "lstat") as lookup:
            saved = sys.modules.pop("isbn_10_check.cli")
            try:
                __import__("isbn_10_check.cli")
            finally:
                sys.modules["isbn_10_check.cli"] = saved
            lookup.assert_not_called()
        self.assertEqual((out.getvalue(), err.getvalue()), ("", ""))
