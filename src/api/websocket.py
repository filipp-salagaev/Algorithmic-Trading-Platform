import json
import asyncio
from typing import Dict, List, Set
from datetime import datetime
import logging

from fastapi import WebSocket, WebSocketDisconnect, APIRouter
from fastapi.websockets import WebSocketState

from ..core.data_manager import DataManager
from ..quant.ml_models import XGBoostPredictor  # or your ML model