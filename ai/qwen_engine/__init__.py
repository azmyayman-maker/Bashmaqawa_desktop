"""
Qwen 2.5-Coder Engine for Bashmaqawal ERP.
State-of-the-art AI with intelligent database querying capabilities.
"""

from .connector import QwenConnector, QwenConfig
from .config import load_qwen_config

__all__ = [
    'QwenConnector',
    'QwenConfig',
    'load_qwen_config',
]

__version__ = '1.0.0'
