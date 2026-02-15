"""
OllamaService - Core HTTP client for Ollama API.
Handles communication with local Ollama server for Llama 3.2 inference.
"""
import json
import urllib.request
import urllib.error
from typing import Optional, Dict, List, Generator, Callable
from dataclasses import dataclass


@dataclass
class OllamaConfig:
    """Configuration for Ollama connection."""
    host: str = "localhost"
    port: int = 11434
    model: str = "llama3.2"
    timeout: int = 120
    context_length: int = 4096
    
    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"


class OllamaService:
    """
    HTTP client for Ollama REST API.
    
    Supports:
    - Health checks and model availability
    - Text generation (sync and streaming)
    - Multi-turn chat conversations
    - Context management for conversation history
    """
    
    def __init__(self, config: Optional[OllamaConfig] = None):
        """
        Initialize OllamaService.
        
        Args:
            config: OllamaConfig instance (uses defaults if None)
        """
        self.config = config or OllamaConfig()
        self._conversation_context: List[int] = []  # Token context for Llama
        
    @classmethod
    def from_app_config(cls, app_config: dict) -> 'OllamaService':
        """Create OllamaService from application config.json."""
        ollama_cfg = app_config.get("ollama", {})
        config = OllamaConfig(
            host=ollama_cfg.get("host", "localhost"),
            port=ollama_cfg.get("port", 11434),
            model=ollama_cfg.get("model", "llama3.2"),
            timeout=ollama_cfg.get("timeout", 120),
            context_length=ollama_cfg.get("context_length", 4096)
        )
        return cls(config)
    
    def _make_request(self, endpoint: str, data: dict, 
                      timeout: Optional[int] = None) -> dict:
        """
        Make HTTP POST request to Ollama API.
        
        Args:
            endpoint: API endpoint (e.g., '/api/generate')
            data: JSON payload
            timeout: Request timeout in seconds
            
        Returns:
            Parsed JSON response
            
        Raises:
            ConnectionError: If server unreachable
            RuntimeError: For API errors
        """
        url = f"{self.config.base_url}{endpoint}"
        timeout = timeout or self.config.timeout
        
        try:
            request = urllib.request.Request(
                url,
                data=json.dumps(data).encode('utf-8'),
                headers={'Content-Type': 'application/json'},
                method='POST'
            )
            
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode('utf-8'))
                
        except urllib.error.URLError as e:
            raise ConnectionError(f"Cannot reach Ollama server: {e}")
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"Ollama API error: {e.code} - {e.read().decode()}")
        except json.JSONDecodeError as e:
            raise RuntimeError(f"Invalid JSON response: {e}")
    
    def _make_streaming_request(self, endpoint: str, data: dict,
                                 callback: Callable[[str], None],
                                 timeout: Optional[int] = None) -> str:
        """
        Make streaming HTTP POST request to Ollama API.
        
        Args:
            endpoint: API endpoint
            data: JSON payload (stream=True will be added)
            callback: Called with each response chunk
            timeout: Request timeout in seconds
            
        Returns:
            Complete concatenated response
        """
        url = f"{self.config.base_url}{endpoint}"
        timeout = timeout or self.config.timeout
        data['stream'] = True
        
        full_response = []
        
        try:
            request = urllib.request.Request(
                url,
                data=json.dumps(data).encode('utf-8'),
                headers={'Content-Type': 'application/json'},
                method='POST'
            )
            
            with urllib.request.urlopen(request, timeout=timeout) as response:
                for line in response:
                    if line:
                        chunk = json.loads(line.decode('utf-8'))
                        text = chunk.get('response', '')
                        if text:
                            full_response.append(text)
                            callback(text)
                        
                        # Store context for conversation continuity
                        if chunk.get('done') and 'context' in chunk:
                            self._conversation_context = chunk['context']
                            
        except Exception as e:
            raise RuntimeError(f"Streaming error: {e}")
        
        return ''.join(full_response)
    
    # ==================== Health & Status ====================
    
    def is_available(self) -> bool:
        """
        Check if Ollama server is running and reachable.
        
        Returns:
            True if server responds, False otherwise
        """
        try:
            url = f"{self.config.base_url}/api/tags"
            request = urllib.request.Request(url, method='GET')
            with urllib.request.urlopen(request, timeout=5) as response:
                return response.status == 200
        except:
            return False
    
    def is_model_loaded(self, model: Optional[str] = None) -> bool:
        """
        Check if specified model is available in Ollama.
        
        Args:
            model: Model name (uses config default if None)
            
        Returns:
            True if model is pulled and available
        """
        model = model or self.config.model
        try:
            url = f"{self.config.base_url}/api/tags"
            request = urllib.request.Request(url, method='GET')
            with urllib.request.urlopen(request, timeout=5) as response:
                data = json.loads(response.read().decode('utf-8'))
                models = [m['name'].split(':')[0] for m in data.get('models', [])]
                return model in models
        except:
            return False
    
    def get_model_info(self, model: Optional[str] = None) -> Optional[dict]:
        """
        Get detailed information about a model.
        
        Args:
            model: Model name (uses config default if None)
            
        Returns:
            Model info dict or None if not found
        """
        model = model or self.config.model
        try:
            url = f"{self.config.base_url}/api/show"
            data = {"name": model}
            request = urllib.request.Request(
                url,
                data=json.dumps(data).encode('utf-8'),
                headers={'Content-Type': 'application/json'},
                method='POST'
            )
            with urllib.request.urlopen(request, timeout=10) as response:
                return json.loads(response.read().decode('utf-8'))
        except:
            return None
    
    # ==================== Text Generation ====================
    
    def generate(self, prompt: str, 
                 model: Optional[str] = None,
                 system: Optional[str] = None,
                 use_context: bool = True,
                 temperature: float = 0.7,
                 max_tokens: Optional[int] = None) -> Dict:
        """
        Generate text completion synchronously.
        
        Args:
            prompt: User prompt/question
            model: Model name (uses config default if None)
            system: System prompt for behavior guidance
            use_context: Use conversation context for continuity
            temperature: Creativity (0.0-1.0)
            max_tokens: Max tokens to generate
            
        Returns:
            Dict with 'response', 'context', 'done', 'total_duration'
        """
        model = model or self.config.model
        
        data = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
            }
        }
        
        if system:
            data["system"] = system
            
        if use_context and self._conversation_context:
            data["context"] = self._conversation_context
            
        if max_tokens:
            data["options"]["num_predict"] = max_tokens
        
        result = self._make_request("/api/generate", data)
        
        # Store context for next request
        if 'context' in result:
            self._conversation_context = result['context']
            
        return result
    
    def generate_streaming(self, prompt: str,
                           callback: Callable[[str], None],
                           model: Optional[str] = None,
                           system: Optional[str] = None,
                           temperature: float = 0.7) -> str:
        """
        Generate text with streaming output.
        
        Args:
            prompt: User prompt
            callback: Called with each text chunk as it arrives
            model: Model name (uses config default if None)
            system: System prompt
            temperature: Creativity (0.0-1.0)
            
        Returns:
            Complete response text
        """
        model = model or self.config.model
        
        data = {
            "model": model,
            "prompt": prompt,
            "options": {
                "temperature": temperature,
            }
        }
        
        if system:
            data["system"] = system
            
        if self._conversation_context:
            data["context"] = self._conversation_context
        
        return self._make_streaming_request("/api/generate", data, callback)
    
    # ==================== Chat Interface ====================
    
    def chat(self, messages: List[Dict[str, str]],
             model: Optional[str] = None,
             system: Optional[str] = None,
             temperature: float = 0.7) -> Dict:
        """
        Multi-turn chat conversation.
        
        Args:
            messages: List of {'role': 'user'|'assistant', 'content': '...'}
            model: Model name (uses config default if None)
            system: System prompt
            temperature: Creativity (0.0-1.0)
            
        Returns:
            Dict with 'message', 'done', etc.
        """
        model = model or self.config.model
        
        data = {
            "model": model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
            }
        }
        
        if system:
            # Prepend system message
            data["messages"] = [{"role": "system", "content": system}] + messages
        
        return self._make_request("/api/chat", data)
    
    # ==================== Context Management ====================
    
    def clear_context(self):
        """Clear conversation context to start fresh."""
        self._conversation_context = []
    
    def get_context_size(self) -> int:
        """Get current context token count."""
        return len(self._conversation_context)
    
    def has_context(self) -> bool:
        """Check if there's active conversation context."""
        return len(self._conversation_context) > 0


# ==================== Singleton Pattern for DI ====================

_service_instance: Optional[OllamaService] = None


def get_ollama_service(config: Optional[dict] = None) -> OllamaService:
    """
    Get or create global OllamaService instance.
    
    Args:
        config: App config dict (only used on first call)
        
    Returns:
        OllamaService singleton instance
    """
    global _service_instance
    
    if _service_instance is None:
        if config:
            _service_instance = OllamaService.from_app_config(config)
        else:
            _service_instance = OllamaService()
    
    return _service_instance


def reset_ollama_service():
    """Reset the singleton (for testing)."""
    global _service_instance
    _service_instance = None
