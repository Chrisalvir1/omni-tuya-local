"""Compatibility adapter. The native implementation is provided by meteorjson."""
import sys

import meteorjson

sys.modules[__name__] = meteorjson
