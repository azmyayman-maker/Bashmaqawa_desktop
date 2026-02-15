import json
import os

CONFIG_FILE = "config.json"

DEFAULT_CONFIG = {
    "theme": "light", # light or dark
    "language": "ar", # ar or en
    "company_name": "بشمقاول للمقاولات",
    "owner_name": "المدير العام",
    "username": "admin",
    "password": "1234",
    # Ollama Local LLM Configuration
    "ollama": {
        "host": "localhost",
        "port": 11434,
        "model": "llama3.2",
        "timeout": 120,
        "context_length": 4096
    }
}

def load_config():
    if not os.path.exists(CONFIG_FILE):
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG
    
    try:
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except:
        return DEFAULT_CONFIG

def save_config(config):
    with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=4, ensure_ascii=False)
