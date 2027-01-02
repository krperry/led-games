from types import SimpleNamespace

from . import auto

# The self-tests of the games try these three.
nvda = jaws = sapi5 = SimpleNamespace(output_class=auto.Auto)
