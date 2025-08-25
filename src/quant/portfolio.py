from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import logging

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import norm

from .backtester import Backtester, BacktestResults
from .strategies import BaseStrategy
from ..core.data_manager import DataManager