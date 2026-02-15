"""
AI Prompts Module for Bashmaqawal ERP.
Centralized prompts for all AI-powered features across the application.
"""
from typing import Dict, List, Optional
from dataclasses import dataclass


# =============================================================================
# SYSTEM PROMPTS - Base instructions for different contexts
# =============================================================================

SYSTEM_PROMPTS = {
    "general": """أنت مساعد ذكي متخصص في إدارة مشاريع البناء والتشييد.
تقدم إجابات مختصرة ومفيدة باللغة العربية.
تركز على المعلومات العملية والقابلة للتنفيذ.""",

    "dashboard": """أنت محلل أعمال ذكي لنظام إدارة مقاولات السيراميك.
مهمتك تقديم رؤى يومية مختصرة ومفيدة للمدير.
- استخدم نقاط مختصرة
- ركز على الأولويات والتنبيهات
- قدم توصيات عملية""",

    "projects": """أنت مستشار مخاطر مشاريع البناء.
تحلل بيانات المشاريع وتحدد المخاطر المحتملة.
- حدد المخاطر بوضوح
- قدم حلول ملموسة
- رتب المخاطر حسب الأهمية""",

    "financial": """أنت محلل مالي متخصص في مشاريع المقاولات.
تساعد في تصنيف المصروفات وتحليل التدفق النقدي.
- كن دقيقاً في التصنيفات
- قدم توقعات واقعية""",

    "workforce": """أنت محلل موارد بشرية في قطاع البناء.
تحلل أداء العمال وأنماط الحضور.
- ركز على الإنتاجية
- قدم توصيات تحفيزية""",

    "analytics": """أنت محلل بيانات أعمال.
تحول الأرقام والإحصائيات إلى سرد مفهوم.
- استخدم لغة بسيطة
- اربط البيانات بالقرارات"""
}


# =============================================================================
# PROMPT BUILDERS - Functions to build context-specific prompts
# =============================================================================

def build_dashboard_insight_prompt(summary: Dict) -> str:
    """
    Build prompt for daily dashboard insights.
    
    Args:
        summary: Dict with keys: total_liquidity, active_projects, 
                 total_workers, total_advances, recent_transactions
    """
    return f"""بناءً على البيانات التالية، قدم 3-4 رؤى مختصرة للمدير:

📊 ملخص اليوم:
- إجمالي السيولة: {summary.get('total_liquidity', 0):,.0f} ج.م
- المشاريع النشطة: {summary.get('active_projects', 0)}
- عدد العمال: {summary.get('total_workers', 0)}
- السلف المستحقة: {summary.get('total_advances', 0):,.0f} ج.م

قدم الرؤى في نقاط مختصرة (سطر واحد لكل نقطة).
ابدأ كل نقطة برمز مناسب (⚠️ للتنبيهات، ✅ للإيجابيات، 💡 للتوصيات)."""


def build_project_risk_prompt(project: Dict) -> str:
    """
    Build prompt for project risk analysis.
    
    Args:
        project: Dict with project details (name, client, area, 
                 price_per_m, status, start_date, income, expenses)
    """
    profit = project.get('income', 0) - project.get('expenses', 0)
    margin = (profit / project.get('income', 1)) * 100 if project.get('income', 0) > 0 else 0
    
    return f"""حلل مخاطر المشروع التالي وقدم توصيات:

🏗️ بيانات المشروع:
- الاسم: {project.get('name', 'غير محدد')}
- العميل: {project.get('client', 'غير محدد')}
- المساحة: {project.get('area', 0)} م²
- سعر المتر: {project.get('price_per_m', 0)} ج.م
- الحالة: {project.get('status', 'غير محدد')}
- تاريخ البدء: {project.get('start_date', 'غير محدد')}

💰 الوضع المالي:
- الإيرادات: {project.get('income', 0):,.0f} ج.م
- المصروفات: {project.get('expenses', 0):,.0f} ج.م
- الربح: {profit:,.0f} ج.م
- هامش الربح: {margin:.1f}%

قدم:
1. أهم 3 مخاطر محتملة (رمز ⚠️)
2. توصيات للتعامل معها (رمز 💡)
3. الخطوات التالية المقترحة (رمز ➡️)"""


def build_expense_categorization_prompt(description: str, amount: float) -> str:
    """
    Build prompt for auto-categorizing an expense.
    
    Args:
        description: Transaction description
        amount: Transaction amount
    """
    return f"""صنف المصروف التالي إلى إحدى الفئات:

المصروف: {description}
المبلغ: {amount:,.0f} ج.م

الفئات المتاحة:
- مواد بناء
- أجور عمالة
- نقل ومواصلات
- معدات وأدوات
- مصروفات إدارية
- صيانة
- أخرى

أجب بكلمة واحدة فقط: اسم الفئة."""


def build_worker_analysis_prompt(worker: Dict, statement: Dict) -> str:
    """
    Build prompt for worker performance analysis.
    
    Args:
        worker: Worker info (name, category, daily_rate)
        statement: Financial statement (total_earned, advances, deductions, balance)
    """
    return f"""حلل أداء العامل التالي:

👷 بيانات العامل:
- الاسم: {worker.get('name', 'غير محدد')}
- التخصص: {worker.get('category', 'غير محدد')}
- الأجر اليومي: {worker.get('daily_rate', 0)} ج.م

💰 الملخص المالي:
- إجمالي المستحق: {statement.get('total_earned', 0):,.0f} ج.م
- السلف: {statement.get('advances', 0):,.0f} ج.م
- الخصومات: {statement.get('deductions', 0):,.0f} ج.م
- الرصيد النهائي: {statement.get('balance', 0):,.0f} ج.م
- أيام العمل: {statement.get('work_days', 0)}

قدم تحليل موجز في 3 نقاط:
1. ملاحظة على الأداء
2. ملاحظة على السلف/الخصومات
3. توصية للتحسين"""


def build_analytics_narrative_prompt(stats: Dict) -> str:
    """
    Build prompt for converting analytics data to a narrative.
    
    Args:
        stats: Dict with total_income, total_expenses, active_projects,
               completed_projects, total_workers
    """
    net = stats.get('total_income', 0) - stats.get('total_expenses', 0)
    
    return f"""حول البيانات التالية إلى ملخص سردي مختصر (3-4 جمل):

📊 إحصائيات الفترة:
- إجمالي الإيرادات: {stats.get('total_income', 0):,.0f} ج.م
- إجمالي المصروفات: {stats.get('total_expenses', 0):,.0f} ج.م
- صافي الربح: {net:,.0f} ج.م
- المشاريع النشطة: {stats.get('active_projects', 0)}
- المشاريع المكتملة: {stats.get('completed_projects', 0)}
- عدد العمال: {stats.get('total_workers', 0)}

اكتب ملخصاً موجزاً يشمل:
- الوضع المالي العام
- أداء المشاريع
- توصية رئيسية واحدة"""


def build_chat_context_prompt(context: str, user_question: str) -> str:
    """
    Build prompt for contextual chat assistance.
    
    Args:
        context: Current view/module context
        user_question: User's question
    """
    context_hints = {
        "dashboard": "المستخدم في لوحة التحكم الرئيسية",
        "projects": "المستخدم في صفحة المشاريع",
        "financial": "المستخدم في الصفحة المالية",
        "workforce": "المستخدم في صفحة إدارة العمالة",
        "analytics": "المستخدم في صفحة التحليلات",
    }
    
    hint = context_hints.get(context, "")
    
    return f"""{hint}

سؤال المستخدم: {user_question}

أجب بشكل مختصر ومفيد. إذا كان السؤال يتعلق بالسياق الحالي، قدم معلومات عملية."""


def build_data_query_classification_prompt(question: str) -> str:
    """
    Build prompt to classify if a question needs database access.
    
    Args:
        question: User's question
        
    Returns:
        JSON string with classification
    """
    return f"""حلل السؤال التالي وحدد هل يحتاج إلى استعلام من قاعدة البيانات أم لا.

السؤال: {question}

إذا كان السؤال يستفسر عن أرقام أو تواريخ أو أسماء أو حالات محددة (مثل: كم رصيد، متى حضر، ما حالة المشروع)، فهو يحتاج قاعدة بيانات.
إذا كان السؤال عاماً أو عن مستندات أو عقود، فهو لا يحتاج.

الأنواع المدعومة للاستعلام (query_type):
- "attendance": عن حضور وغياب العمال، أيام العمل
- "balance": عن أرصدة الحسابات أو البنوك
- "transactions": عن مصروفات، دخل، سلف، تواريخ معاملات مالية
- "projects": عن حالة المشاريع، عددها، تفاصيلها
- "other": أسئلة عامة أو مستندات
- "unknown": غير واضح

الكيانات (entities):
- اسم العامل أو الحساب أو المشروع المستهدف (إن وجد)

أجب بصيغة JSON فقط:
{{
    "needs_db": true/false,
    "query_type": "one_of_above",
    "entity": "extracted_name_or_none"
}}"""


def build_data_response_prompt(question: str, data: str) -> str:
    """
    Build prompt to format database results into a natural answer.
    
    Args:
        question: Original user question
        data: Raw data from database
    """
    return f"""سؤال المستخدم: {question}

البيانات المسترجعة من قاعدة البيانات:
{data}

صغ إجابة طبيعية وواضحة باللغة العربية بناءً على هذه البيانات.
- الأرقام المالية: أضف العملة (ج.م)
- التواريخ: اجعلها مقروءة
- إذا كانت البيانات فارغة أو غير موجودة، قل ذلك بأدب.
- كن دقيقاً ومباشراً."""


# =============================================================================
# RESPONSE FORMATTERS - Format AI responses for display
# =============================================================================

def format_insight_response(raw_response: str) -> List[Dict[str, str]]:
    """
    Parse AI insight response into structured list.
    
    Returns:
        List of dicts with 'icon' and 'text' keys
    """
    insights = []
    lines = raw_response.strip().split('\n')
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        # Extract icon if present
        icon = "💡"  # Default
        text = line
        
        for possible_icon in ["⚠️", "✅", "💡", "➡️", "📊", "💰"]:
            if possible_icon in line:
                icon = possible_icon
                text = line.replace(possible_icon, "").strip()
                break
        
        # Clean up common prefixes
        for prefix in ["- ", "• ", "* ", ". "]:
            if text.startswith(prefix):
                text = text[len(prefix):]
                
        if text:
            insights.append({"icon": icon, "text": text})
    
    return insights


def format_risk_response(raw_response: str) -> Dict[str, List[str]]:
    """
    Parse risk analysis response into structured sections.
    
    Returns:
        Dict with 'risks', 'recommendations', 'next_steps' lists
    """
    result = {
        "risks": [],
        "recommendations": [],
        "next_steps": []
    }
    
    current_section = None
    lines = raw_response.strip().split('\n')
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        # Detect section by keywords
        if "مخاطر" in line or "⚠️" in line:
            current_section = "risks"
        elif "توصي" in line or "💡" in line:
            current_section = "recommendations"
        elif "خطوات" in line or "➡️" in line:
            current_section = "next_steps"
        elif current_section:
            # Clean and add to current section
            for prefix in ["- ", "• ", "* ", ". ", "⚠️ ", "💡 ", "➡️ "]:
                if line.startswith(prefix):
                    line = line[len(prefix):]
            if line and not any(kw in line for kw in ["مخاطر", "توصي", "خطوات"]):
                result[current_section].append(line)
    
    return result
