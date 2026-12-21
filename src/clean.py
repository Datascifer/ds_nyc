"""Load the raw CSV, check it against the expected schema, fix types, derive fields, write Parquet."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
