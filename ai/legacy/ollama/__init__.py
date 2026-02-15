"""
Ollama Integration Module for Bashmaqawal ERP.
Provides local LLM inference using Llama 3.2 via Ollama.
"""

from .service import OllamaService
from .worker import OllamaWorker
from .queue import OllamaRequestQueue

__all__ = ['OllamaService', 'OllamaWorker', 'OllamaRequestQueue']
