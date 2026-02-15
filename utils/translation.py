import json
import os
from config import load_config

# Translation Dictionary
TRANSLATIONS = {
    # App General
    "app_name": {
        "ar": "بشمقاول",
        "en": "Bashmaqawal"
    },
    "app_title": {
        "ar": "بشمقاول للمقاولات",
        "en": "Bashmaqawal Contracting"
    },
    "welcome": {
        "ar": "مرحباً",
        "en": "Welcome"
    },
    
    # Navigation / Sidebar (Assumed)
    "nav_home": {"ar": "الرئيسية", "en": "Home"},
    "nav_projects": {"ar": "المشاريع", "en": "Projects"},
    "nav_financial": {"ar": "المالية", "en": "Financial"},
    "nav_workforce": {"ar": "العمالة", "en": "Workforce"},
    "nav_settings": {"ar": "الإعدادات", "en": "Settings"},
    "nav_analytics": {"ar": "التحليلات", "en": "Analytics"},
    "nav_assistant": {"ar": "المساعد الذكي", "en": "Smart Assistant"},
    "nav_inventory": {"ar": "المخزون", "en": "Inventory"},
    "nav_contracts": {"ar": "العقود", "en": "Contracts"},
    "nav_invoices": {"ar": "الفواتير", "en": "Invoices"},

    
    # Dashboard (Home)
    "dashboard_title": {"ar": "لوحة التحكم", "en": "Dashboard"},
    "export_summary_report": {"ar": "📄 تقرير الملخص", "en": "📄 Summary Report"},
    "recent_transactions": {"ar": "أحدث المعاملات", "en": "Recent Transactions"},
    "quick_actions": {"ar": "إجراءات سريعة", "en": "Quick Actions"},
    "new_project": {"ar": "مشروع جديد", "en": "New Project"},
    "register_worker": {"ar": "تسجيل عامل", "en": "Register Worker"},
    "expense_income": {"ar": "مصروف/إيراد", "en": "Expense/Income"},
    "active_projects": {"ar": "المشاريع الجارية", "en": "Active Projects"},
    "registered_workers": {"ar": "العمالة المسجلة", "en": "Registered Workers"},
    "current_liquidity": {"ar": "السيولة الحالية", "en": "Current Liquidity"},
    
    # Common Views
    "hint_double_click": {"ar": "💡 اضغط مرتين على الصف لعرض التفاصيل", "en": "💡 Double click on row to view details"},
    "close": {"ar": "إغلاق", "en": "Close"},
    "unknown": {"ar": "غير معروف", "en": "Unknown"},
    "no_data": {"ar": "لا توجد بيانات", "en": "No Data"},

    # Projects Module
    "projects_title": {"ar": "إدارة الشغلانات (المشاريع)", "en": "Project Management"},
    "project_name": {"ar": "اسم المشروع", "en": "Project Name"},
    "client": {"ar": "العميل", "en": "Client"},
    "location": {"ar": "الموقع", "en": "Location"},
    "area": {"ar": "المساحة (م²)", "en": "Area (m²)"},
    "price_per_m": {"ar": "السعر/م", "en": "Price/m"},
    "start_date": {"ar": "تاريخ البدء", "en": "Start Date"},
    "projects_in_report": {"ar": "عدد المشاريع في التقرير", "en": "Projects in Report"},
    "expenses_in_period": {"ar": "مصروفات الفترة", "en": "Expenses in Period"},
    "project_details_title": {"ar": "تفاصيل المشروع والملف المالي", "en": "Project Details & Financials"},
    "expenses_breakdown": {"ar": "تحليل المصروفات", "en": "Expenses Breakdown"},
    "no_expenses": {"ar": "لا توجد مصروفات مسجلة", "en": "No recorded expenses"},
    "add_project_title": {"ar": "إضافة مشروع جديد", "en": "Add New Project"},
    "save_project": {"ar": "حفظ المشروع", "en": "Save Project"},
    "err_project_name": {"ar": "يرجى إدخال اسم المشروع", "en": "Please enter project name"},
    "err_invalid_numbers": {"ar": "الأرقام غير صحيحة", "en": "Invalid numbers"},
    "export_projects_report": {"ar": "📄 تقرير المشاريع", "en": "📄 Projects Report"},
    
    # Financial Module
    "financial_title": {"ar": "الإدارة المالية (بنوك وخزائن)", "en": "Financial Management"},
    "financial_global_report": {"ar": "📄 تقرير مالي شامل", "en": "📄 Global Financial Report"},
    "add_account": {"ar": "+ حساب جديد", "en": "+ New Account"},
    "add_transaction": {"ar": "+ معاملة جديدة", "en": "+ New Transaction"},
    "total_liquidity": {"ar": "إجمالي السيولة", "en": "Total Liquidity"},
    "bank_balances": {"ar": "أرصدة البنوك", "en": "Bank Balances"},
    "cash_balances": {"ar": "الخزينة والنقدية", "en": "Cash Balances"},
    "accounts_title": {"ar": "الحسابات المالية (اضغط للتفاصيل)", "en": "Financial Accounts (Click for details)"},
    "account_details_title": {"ar": "تفاصيل الحساب", "en": "Account Details"},
    "current_balance": {"ar": "الرصيد الحالي", "en": "Current Balance"},
    "export_statement": {"ar": "تصدير كشف حساب (PDF)", "en": "Export Statement (PDF)"},
    "account_statement": {"ar": "كشف حساب", "en": "Account Statement"},
    "total_receipts": {"ar": "إجمالي المقبوضات", "en": "Total Receipts"},
    "total_payments": {"ar": "إجمالي المدفوعات", "en": "Total Payments"},
    "net_movement": {"ar": "صافي الحركة", "en": "Net Movement"},
    "trans_details": {"ar": "تفاصيل المعاملات", "en": "Transaction Details"},
    "add_account_title": {"ar": "إضافة حساب مالي جديد", "en": "Add New Financial Account"},
    "account_name": {"ar": "اسم الحساب", "en": "Account Name"},
    "opening_balance": {"ar": "الرصيد الافتتاحي", "en": "Opening Balance"},
    "extra_details": {"ar": "تفاصيل إضافية", "en": "Extra Details"},
    "save_account": {"ar": "حفظ الحساب", "en": "Save Account"},
    "err_account_name": {"ar": "يرجى إدخال اسم الحساب", "en": "Please enter account name"},
    "add_trans_title": {"ar": "إضافة معاملة مالية", "en": "Add Financial Transaction"},
    "project_optional": {"ar": "المشروع (اختياري)", "en": "Project (Optional)"},
    "trans_type": {"ar": "نوع المعاملة", "en": "Transaction Type"},
    "save_trans": {"ar": "حفظ المعاملة", "en": "Save Transaction"},
    "err_select_account": {"ar": "يرجى اختيار حساب", "en": "Please select an account"},
    
    # Workforce Module
    "workforce_title": {"ar": "إدارة العمالة والصنايعية", "en": "Workforce Management"},
    "add_worker_btn": {"ar": "+ صنايعي جديد", "en": "+ New Worker"},
    "wages_report": {"ar": "📄 تقرير الأجور", "en": "📄 Wages Report"},
    "workers_table_name": {"ar": "الاسم", "en": "Name"},
    "workers_table_role": {"ar": "التخصص", "en": "Role"},
    "workers_table_rate": {"ar": "اليومية", "en": "Daily Rate"},
    "workers_table_phone": {"ar": "رقم الهاتف", "en": "Phone"},
    "select_worker_hint": {"ar": "حدد عاملاً للبدء", "en": "Select a worker to start"},
    "expense_account": {"ar": "حساب الصرف", "en": "Expense Account"},
    "days_count": {"ar": "عدد الأيام", "en": "Days Count"},
    "total_amount": {"ar": "الإجمالي", "en": "Total Amount"},
    "pay_wages_btn": {"ar": "تسجيل وصرف المستحقات", "en": "Record & Pay Wages"},
    "add_worker_title": {"ar": "إضافة صنايعي/عامل جديد", "en": "Add New Worker"},
    "save_worker": {"ar": "حفظ البيانات", "en": "Save Data"},
    "err_worker_name": {"ar": "يرجى إدخال اسم العامل", "en": "Please enter worker name"},
    "total_wages_paid": {"ar": "إجمالي الأجور المنصرفة", "en": "Total Wages Paid"},
    "wages_details": {"ar": "تفاصيل المستحقات لكل عامل", "en": "Wages Details per Worker"},
    "total_paid": {"ar": "إجمالي المدفوع", "en": "Total Paid"},
    "err_no_active_projects": {"ar": "لا توجد مشاريع نشطة", "en": "No active projects"},
    "err_select_expense_account": {"ar": "يرجى اختيار حساب الصرف", "en": "Please select expense account"},
    "payment_success": {"ar": "تم تسجيل الصرف بنجاح", "en": "Payment recorded successfully"},
    
    # Analytics Module
    "analytics_title": {"ar": "مركز الإحصائيات والذكاء الاصطناعي", "en": "Analytics & AI Center"},
    "export_pdf_btn": {"ar": "📄 تصدير تقرير PDF", "en": "📄 Export PDF Report"},
    "avg_execution_time": {"ar": "متوسط زمن التنفيذ", "en": "Avg Execution Time"},
    "ai_predictor_title": {"ar": "🤖 العقل المدبر (التنبؤ الذكي)", "en": "🤖 Mastermind (AI Predictor)"},
    "workers_count": {"ar": "عدد العمال", "en": "Workers Count"},
    "predict_duration_btn": {"ar": "تقدير المدة الزمنية", "en": "Predict Duration"},
    "expected_duration": {"ar": "المدة المتوقعة", "en": "Expected Duration"},
    "day_unit": {"ar": "يوم", "en": "Day"},
    "days_unit": {"ar": "يوماً", "en": "Days"},
    "monthly_revenue": {"ar": "الإيرادات الشهرية (جنية مصري)", "en": "Monthly Revenue (EGP)"},
    "financial_summary": {"ar": "الملخص المالي", "en": "Financial Summary"},
    "net_profit": {"ar": "صافي الربح", "en": "Net Profit"},
    "projects_analysis": {"ar": "تحليل المشاريع (المصروفات)", "en": "Projects Analysis (Expenses)"},
    
    # Common Headers
    "date": {"ar": "التاريخ", "en": "Date"},
    "description": {"ar": "البيان", "en": "Description"},
    "amount": {"ar": "المبلغ", "en": "Amount"},
    "type": {"ar": "النوع", "en": "Type"},
    "category": {"ar": "التصنيف", "en": "Category"},
    "account": {"ar": "الحساب", "en": "Account"},
    "status": {"ar": "الحالة", "en": "Status"},
    "notes": {"ar": "ملاحظات", "en": "Notes"},
    "seq": {"ar": "م", "en": "#"},
    
    # Status / Types
    "Income": {"ar": "إيراد", "en": "Income"},
    "Expense": {"ar": "مصروف", "en": "Expense"},
    "Pending": {"ar": "قيد الانتظار", "en": "Pending"},
    "Active": {"ar": "جاري", "en": "Active"},
    "Completed": {"ar": "مكتمل", "en": "Completed"},
    "Cancelled": {"ar": "ملغي", "en": "Cancelled"},
    
    # Messages
    "success": {"ar": "نجاح", "en": "Success"},
    "error": {"ar": "خطأ", "en": "Error"},
    "report_exported_success": {"ar": "تم تصدير التقرير بنجاح", "en": "Report exported successfully"},
    "save_success": {"ar": "تم الحفظ بنجاح", "en": "Saved successfully"},
    "confirm_reset": {"ar": "هل أنت متأكد؟", "en": "Are you sure?"},
    "restart_required": {"ar": "التغييرات تتطلب إعادة تشغيل البرنامج لتفعيلها بالكامل", "en": "Restart required to fully apply changes"},
    
    # Settings
    "settings_title": {"ar": "إعدادات البرنامج", "en": "App Settings"},
    "appearance": {"ar": "المظهر", "en": "Appearance"},
    "dark_mode": {"ar": "تفعيل الوضع الداكن (Dark Mode)", "en": "Enable Dark Mode"},
    "language_settings": {"ar": "إعدادات اللغة", "en": "Language Settings"},
    "select_language": {"ar": "اختر اللغة:", "en": "Select Language"},
    "save_settings": {"ar": "حفظ الإعدادات", "en": "Save Settings"},
    
    # PDF
    "period_summary": {"ar": "ملخص الفترة", "en": "Period Summary"},
    "total_income": {"ar": "إجمالي الدخل", "en": "Total Income"},
    "total_expense": {"ar": "إجمالي المصروفات", "en": "Total Expenses"},
    "net_total": {"ar": "الصافي", "en": "Net Total"},
    
    # Dashboard 2.0
    "cash_flow_chart": {"ar": "التدفق النقدي (آخر 6 أشهر)", "en": "Cash Flow (Last 6 Months)"},
    "expense_distribution": {"ar": "توزيع المصروفات", "en": "Expense Distribution"},
    "outstanding_advances": {"ar": "سلف مستحقة", "en": "Outstanding Advances"},
    "view_all": {"ar": "عرض الكل", "en": "View All"},
    "daily_wages": {"ar": "صرف يومية", "en": "Daily Wages"},
    
    # Workforce Extended
    "national_id": {"ar": "الرقم القومي", "en": "National ID"},
    "skill_level": {"ar": "مستوى المهارة", "en": "Skill Level"},
    "edit_worker_title": {"ar": "تعديل بيانات العامل", "en": "Edit Worker"},
    "payment": {"ar": "الدفع", "en": "Payment"},
    "advances_deductions": {"ar": "السلف والخصومات", "en": "Advances & Deductions"},
    "attendance": {"ar": "الحضور", "en": "Attendance"},
    "add_advance": {"ar": "إضافة سلفة", "en": "Add Advance"},
    "add_deduction": {"ar": "إضافة خصم", "en": "Add Deduction"},
    "reason": {"ar": "السبب", "en": "Reason"},
    "save": {"ar": "حفظ", "en": "Save"},
    "view_statement": {"ar": "عرض كشف الحساب", "en": "View Statement"},
    "record_attendance": {"ar": "تسجيل حضور", "en": "Record Attendance"},
    "worker_statement": {"ar": "كشف حساب عامل", "en": "Worker Statement"},
    "worker_summary": {"ar": "ملخص العامل", "en": "Worker Summary"},
    "total_payments": {"ar": "إجمالي المدفوعات", "en": "Total Payments"},
    "total_advances": {"ar": "إجمالي السلف", "en": "Total Advances"},
    "total_deductions": {"ar": "إجمالي الخصومات", "en": "Total Deductions"},
    "net_balance": {"ar": "صافي الرصيد", "en": "Net Balance"},
    "export_pdf": {"ar": "تصدير PDF", "en": "Export PDF"},
    "manage_categories": {"ar": "إدارة الفئات", "en": "Manage Categories"},
    "category_name": {"ar": "اسم الفئة", "en": "Category Name"},
    "add": {"ar": "إضافة", "en": "Add"},
    "confirm": {"ar": "تأكيد", "en": "Confirm"},
    "confirm_delete_category": {"ar": "هل أنت متأكد من حذف هذه الفئة؟", "en": "Are you sure you want to delete this category?"},
    "search_workers": {"ar": "البحث عن عامل...", "en": "Search workers..."},
    "edit": {"ar": "تعديل", "en": "Edit"},
    "archive": {"ar": "أرشفة", "en": "Archive"},
    "confirm_archive_worker": {"ar": "هل أنت متأكد من أرشفة هذا العامل؟", "en": "Are you sure you want to archive this worker?"},
    "advance_added": {"ar": "تمت إضافة السلفة بنجاح", "en": "Advance added successfully"},
    "deduction_added": {"ar": "تمت إضافة الخصم بنجاح", "en": "Deduction added successfully"},
    "attendance_recorded": {"ar": "تم تسجيل الحضور بنجاح", "en": "Attendance recorded successfully"},
    
    # Financial Extended
    "wallet_balances": {"ar": "أرصدة المحافظ", "en": "Wallet Balances"},
    "account_category": {"ar": "تصنيف الحساب", "en": "Account Category"},
    "all_accounts": {"ar": "كل الحسابات", "en": "All Accounts"},
    "filter_by_category": {"ar": "تصفية حسب التصنيف", "en": "Filter by Category"},
    "edit_transaction": {"ar": "تعديل المعاملة", "en": "Edit Transaction"},
    "save_changes": {"ar": "حفظ التغييرات", "en": "Save Changes"},
    "delete_selected": {"ar": "حذف المحدد", "en": "Delete Selected"},
    "select_transaction": {"ar": "يرجى تحديد معاملة", "en": "Please select a transaction"},
    "confirm_delete_transaction": {"ar": "هل أنت متأكد من حذف هذه المعاملة؟ سيتم تعديل الرصيد تلقائياً.", "en": "Are you sure? Balance will be adjusted automatically."},
    "transaction_updated": {"ar": "تم تحديث المعاملة بنجاح", "en": "Transaction updated successfully"},
    "transaction_deleted": {"ar": "تم حذف المعاملة وتعديل الرصيد", "en": "Transaction deleted and balance adjusted"},
    "cost_center": {"ar": "مركز التكلفة", "en": "Cost Center"},
    "actions": {"ar": "إجراءات", "en": "Actions"},
    "warning": {"ar": "تحذير", "en": "Warning"},
    
    # Daily Logs
    "daily_logs_title": {"ar": "تسجيل الحضور واليوميات", "en": "Daily Attendance Logs"},
    "daily_logs_subtitle": {"ar": "سجل حضور وغياب العمال بسرعة", "en": "Quickly log worker attendance"},
    "record_now": {"ar": "سجّل الآن", "en": "Record Now"},
    "worker": {"ar": "العامل", "en": "Worker"},
    "project": {"ar": "المشروع", "en": "Project"},
    "select_worker_project": {"ar": "يرجى اختيار العامل والمشروع", "en": "Please select worker and project"},
    
    # Settings Tabs
    "tab_general": {"ar": "عام", "en": "General"},
    "tab_database": {"ar": "قاعدة البيانات", "en": "Database"},
    "tab_appearance": {"ar": "المظهر", "en": "Appearance"},
    "tab_account": {"ar": "الحساب", "en": "Account"},
    
    # Settings - General
    "company_info": {"ar": "بيانات الشركة", "en": "Company Info"},
    "company_name": {"ar": "اسم الشركة", "en": "Company Name"},
    "owner_name": {"ar": "اسم المالك", "en": "Owner Name"},
    "default_settings": {"ar": "الإعدادات الافتراضية", "en": "Default Settings"},
    "default_daily_rate": {"ar": "اليومية الافتراضية", "en": "Default Daily Rate"},
    "settings_saved": {"ar": "تم حفظ الإعدادات بنجاح", "en": "Settings saved successfully"},
    
    # Settings - Database
    "backup_restore": {"ar": "النسخ الاحتياطي والاستعادة", "en": "Backup & Restore"},
    "backup_hint": {"ar": "احفظ نسخة احتياطية من بياناتك بانتظام لتجنب فقدان البيانات", "en": "Backup your data regularly to prevent data loss"},
    "backup_now": {"ar": "نسخ احتياطي", "en": "Backup Now"},
    "restore_backup": {"ar": "استعادة نسخة", "en": "Restore Backup"},
    "danger_zone": {"ar": "منطقة الخطر", "en": "Danger Zone"},
    "reset_warning": {"ar": "إعادة تعيين المصنع ستحذف جميع البيانات نهائياً", "en": "Factory reset will permanently delete all data"},
    "factory_reset": {"ar": "إعادة تعيين المصنع", "en": "Factory Reset"},
    "save_backup": {"ar": "حفظ النسخة الاحتياطية", "en": "Save Backup"},
    "backup_success": {"ar": "تم حفظ النسخة الاحتياطية بنجاح في:", "en": "Backup saved successfully to:"},
    "backup_failed": {"ar": "فشل النسخ الاحتياطي", "en": "Backup failed"},
    "restore_confirm": {"ar": "هل تريد استعادة قاعدة البيانات؟ سيتم استبدال البيانات الحالية.", "en": "Restore database? Current data will be replaced."},
    "select_backup": {"ar": "اختر ملف النسخة الاحتياطية", "en": "Select backup file"},
    "empty_file": {"ar": "الملف فارغ", "en": "File is empty"},
    "restore_success": {"ar": "تمت الاستعادة بنجاح. يرجى إعادة تشغيل البرنامج.", "en": "Restored successfully. Please restart the app."},
    "restore_failed": {"ar": "فشلت الاستعادة", "en": "Restore failed"},
    "no_database": {"ar": "لا توجد قاعدة بيانات", "en": "No database found"},
    "reset_confirm_title": {"ar": "هل أنت متأكد من حذف جميع البيانات؟", "en": "Are you sure you want to delete all data?"},
    "reset_confirm_text": {"ar": "سيتم حذف المشاريع والعمال والحسابات. لا يمكن التراجع.", "en": "Projects, workers, and accounts will be deleted. This cannot be undone."},
    "reset_success": {"ar": "تم إعادة التعيين. يرجى إعادة تشغيل البرنامج.", "en": "Reset complete. Please restart the app."},
    "reset_failed": {"ar": "فشلت إعادة التعيين", "en": "Reset failed"},
    
    # Settings - Appearance
    "theme_settings": {"ar": "إعدادات السمة", "en": "Theme Settings"},
    "enable_dark_mode": {"ar": "تفعيل الوضع الداكن", "en": "Enable Dark Mode"},
    "restart_hint": {"ar": "⚠️ تغيير اللغة يتطلب إعادة تشغيل البرنامج", "en": "⚠️ Language change requires app restart"},
    
    # Settings - Account  
    "login_credentials": {"ar": "بيانات تسجيل الدخول", "en": "Login Credentials"},
    "username": {"ar": "اسم المستخدم", "en": "Username"},
    "password": {"ar": "كلمة المرور", "en": "Password"},
    "confirm_password": {"ar": "تأكيد كلمة المرور", "en": "Confirm Password"},
    "confirm_password_hint": {"ar": "أعد كتابة كلمة المرور", "en": "Re-enter password"},
    "update_credentials": {"ar": "تحديث بيانات الدخول", "en": "Update Credentials"},
    "fields_required": {"ar": "جميع الحقول مطلوبة", "en": "All fields are required"},
    "password_mismatch": {"ar": "كلمتا المرور غير متطابقتين", "en": "Passwords do not match"},
    "credentials_updated": {"ar": "تم تحديث بيانات الدخول بنجاح", "en": "Credentials updated successfully"},
    
    # Duplicate Detection
    "duplicate_record_warning": {"ar": "يوجد سجل سابق لهذا العامل في هذا التاريخ - الحالة الحالية", "en": "Record exists for this worker on this date - Current status"},
    "update_record": {"ar": "تحديث السجل", "en": "Update Record"},
    
    # Calendar View
    "nav_calendar": {"ar": "التقويم", "en": "Calendar"},
    "calendar_title": {"ar": "تقويم الحضور والمتابعة", "en": "Attendance Calendar"},
    "calendar_hint": {"ar": "💡 اضغط على أي يوم لعرض سجلات الحضور", "en": "💡 Click on any day to view attendance records"},
    "day_details": {"ar": "تفاصيل اليوم", "en": "Day Details"},
    "has_attendance": {"ar": "يوم به سجلات", "en": "Has Records"},
    "today": {"ar": "اليوم", "en": "Today"},
    "no_records": {"ar": "بدون سجلات", "en": "No Records"},

    # Context Menu
    "change_status": {"ar": "تغيير الحالة", "en": "Change Status"},
    "status_active": {"ar": "جاري التنفيذ", "en": "Active"},
    "status_pending": {"ar": "قيد الانتظار", "en": "Pending"},
    "status_completed": {"ar": "مكتمل", "en": "Completed"},
    "status_paused": {"ar": "متوقف مؤقتاً", "en": "Paused"},
    
    # Calendar Extended
    "add_attendance": {"ar": "تسجيل حضور", "en": "Add Attendance"},
    "select_workers": {"ar": "اختر العمال", "en": "Select Workers"},
    "monthly_report": {"ar": "تقرير الشهر", "en": "Monthly Report"},
    "hijri_date": {"ar": "التاريخ الهجري", "en": "Hijri Date"},
    "total_present": {"ar": "إجمالي الحضور", "en": "Total Present"},
    "total_absent": {"ar": "إجمالي الغياب", "en": "Total Absent"},
    "attendance_rate": {"ar": "نسبة الحضور", "en": "Attendance Rate"},
    "export_monthly_report": {"ar": "📄 تقرير شهري", "en": "📄 Monthly Report"},
    "select_all": {"ar": "تحديد الكل", "en": "Select All"},
    "deselect_all": {"ar": "إلغاء الكل", "en": "Deselect All"},
    "batch_attendance_success": {"ar": "تم تسجيل حضور العمال بنجاح", "en": "Workers attendance recorded successfully"},
    "monthly_stats": {"ar": "إحصائيات الشهر", "en": "Monthly Statistics"},
    "working_days": {"ar": "أيام العمل", "en": "Working Days"},
    "overtime_days": {"ar": "أيام إضافية", "en": "Overtime Days"},
    "halfday": {"ar": "نصف يوم", "en": "Half Day"},
    "calendar_report_title": {"ar": "تقرير الحضور الشهري", "en": "Monthly Attendance Report"},
}

_current_lang = None

def get_current_language():
    global _current_lang
    if _current_lang is None:
        cfg = load_config()
        _current_lang = cfg.get("language", "ar")
    return _current_lang

def set_language(lang_code):
    global _current_lang
    _current_lang = lang_code

def tr(key):
    lang = get_current_language()
    
    # Fallback to English if key missing in target lang, or key missing entirely return key
    if key not in TRANSLATIONS:
        return key
        
    term_dict = TRANSLATIONS[key]
    return term_dict.get(lang, term_dict.get("ar", key))
