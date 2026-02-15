"""
Qwen Connector - OpenAI-compatible HTTP client for Qwen 2.5-Coder API.
Supports multiple providers: Together.xyz, HuggingFace, Local deployment, DashScope.
"""
import json
import urllib.request
import urllib.error
import time
from typing import Optional, Dict, List, Callable, Generator, Any
from dataclasses import asdict

from .config import QwenConfig


class QwenConnector:
    """
    HTTP client for Qwen 2.5-Coder API using OpenAI-compatible format.
    
    Supports:
    - Synchronous and streaming text generation
    - Multi-turn chat conversations
    - Health checks and availability verification
    - Automatic retry with exponential backoff
    - Error handling and recovery
    """
    
    def __init__(self, config: QwenConfig):
        """
        Initialize Qwen connector.
        
        Args:
            config: QwenConfig instance with API credentials and settings
        """
        self.config = config
        self._last_request_time = 0
        self._min_request_interval = 0.1  # Rate limiting
    
    def _make_request(
        self,
        endpoint: str,
        data: Dict[str, Any],
        timeout: Optional[int] = None,
        retry_count: int = 3
    ) -> Dict[str, Any]:
        """
        Make HTTP POST request to Qwen API with retry logic.
        
        Args:
            endpoint: API endpoint (e.g., '/chat/completions')
            data: JSON payload
            timeout: Request timeout in seconds
            retry_count: Number of retries on failure
            
        Returns:
            Parsed JSON response
            
        Raises:
            ConnectionError: If server unreachable after retries
            RuntimeError: For API errors
        """
        url = f"{self.config.base_url.rstrip('/')}{endpoint}"
        timeout = timeout or self.config.timeout
        
        # Rate limiting
        elapsed = time.time() - self._last_request_time
        if elapsed < self._min_request_interval:
            time.sleep(self._min_request_interval - elapsed)
        
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.config.api_key}'
        }
        
        for attempt in range(retry_count):
            try:
                request = urllib.request.Request(
                    url,
                    data=json.dumps(data).encode('utf-8'),
                    headers=headers,
                    method='POST'
                )
                
                with urllib.request.urlopen(request, timeout=timeout) as response:
                    self._last_request_time = time.time()
                    return json.loads(response.read().decode('utf-8'))
                
            except urllib.error.HTTPError as e:
                error_body = e.read().decode('utf-8', errors='ignore')
                
                # Handle rate limiting (429)
                if e.code == 429 and attempt < retry_count - 1:
                    wait_time = 2 ** attempt  # Exponential backoff
                    print(f"[QwenConnector] Rate limited, retrying in {wait_time}s...")
                    time.sleep(wait_time)
                    continue
                
                # Handle authentication errors
                if e.code == 401:
                    raise RuntimeError(f"Authentication failed. Check your QWEN_API_KEY. Error: {error_body}")
                
                # Other HTTP errors
                raise RuntimeError(f"Qwen API error {e.code}: {error_body}")
                
            except urllib.error.URLError as e:
                if attempt < retry_count - 1:
                    wait_time = 2 ** attempt
                    print(f"[QwenConnector] Connection error, retrying in {wait_time}s...")
                    time.sleep(wait_time)
                    continue
                raise ConnectionError(f"Cannot reach Qwen server at {url}: {e}")
                
            except json.JSONDecodeError as e:
                raise RuntimeError(f"Invalid JSON response from Qwen API: {e}")
        
        raise ConnectionError(f"Failed after {retry_count} retries")
    
    def _make_streaming_request(
        self,
        endpoint: str,
        data: Dict[str, Any],
        callback: Callable[[str], None],
        timeout: Optional[int] = None
    ) -> str:
        """
        Make streaming HTTP POST request to Qwen API.
        
        Args:
            endpoint: API endpoint
            data: JSON payload (stream=True will be added)
            callback: Called with each text chunk as it arrives
            timeout: Request timeout in seconds
            
        Returns:
            Complete concatenated response
        """
        url = f"{self.config.base_url.rstrip('/')}{endpoint}"
        timeout = timeout or self.config.timeout
        data['stream'] = True
        
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.config.api_key}'
        }
        
        full_response = []
        
        try:
            request = urllib.request.Request(
                url,
                data=json.dumps(data).encode('utf-8'),
                headers=headers,
                method='POST'
            )
            
            with urllib.request.urlopen(request, timeout=timeout) as response:
                for line in response:
                    line = line.decode('utf-8').strip()
                    
                    # Skip empty lines or comments
                    if not line or line.startswith(':'):
                        continue
                    
                    # Parse SSE format: "data: {...}"
                    if line.startswith('data: '):
                        line = line[6:]  # Remove "data: " prefix
                    
                    # Check for stream end
                    if line == '[DONE]':
                        break
                    
                    try:
                        chunk = json.loads(line)
                        
                        # Extract content from OpenAI-compatible format
                        choices = chunk.get('choices', [])
                        if choices:
                            delta = choices[0].get('delta', {})
                            content = delta.get('content', '')
                            
                            if content:
                                full_response.append(content)
                                callback(content)
                    
                    except json.JSONDecodeError:
                        continue  # Skip malformed chunks
            
            self._last_request_time = time.time()
            
        except Exception as e:
            raise RuntimeError(f"Streaming error: {e}")
        
        return ''.join(full_response)
    
    # ==================== Health & Status ====================
    
    def is_available(self) -> bool:
        """
        Check if Qwen API is available and reachable.
        
        Returns:
            True if API responds, False otherwise
        """
        try:
            # Try a minimal request
            response = self.generate(
                prompt="test",
                max_tokens=1,
                temperature=0
            )
            return 'choices' in response or 'response' in response
        except:
            return False
    
    def get_model_info(self) -> Optional[Dict[str, Any]]:
        """
        Get information about the configured model.
        
        Returns:
            Model info dict or None if unavailable
        """
        try:
            # Try to get models list (if provider supports it)
            url = f"{self.config.base_url.rstrip('/')}/models"
            headers = {'Authorization': f'Bearer {self.config.api_key}'}
            
            request = urllib.request.Request(url, headers=headers, method='GET')
            with urllib.request.urlopen(request, timeout=10) as response:
                data = json.loads(response.read().decode('utf-8'))
                
                # Find our model in the list
                models = data.get('data', [])
                for model in models:
                    if model.get('id') == self.config.model:
                        return model
                
                return {'model': self.config.model, 'available': True}
        except:
            # If models endpoint not available, assume model is ready
            return {'model': self.config.model, 'provider': self.config.provider}
    
    # ==================== Text Generation ====================
    
    def generate(
        self,
        prompt: str,
        system: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Generate text completion synchronously.
        
        Args:
            prompt: User prompt/question
            system: System prompt for behavior guidance
            temperature: Creativity (0.0-2.0), uses config default if None
            max_tokens: Max tokens to generate, uses config default if None
            **kwargs: Additional parameters (top_p, frequency_penalty, etc.)
            
        Returns:
            Dict with 'choices', 'usage', and other OpenAI-compatible fields
        """
        messages = []
        
        if system:
            messages.append({'role': 'system', 'content': system})
        
        messages.append({'role': 'user', 'content': prompt})
        
        return self.chat(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        )
    
    def generate_streaming(
        self,
        prompt: str,
        callback: Callable[[str], None],
        system: Optional[str] = None,
        temperature: Optional[float] = None,
        **kwargs
    ) -> str:
        """
        Generate text with streaming output.
        
        Args:
            prompt: User prompt
            callback: Called with each text chunk as it arrives
            system: System prompt
            temperature: Creativity (0.0-2.0)
            **kwargs: Additional parameters
            
        Returns:
            Complete response text
        """
        messages = []
        
        if system:
            messages.append({'role': 'system', 'content': system})
        
        messages.append({'role': 'user', 'content': prompt})
        
        return self.chat_streaming(
            messages=messages,
            callback=callback,
            temperature=temperature,
            **kwargs
        )
    
    # ==================== Chat Interface ====================
    
    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Multi-turn chat conversation (synchronous).
        
        Args:
            messages: List of {'role': 'system'|'user'|'assistant', 'content': '...'}
            temperature: Creativity (0.0-2.0)
            max_tokens: Max tokens to generate
            **kwargs: Additional parameters
            
        Returns:
            OpenAI-compatible response dict
        """
        data = {
            'model': self.config.model,
            'messages': messages,
            'temperature': temperature if temperature is not None else self.config.temperature,
            'max_tokens': max_tokens if max_tokens is not None else self.config.max_tokens,
            'top_p': kwargs.get('top_p', self.config.top_p),
            'frequency_penalty': kwargs.get('frequency_penalty', self.config.frequency_penalty),
            'presence_penalty': kwargs.get('presence_penalty', self.config.presence_penalty),
            'stream': False,
        }
        
        return self._make_request('/chat/completions', data)
    
    def chat_streaming(
        self,
        messages: List[Dict[str, str]],
        callback: Callable[[str], None],
        temperature: Optional[float] = None,
        **kwargs
    ) -> str:
        """
        Multi-turn chat with streaming output.
        
        Args:
            messages: List of message dicts
            callback: Called with each text chunk
            temperature: Creativity (0.0-2.0)
            **kwargs: Additional parameters
            
        Returns:
            Complete response text
        """
        data = {
            'model': self.config.model,
            'messages': messages,
            'temperature': temperature if temperature is not None else self.config.temperature,
            'max_tokens': kwargs.get('max_tokens', self.config.max_tokens),
            'top_p': kwargs.get('top_p', self.config.top_p),
        }
        
        return self._make_streaming_request('/chat/completions', data, callback)
    
    # ==================== Utility Methods ====================
    
    def extract_response_text(self, response: Dict[str, Any]) -> str:
        """
        Extract text content from API response.
        
        Args:
            response: Raw API response dict
            
        Returns:
            Extracted text content
        """
        try:
            # OpenAI-compatible format
            if 'choices' in response:
                return response['choices'][0]['message']['content']
            
            # Fallback for other formats
            if 'response' in response:
                return response['response']
            
            return ""
        except (KeyError, IndexError):
            return ""
    
    def get_usage_stats(self, response: Dict[str, Any]) -> Dict[str, int]:
        """
        Extract token usage statistics from response.
        
        Args:
            response: Raw API response dict
            
        Returns:
            Dict with 'prompt_tokens', 'completion_tokens', 'total_tokens'
        """
        usage = response.get('usage', {})
        return {
            'prompt_tokens': usage.get('prompt_tokens', 0),
            'completion_tokens': usage.get('completion_tokens', 0),
            'total_tokens': usage.get('total_tokens', 0),
        }
