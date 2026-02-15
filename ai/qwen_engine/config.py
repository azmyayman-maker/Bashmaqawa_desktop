"""
Configuration management for Qwen AI Engine.
Supports API key from config.json, environment variables, and multiple providers.
"""
import os
import json
from typing import Optional, Dict, Any
from dataclasses import dataclass, field


@dataclass
class QwenConfig:
    """
    Configuration for Qwen 2.5-Coder API connection.
    
    Supports multiple providers:
    - Together.xyz (recommended, hosted Qwen models)
    - HuggingFace Inference API
    - Local deployment with OpenAI-compatible endpoint
    - Alibaba Cloud DashScope
    """
    
    # API Configuration
    api_key: str = ""
    base_url: str = "https://api.together.xyz/v1"
    model: str = "Qwen/Qwen2.5-Coder-32B-Instruct"
    
    # Generation Parameters
    temperature: float = 0.3
    max_tokens: int = 4096
    timeout: int = 120
    
    # Advanced Settings
    top_p: float = 0.9
    frequency_penalty: float = 0.0
    presence_penalty: float = 0.0
    
    # Provider-specific
    provider: str = "together"  # together, huggingface, local, dashscope
    
    @classmethod
    def from_dict(cls, config_dict: Dict[str, Any]) -> 'QwenConfig':
        """Create QwenConfig from dictionary."""
        return cls(
            api_key=config_dict.get('api_key', ''),
            base_url=config_dict.get('base_url', 'https://api.together.xyz/v1'),
            model=config_dict.get('model', 'Qwen/Qwen2.5-Coder-32B-Instruct'),
            temperature=config_dict.get('temperature', 0.3),
            max_tokens=config_dict.get('max_tokens', 4096),
            timeout=config_dict.get('timeout', 120),
            top_p=config_dict.get('top_p', 0.9),
            frequency_penalty=config_dict.get('frequency_penalty', 0.0),
            presence_penalty=config_dict.get('presence_penalty', 0.0),
            provider=config_dict.get('provider', 'together'),
        )
    
    def validate(self) -> tuple[bool, Optional[str]]:
        """
        Validate configuration.
        
        Returns:
            (is_valid, error_message)
        """
        if not self.api_key and self.provider != 'local':
            return False, "API key is required for cloud providers. Set QWEN_API_KEY environment variable or add to config.json"
        
        if self.temperature < 0 or self.temperature > 2:
            return False, f"Temperature must be between 0 and 2, got {self.temperature}"
        
        if self.max_tokens < 1:
            return False, f"max_tokens must be positive, got {self.max_tokens}"
        
        return True, None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'api_key': '***' if self.api_key else '',  # Mask API key
            'base_url': self.base_url,
            'model': self.model,
            'temperature': self.temperature,
            'max_tokens': self.max_tokens,
            'timeout': self.timeout,
            'provider': self.provider,
        }


def load_qwen_config(config_path: str = "config.json") -> QwenConfig:
    """
    Load Qwen configuration from config.json with environment variable fallback.
    
    Priority:
    1. config.json qwen section
    2. Environment variables (QWEN_API_KEY, QWEN_BASE_URL, etc.)
    3. Default values
    
    Args:
        config_path: Path to config.json file
        
    Returns:
        QwenConfig instance
    """
    config_dict = {}
    
    # 1. Try loading from config.json
    try:
        if os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                app_config = json.load(f)
                config_dict = app_config.get('qwen', {})
    except Exception as e:
        print(f"[QwenConfig] Warning: Could not load config.json: {e}")
    
    # 2. Override with environment variables
    env_overrides = {
        'api_key': os.getenv('QWEN_API_KEY'),
        'base_url': os.getenv('QWEN_BASE_URL'),
        'model': os.getenv('QWEN_MODEL'),
        'provider': os.getenv('QWEN_PROVIDER'),
    }
    
    for key, value in env_overrides.items():
        if value:
            config_dict[key] = value
    
    # 3. Create config
    config = QwenConfig.from_dict(config_dict)
    
    # 4. Validate
    is_valid, error = config.validate()
    if not is_valid:
        print(f"[QwenConfig] Warning: {error}")
    
    return config


def save_qwen_config(config: QwenConfig, config_path: str = "config.json"):
    """
    Save Qwen configuration to config.json.
    
    Args:
        config: QwenConfig instance to save
        config_path: Path to config.json file
    """
    try:
        # Load existing config
        app_config = {}
        if os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                app_config = json.load(f)
        
        # Update qwen section (don't save masked API key)
        qwen_dict = config.to_dict()
        if config.api_key and qwen_dict['api_key'] == '***':
            qwen_dict['api_key'] = config.api_key
        
        app_config['qwen'] = qwen_dict
        
        # Save
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(app_config, f, indent=4, ensure_ascii=False)
        
        print(f"[QwenConfig] Saved to {config_path}")
        
    except Exception as e:
        print(f"[QwenConfig] Error saving config: {e}")


# Default configuration for testing/development
DEFAULT_CONFIG = QwenConfig(
    api_key=os.getenv('QWEN_API_KEY', ''),
    base_url='https://api.together.xyz/v1',
    model='Qwen/Qwen2.5-Coder-32B-Instruct',
    temperature=0.3,
    max_tokens=4096,
    provider='together',
)
