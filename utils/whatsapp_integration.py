"""
WhatsApp Integration for Bashmaqawal ERP.
Provides WhatsApp messaging capabilities for notifications and reports.
Uses the WhatsApp Business API or third-party services.
"""
import requests
from datetime import datetime
import json
from config import load_config


class WhatsAppConfig:
    """WhatsApp configuration holder."""
    # These would be configured in config.json or environment variables
    API_URL = "https://api.whatsapp.com/send"  # Placeholder
    BUSINESS_API_URL = "https://graph.facebook.com/v17.0"
    
    @staticmethod
    def get_config():
        """Get WhatsApp configuration from app config."""
        cfg = load_config()
        return {
            'enabled': cfg.get('whatsapp_enabled', False),
            'phone_id': cfg.get('whatsapp_phone_id', ''),
            'access_token': cfg.get('whatsapp_access_token', ''),
            'business_account_id': cfg.get('whatsapp_business_id', ''),
        }


class WhatsAppMessenger:
    """
    WhatsApp messaging interface.
    
    Supports multiple backends:
    1. WhatsApp Business API (official)
    2. WhatsApp Web Link (fallback - opens browser)
    3. Third-party services (e.g., Twilio, MessageBird)
    """
    
    def __init__(self):
        self.config = WhatsAppConfig.get_config()
    
    def is_enabled(self):
        """Check if WhatsApp integration is enabled."""
        return self.config.get('enabled', False)
    
    def send_message(self, phone_number, message, template=None):
        """
        Send a WhatsApp message.
        
        Args:
            phone_number: Recipient phone number (with country code)
            message: Message text
            template: Optional message template name
            
        Returns:
            dict with success status and message_id or error
        """
        # Clean phone number (remove spaces, dashes, etc.)
        phone = ''.join(filter(str.isdigit, phone_number))
        
        # Add country code if missing (default to Egypt +20)
        if not phone.startswith('20') and len(phone) == 10:
            phone = '20' + phone
        
        if not self.config.get('access_token'):
            # Fallback: Generate WhatsApp Web link
            return self._generate_whatsapp_link(phone, message)
        
        # Use WhatsApp Business API
        return self._send_via_business_api(phone, message, template)
    
    def _generate_whatsapp_link(self, phone, message):
        """Generate a wa.me link for manual sending."""
        import urllib.parse
        encoded_message = urllib.parse.quote(message)
        link = f"https://wa.me/{phone}?text={encoded_message}"
        
        return {
            'success': True,
            'type': 'link',
            'link': link,
            'message': 'تم إنشاء رابط WhatsApp. اضغط لفتحه في المتصفح.'
        }
    
    def _send_via_business_api(self, phone, message, template=None):
        """Send message via WhatsApp Business API."""
        try:
            url = f"{WhatsAppConfig.BUSINESS_API_URL}/{self.config['phone_id']}/messages"
            
            headers = {
                'Authorization': f"Bearer {self.config['access_token']}",
                'Content-Type': 'application/json'
            }
            
            if template:
                # Template message
                payload = {
                    'messaging_product': 'whatsapp',
                    'to': phone,
                    'type': 'template',
                    'template': {
                        'name': template,
                        'language': {'code': 'ar'}
                    }
                }
            else:
                # Text message
                payload = {
                    'messaging_product': 'whatsapp',
                    'to': phone,
                    'type': 'text',
                    'text': {'body': message}
                }
            
            response = requests.post(url, headers=headers, json=payload, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                return {
                    'success': True,
                    'type': 'api',
                    'message_id': data.get('messages', [{}])[0].get('id'),
                    'message': 'تم إرسال الرسالة بنجاح'
                }
            else:
                return {
                    'success': False,
                    'type': 'api',
                    'error': response.text,
                    'message': 'فشل إرسال الرسالة'
                }
                
        except Exception as e:
            return {
                'success': False,
                'type': 'api',
                'error': str(e),
                'message': 'حدث خطأ أثناء الإرسال'
            }
    
    def send_invoice_notification(self, phone, invoice_no, client_name, amount, due_date):
        """Send invoice notification."""
        message = f"""🧾 *فاتورة جديدة - بشمقاول*

رقم الفاتورة: {invoice_no}
العميل: {client_name}
المبلغ: {amount:,.2f} ج.م
تاريخ الاستحقاق: {due_date}

شكراً لتعاملكم معنا.
بشمقاول للمقاولات 🏗️"""
        
        return self.send_message(phone, message)
    
    def send_payment_reminder(self, phone, client_name, amount, days_overdue=0):
        """Send payment reminder."""
        if days_overdue > 0:
            message = f"""⚠️ *تذكير بدفعة متأخرة*

العميل المحترم: {client_name}
المبلغ المستحق: {amount:,.2f} ج.م
متأخر منذ: {days_overdue} يوم

يرجى التواصل معنا لترتيب الدفع.
بشمقاول للمقاولات"""
        else:
            message = f"""💰 *تذكير بدفعة مستحقة*

العميل المحترم: {client_name}
المبلغ المستحق: {amount:,.2f} ج.م

يرجى سداد المبلغ في الموعد المحدد.
بشمقاول للمقاولات"""
        
        return self.send_message(phone, message)
    
    def send_project_update(self, phone, project_name, update_text, progress=None):
        """Send project status update."""
        progress_bar = ""
        if progress is not None:
            filled = int(progress / 10)
            progress_bar = f"\n📊 التقدم: {'█' * filled}{'░' * (10 - filled)} {progress}%"
        
        message = f"""🏗️ *تحديث المشروع*

المشروع: {project_name}
{update_text}
{progress_bar}

بشمقاول للمقاولات"""
        
        return self.send_message(phone, message)
    
    def send_worker_payment(self, phone, worker_name, amount, period):
        """Send worker payment notification."""
        message = f"""💵 *إشعار دفع أجور*

الاسم: {worker_name}
المبلغ: {amount:,.2f} ج.م
الفترة: {period}

تم تحويل المبلغ بنجاح.
بشمقاول للمقاولات"""
        
        return self.send_message(phone, message)
    
    def send_low_stock_alert(self, phone, item_name, current_qty, min_qty):
        """Send low stock alert."""
        message = f"""⚠️ *تنبيه مخزون منخفض*

المادة: {item_name}
الكمية الحالية: {current_qty}
الحد الأدنى: {min_qty}

يرجى طلب مخزون إضافي.
بشمقاول للمقاولات"""
        
        return self.send_message(phone, message)


# Utility functions
def format_phone_number(phone, country_code="20"):
    """Format phone number with country code."""
    phone = ''.join(filter(str.isdigit, str(phone)))
    
    if phone.startswith('0'):
        phone = phone[1:]
    
    if not phone.startswith(country_code):
        phone = country_code + phone
    
    return phone


def send_whatsapp_message(phone, message):
    """Quick utility function to send WhatsApp message."""
    messenger = WhatsAppMessenger()
    return messenger.send_message(phone, message)


def get_whatsapp_link(phone, message):
    """Generate WhatsApp web link (no API needed)."""
    import urllib.parse
    phone = format_phone_number(phone)
    encoded_message = urllib.parse.quote(message)
    return f"https://wa.me/{phone}?text={encoded_message}"
