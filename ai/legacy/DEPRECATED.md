# DEPRECATED - Ollama AI Engine

This directory contains the legacy Ollama-based AI implementation that has been **deprecated** and replaced with **Qwen 2.5-Coder**.

## Migration Date
December 29, 2025

## Reason for Deprecation
The Qwen 2.5-Coder model provides superior capabilities:
- **Direct database querying** via Text-to-SQL
- **Specialized agents** (HR, Financial, Project Manager)
- **Better multilingual support** (Arabic & English)
- **More accurate responses** with function calling
- **Hybrid query support** (Documents + Database)

## New System Location
The new Qwen-based AI system is located at:
- `ai/qwen_engine/` - Core Qwen engine
- `ai/rag/qwen_assistant.py` - Qwen-powered Smart Assistant

## Rollback Instructions
If you need to rollback to the Ollama system:

1. Copy this directory back to `ai/ollama`
2. Revert `config.json` to remove the `qwen` section
3. Update `ui/widgets/chat_widget.py` to import from `ai.rag.assistant` instead of `ai.rag.qwen_assistant`
4. Restart the application

## Archive Contents
- `service.py` - OllamaService HTTP client
- `prompts.py` - System prompts for various agents
- `worker.py` - QThread workers for async operations
- `queue.py` - Request queue management

##Do NOT delete this directory
This archive is kept for reference and potential rollback scenarios.
