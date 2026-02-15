# Qwen AI Setup Guide

## Overview
The Bashmaqawal ERP system now uses **Qwen 2.5-Coder** as its AI engine, providing intelligent database querying and document analysis capabilities.

## Prerequisites
- Python 3.10+
- Active internet connection (for cloud API)
- Qwen API key (see below)

---

## Option 1: Together.xyz (Recommended)

Together.xyz provides hosted Qwen models with an OpenAI-compatible API.

### Setup Steps

1. **Create Account**
   - Visit https://together.xyz
   - Sign up for an account
   - Navigate to API Keys section

2. **Get API Key**
   - Generate a new API key
   - Copy the key (starts with `sk-...`)

3. **Configure Application**
   
   **Option A: Environment Variable (Recommended)**
   ```powershell
   # Windows PowerShell
   $env:QWEN_API_KEY = "your-api-key-here"
   ```
   
   **Option B: config.json**
   Edit `config.json` and add your API key:
   ```json
   {
     "qwen": {
       "api_key": "your-api-key-here",
       "base_url": "https://api.together.xyz/v1",
       "model": "Qwen/Qwen2.5-Coder-32B-Instruct"
     }
   }
   ```

4. **Verify Connection**
   ```powershell
   python -c "from ai.qwen_engine.connector import QwenConnector; from ai.qwen_engine.config import load_qwen_config; conn = QwenConnector(load_qwen_config()); print('✅ Connected!' if conn.is_available() else '❌ Failed')"
   ```

---

## Option 2: HuggingFace Inference API

### Setup Steps

1. **Create Account**
   - Visit https://huggingface.co
   - Create an account and verify email

2. **Get API Token**
   - Go to Settings → Access Tokens
   - Create a new token with "Read" permissions

3. **Configure Application**
   Update `config.json`:
   ```json
   {
     "qwen": {
       "api_key": "hf_your_token_here",
       "base_url": "https://api-inference.huggingface.co/models/Qwen/Qwen2.5-Coder-32B-Instruct",
       "model": "Qwen2.5-Coder-32B-Instruct",
       "provider": "huggingface"
     }
   }
   ```

---

## Option 3: Local Deployment (Advanced)

For offline usage or enhanced privacy, run Qwen locally.

### Requirements
- **GPU**: NVIDIA GPU with 24GB+ VRAM (for 32B model)
- **RAM**: 32GB+ system RAM
- **Storage**: 50GB+ free space

### Setup with Ollama

1. **Install Ollama**
   ```powershell
   # Download from https://ollama.ai/download
   ```

2. **Pull Qwen Model**
   ```powershell
   ollama pull qwen2.5-coder:32b
   ```

3. **Start Server**
   ```powershell
   ollama serve
   ```

4. **Configure Application**
   Update `config.json`:
   ```json
   {
     "qwen": {
       "api_key": "",
       "base_url": "http://localhost:11434/v1",
       "model": "qwen2.5-coder:32b",
       "provider": "local"
     }
   }
   ```

---

## Features

### 1. Database Querying
Ask questions about your data in natural language:

**Examples:**
- "من كان غائباً الأسبوع الماضي؟" (Who was absent last week?)
- "What is the total of unpaid invoices?"
- "أظهر المشاريع النشطة" (Show active projects)

### 2. Document Analysis
Upload contracts, blueprints, or project documents:

**Examples:**
- "ما هو بند الجزاءات في العقد؟" (What is the penalty clause in the contract?)
- "Summarize the payment terms"

### 3. Specialized Agents

- **HR Agent**: Worker attendance, salaries, contact info
- **Financial Agent**: Cash flow analysis, invoice tracking
- **Project Manager Agent**: Project status, worker assignments

---

## Troubleshooting

### "Cannot reach Qwen server"
- Check internet connection
- Verify API key is correct
- Ensure `base_url` matches your provider

### "Authentication failed"
- API key may be invalid or expired
- Check for typos in `config.json`
- Regenerate API key from provider

### "Rate limited"
- Too many requests in short time
- Wait a few seconds and try again
- Consider upgrading API plan

### "Model not found"
- Model name may be incorrect
- Check provider's model list
- Update `model` field in `config.json`

---

## Privacy & Security

### Sensitive Data Handling
The AI has built-in privacy rules:
- **IBAN and National IDs** are only shown when explicitly requested
- All database queries are **read-only** (no modifications)
- SQL injection protection via validation

### Data Transmission
- Queries are sent to API provider (Together.xyz, HuggingFace, etc.)
- Use **local deployment** for complete privacy
- Consider encrypting sensitive data

---

## Cost Estimation

### Together.xyz Pricing
- **Free Tier**: $5 credit (good for ~1000 queries)
- **Pay-as-you-go**: ~$0.006 per 1K tokens
- **Monthly Plans**: Starting from $25/month

### HuggingFace
- **Free Tier**: Limited requests per hour
- **PRO**: $9/month for higher limits

### Local Deployment
- **Free** (after initial setup)
- Electricity costs only

---

## Support

For issues or questions:
1. Check this guide first
2. Review error messages in chat widget
3. Check logs in terminal/console
4. Consult Qwen documentation: https://qwenlm.github.io

---

## Migration from Ollama

The old Ollama system has been archived to `ai/legacy/ollama/`.

**Key Changes:**
- Qwen replaces Llama 3.2
- Better Arabic support
- Direct database access
- Specialized agents

**Rollback:**
See `ai/legacy/DEPRECATED.md` for rollback instructions.
