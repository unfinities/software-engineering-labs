"""Capture project-level Cppcheck and isolated business-rule verification evidence."""

import argparse
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

LAB = Path(__file__).resolve().parents[1]


def run(command):
    return subprocess.run(
        list(map(str, command)), cwd=LAB, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=180,
    )


def cppcheck(tool, flags, report):
    result = run([
        tool, "--enable=warning,style,performance,portability", "--inconclusive",
        "--std=c++20", "--platform=win64", "--xml", "--xml-version=2", *flags,
    ])
    result.check_returncode()
    ET.fromstring(result.stderr)
    report.write_text(result.stderr, encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cppcheck", required=True, type=Path)
    parser.add_argument("--esbmc", required=True, type=Path)
    args = parser.parse_args()
    cpp = args.cppcheck.resolve()
    esbmc = args.esbmc.resolve()
    cpp_dir = LAB / "analyze" / "CppCheck"
    formal_dir = LAB / "analyze" / "ESBMC"
    harness = "analyze/injected/verify.c"

    cppcheck(
        cpp, ["-Iproject/include", "--suppress=missingIncludeSystem", "project/src"],
        cpp_dir / "project.xml",
    )
    for mode, defines in (("before", ["-DBROKEN"]), ("after", [])):
        cppcheck(cpp, ["-DCASE=1", *defines, harness], cpp_dir / f"injected-{mode}.xml")
        for case in range(1, 4):
            filename = f"case-{case}-{mode}"
            flags = [f"-DCASE={case}", *defines, harness]
            result = run([esbmc, *flags])
            report = (result.stdout + result.stderr).replace(str(LAB), ".").replace(LAB.as_posix(), ".")
            (formal_dir / f"{filename}.txt").write_text(report, encoding="utf-8", newline="\n")
            expected_code = 1 if defines else 0
            expected_summary = "VERIFICATION FAILED" if defines else "VERIFICATION SUCCESSFUL"
            if result.returncode != expected_code or expected_summary not in report:
                raise RuntimeError(f"Unexpected ESBMC result for {filename}; inspect its report.")
    print("Cppcheck scans complete. ESBMC found 3 counterexamples and proved the 3 repaired properties.")


if __name__ == "__main__":
    main()
