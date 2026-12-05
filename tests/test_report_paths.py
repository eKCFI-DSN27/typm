import os
from pathlib import Path
import subprocess
import tempfile
import unittest


class ReportPathsTest(unittest.TestCase):
    def test_out_of_tree_caller_and_target(self):
        analyzer = Path(__file__).resolve().parents[1] / "build/lib/kanalyzer"
        clang = Path(os.environ["EKCFI_WORKDIR"]) / "kcfi-ebpf/llvm-project/build/bin/clang"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            source = root / "callback.c"
            source.write_text("int kept(int x) { return x; }\n"
                              "int (*operation)(int) = kept;\n"
                              "int invoke(int x) { return operation(x); }\n")
            build = root / "build"
            build.mkdir()
            for cwd in (root, build):
                with self.subTest(cwd=cwd):
                    bc = build / "callback.bc"
                    subprocess.run([clang, "-g", "-O0", "-Xclang", "-no-opaque-pointers",
                                    "-emit-llvm", "-c", source, "-o", bc], cwd=cwd, check=True)
                    result = subprocess.run([analyzer, bc], capture_output=True, text=True, check=True)
                    final = result.stderr.split("Mapping declaration functions to actual ones...\n", 1)[1]
                    self.assertIn(f"[CALLER] {source} +3 ", final)
                    self.assertIn(f"[TARGET] {source} +1 kept\n", final)


if __name__ == "__main__":
    unittest.main()
