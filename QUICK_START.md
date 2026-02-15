# Quick Start Guide - Bashmaqawal with Qwen AI

## Step 1: Get Your API Key (2 minutes)

Visit https://together.xyz and sign up for a free account.

**Get $5 free credit** - good for ~1000 AI queries!

1. Click "API Keys" in the dashboard
2. Click "Create API Key"
3. Copy the key (starts with `sk-`)

## Step 2: Configure the Application

**Option A: Environment Variable (Recommended)**
```powershell
$env:QWEN_API_KEY = "paste-your-key-here"
```

**Option B: Edit config.json**
Open `config.json` and add your key:
```json
{
  "qwen": {
    "api_key": "paste-your-key-here"
  }
}
```

## Step 3: Launch!

```powershell
python main.py
```

## Try These Queries in the Smart Assistant

### Database Queries (No documents needed!)
- **Arabic:** "كم عدد العمال؟"
- **English:** "How many workers are there?"
- **Arabic:** "ما هو إجمالي المشاريع النشطة؟"
- **English:** "Show me the active projects"

### Document Analysis (After uploading a PDF)
- **Arabic:** "ما هي بنود الجزاءات في العقد؟"
- **English:** "What are the penalty clauses in the contract?"

## Architecture Overview

```
User Question
     ↓
Agent Router (classifies intent)
     ↓
  ┌──────┴──────┐
  ↓             ↓
Database      Document
Queries       Analysis
  ↓             ↓
Text-to-SQL   Vector RAG
  ↓             ↓
SQLite DB     PDF Files
  ↓             ↓
  └──────┬──────┘
         ↓
    Qwen 2.5-Coder
         ↓
   Arabic Response
```

## What's Built

✅ **6 Core Components:**
1. `ai/qwen_engine/connector.py` - Qwen API client
2. `ai/qwen_engine/text_to_sql.py` - Natural language → SQL
3. `ai/qwen_engine/agent_router.py` - Intent classification
4. `ai/qwen_engine/agent_prompts.py` - Specialized agents
5. `ai/qwen_engine/tools.py` - Database access methods
6. `ai/rag/qwen_assistant.py` - Main orchestrator

✅ **QThread Architecture:**
- No UI freezing
- Async AI calls
- Smooth user experience

✅ **Safety:**
- Read-only SQL (blocks DELETE/UPDATE/DROP)
- SQL injection protection
- Privacy rules (IBAN/national ID only shown when requested)

## Troubleshooting

**"Cannot reach Qwen server"**
→ Check your API key is correct

**"Rate limited"**
→ Wait a few seconds and try again

**"لم أجد معلومات" (No information found)**
→ Try rephrasing your question

## Cost

- **Free tier:** $5 credit (~1000 queries)
- **After that:** ~$0.006 per query
- **Monthly:** $25/month unlimited

## Next Steps

1. ✅ Set up API key (above)
2. 📖 Read full setup: `QWEN_SETUP.md`
3. 🔍 Review walkthrough: See artifacts
4. 🚀 Start querying your data!

---

**Need Help?** Check `QWEN_SETUP.md` for detailed troubleshooting.
