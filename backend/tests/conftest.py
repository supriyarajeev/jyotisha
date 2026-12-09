import os
import sys
from pathlib import Path

# The test suite makes far more calls per minute than one visitor would. The limiter has its own test.
os.environ.setdefault("JYOTISHA_RATE_LIMIT_PER_MIN", "100000")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
