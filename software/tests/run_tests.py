#!/usr/bin/env python3
"""Run every test_* function in the test_*.py files here and say what failed. Needs nothing installed.
    python3 software/tests/run_tests.py [part of a test's name]"""
import os
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_dino

want = sys.argv[1] if len(sys.argv) > 1 else ""
modules = [test_dino] + [__import__(f[:-3]) for f in sorted(os.listdir(os.path.dirname(os.path.abspath(__file__))))
                         if f.startswith("test_") and f.endswith(".py") and f != "test_dino.py"]
tests = [(n, f) for m in modules for n, f in sorted(vars(m).items())
         if n.startswith("test_") and callable(f) and getattr(f, "__module__", m.__name__) in (m.__name__, "test_dino") and (want in n or want in m.__name__)]
seen = set()
tests = [(n, f) for n, f in tests if not (f in seen or seen.add(f))]
failed = 0
for name, fn in tests:
    began = time.time()
    try:
        fn()
        print("ok    %-52s %5.1f s" % (name, time.time() - began))
    except Exception:
        failed += 1
        print("FAIL  %s" % name)
        traceback.print_exc()
print("%d tests, %d failed" % (len(tests), failed))
sys.exit(1 if failed else 0)
