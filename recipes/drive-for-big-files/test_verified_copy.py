import os, shutil, stat, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verified_copy as vc

HAVE = shutil.which("rclone") is not None


@unittest.skipUnless(HAVE, "rclone not installed")
class RealRclone(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.src = os.path.join(self.d, "src"); self.dst = os.path.join(self.d, "dst")
        os.makedirs(os.path.join(self.src, "sub")); os.makedirs(self.dst)
        for n, data in (("a.mp4", b"\0" * 5000), ("sub/b.bin", b"xyz" * 100), ("notes.md", b"hi")):
            with open(os.path.join(self.src, n), "wb") as f:
                f.write(data)
        os.environ.pop("RCLONE", None)

    def test_copy_verify_keeps_source_by_default(self):
        self.assertEqual(vc.main([self.src, self.dst]), 0)
        self.assertTrue(os.path.exists(os.path.join(self.dst, "sub", "b.bin")))
        self.assertTrue(os.path.exists(os.path.join(self.src, "a.mp4")))

    def test_delete_source_only_after_pass(self):
        self.assertEqual(vc.main([self.src, self.dst, "--delete-source", "--download"]), 0)
        self.assertEqual(vc.local_files(self.src), [])
        self.assertEqual(len(vc.local_files(self.dst)), 3)

    def test_corrupt_copy_is_caught_and_source_survives(self):
        # a fake rclone that copies, then damages one byte, then runs the real check
        real = shutil.which("rclone")
        fake = os.path.join(self.d, "rclone")
        with open(fake, "w") as f:
            f.write('#!/bin/sh\n%s "$@"; rc=$?\nif [ "$1" = copy ]; then printf X | dd of="$3/a.mp4" bs=1 seek=7 conv=notrunc 2>/dev/null; fi\nexit $rc\n' % real)
        os.chmod(fake, 0o755)
        os.environ["RCLONE"] = fake
        self.assertEqual(vc.main([self.src, self.dst, "--delete-source"]), 1)
        self.assertEqual(len(vc.local_files(self.src)), 3)  # nothing deleted

    def test_failed_copy_returns_1(self):
        fake = os.path.join(self.d, "rclone")
        with open(fake, "w") as f:
            f.write("#!/bin/sh\necho boom >&2; exit 1\n")
        os.chmod(fake, 0o755)
        os.environ["RCLONE"] = fake
        self.assertEqual(vc.main([self.src, self.dst, "--delete-source"]), 1)
        self.assertEqual(len(vc.local_files(self.src)), 3)

    def test_big_text_refused(self):
        with open(os.path.join(self.src, "dump.json"), "wb") as f:
            f.write(b"x" * (2 * 1024 * 1024))
        self.assertEqual(vc.main([self.src, self.dst, "--max-text-mb", "1"]), 2)
        self.assertEqual(vc.local_files(self.dst), [])
        self.assertEqual(vc.main([self.src, self.dst, "--max-text-mb", "1", "--allow-big-text"]), 0)

    def test_bad_input(self):
        self.assertEqual(vc.main([os.path.join(self.d, "nope"), self.dst]), 2)
        self.assertEqual(vc.main([self.src, "no-colon-and-missing"]), 2)


if __name__ == "__main__":
    unittest.main()
