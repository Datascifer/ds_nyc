"""Street network: streets are nodes, intersections with crashes are edges."""
from __future__ import annotations

import re

import networkx as nx
import numpy as np
import pandas as pd

from . import config as C
