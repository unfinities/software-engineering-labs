"""Run and replay deterministic business-rule mutations with a native C++ compiler."""

import argparse
from pathlib import Path
import random
import re
import subprocess

LAB = Path(__file__).resolve().parents[1]
SEED = 42
MUTATIONS = 50_000
ALPHABET = b"0123456789. -/+abc"
MESSAGE = "B01 loyalty threshold mismatch"


def corpus():
    seeds = [b"00", b"0.01", b"99999.99", b"1.2", b"1970-01-01", b"2024-02-29", b"2100-12-31"]
    generated = list(seeds)
    rng = random.Random(SEED)
    for _ in range(MUTATIONS):
        trial = bytearray(rng.choice(seeds))
        index = rng.randrange(len(trial))
        character = rng.choice(ALPHABET)
        operation = rng.randrange(3)
        if operation == 0:
            trial[index] = character
        elif operation == 1:
            trial.insert(index, character)
        else:
            del trial[index]
        generated.append(bytes(trial))
    return generated


def run(executable, inputs):
    return subprocess.run(
        [executable], input=b"\n".join(inputs) + b"\n",
        capture_output=True, timeout=60,
    )


def failure(result):
    diagnostic = result.stderr.decode("utf-8", errors="replace")
    match = re.search(rf"case=(\d+) {MESSAGE}", diagnostic)
    if not result.returncode or not match:
        raise RuntimeError(f"Expected B01 assertion crash, got {result.returncode}: {diagnostic}")
    return int(match[1])


def require_pass(result, count):
    result.check_returncode()
    expected = f"PASS {count} inputs"
    actual = result.stdout.decode("utf-8").strip()
    if actual != expected:
        raise RuntimeError(f"Expected {expected!r}, got {actual!r}")
    return actual


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, required=True, help="GCC or Clang C++ executable")
    parser.add_argument("--work", type=Path, required=True, help="New output directory")
    args = parser.parse_args()
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=False)
    compiler = args.compiler.resolve()

    def build(name, sources, flags=()):
        target = work / f"{name}.exe"
        subprocess.run([
            compiler, "-std=c++20", "-O2", "-Iproject/include", *flags,
            "test/fuzz_stdin.cpp", *sources, "-o", target,
        ], cwd=LAB, check=True, timeout=120)
        return target

    inputs = corpus()
    production = build("parsers", ["project/src/validation.cpp", "test/fuzz_validation.cpp"])
    before = build("business-before", ["test/fuzz_injected.cpp"], ["-DBROKEN"])
    after = build("business-after", ["test/fuzz_injected.cpp"])

    print(f"PRNG seed {SEED}, {len(inputs) - MUTATIONS} starting inputs, {MUTATIONS} mutations")
    print("Production price and date parsers:", require_pass(run(production, inputs), len(inputs)))
    result = run(before, inputs)
    index = failure(result)
    reproducer = inputs[index]
    (work / "loyalty-counterexample.txt").write_bytes(reproducer)
    print(f"Before repair: process exit {result.returncode}, input #{index + 1}, "
          f"ASCII {reproducer.decode('ascii')!r}, {MESSAGE}")

    replay = run(before, [reproducer])
    if failure(replay) != 0:
        raise RuntimeError("The saved sample did not reproduce the same assertion in isolation")
    print(f"Before repair replay: process exit {replay.returncode}, {MESSAGE}")
    print("After repair replay:", require_pass(run(after, [reproducer]), 1))
    print("After repair full corpus:", require_pass(run(after, inputs), len(inputs)))


if __name__ == "__main__":
    main()
