"""Download one period of the crashes dataset from the NYC Open Data (Socrata) API."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import sys
import time
