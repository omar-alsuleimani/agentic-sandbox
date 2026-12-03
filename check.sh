#!/bin/sh
# Every check a change has to pass.
set -e
python3 -m compileall -q stockroom tests
python3 -m unittest discover -s tests -q
