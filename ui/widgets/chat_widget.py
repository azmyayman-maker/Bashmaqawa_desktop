"""
Chat Widget for Smart Assistant.
Provides a chat interface for the RAG-based document Q&A system.
Refactored for responsive layout support.
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QTextEdit, QLineEdit, QScrollArea, QFileDialog,
    QProgressBar, QSizePolicy
)
from PySide6.QtCore import Qt, Signal, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QFont, QColor
from datetime import datetime
from utils.responsive import ResponsiveMixin, make_expanding, make_fixed_height


class ChatMessage(QFrame):
    """Single chat message bubble."""
    
    def __init__(self, text: str, is_user: bool = True, sources: list = None, parent=None):
        super().__init__(parent)
        self.setObjectName("ChatMessage")
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        
        # Message content
        self.text_label = QLabel(text)
        self.text_label.setWordWrap(True)
        self.text_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addWidget(self.text_label)
        
        # Sources (for assistant messages)
        if sources and not is_user:
            sources_parts = []
            
            # Handle database sources (SQL queries)
            for source in sources[:3]:
                if isinstance(source, dict):
                    if source.get('type') == 'database' and source.get('sql'):
                        sources_parts.append(f"DB: {source['sql'][:100]}...")
                    elif source.get('source'):
                        sources_parts.append(source.get('source', '').split('/')[-1])
            
            if sources_parts:
                sources_text = "المصادر: " + ", ".join(sources_parts)
                sources_label = QLabel(sources_text)
                sources_label.setStyleSheet("color: #888; font-size: 11px;")
                sources_label.setWordWrap(True)
                layout.addWidget(sources_label)
        
        # Timestamp
        timestamp = QLabel(datetime.now().strftime("%H:%M"))
        timestamp.setStyleSheet("color: #666; font-size: 10px;")
        timestamp.setAlignment(Qt.AlignRight if is_user else Qt.AlignLeft)
        layout.addWidget(timestamp)
        
        # Styling
        from config import load_config
        from ui.theme import LIGHT_THEME, DARK_THEME
        
        cfg = load_config()
        is_dark = cfg.get("theme") == "dark"
        t = DARK_THEME if is_dark else LIGHT_THEME
        
        # Helper for common styles
        common_style = f"font-family: 'Inter', sans-serif; line-height: 1.4;"
        
        if is_user:
            self.setStyleSheet(f"""
                ChatMessage {{
                    background: {t['PRIMARY']};
                    border-radius: 12px;
                    border-bottom-right-radius: 2px;
                    margin-left: 50px;
                }}
                QLabel {{ color: {t['TEXT_ON_PRIMARY']}; {common_style} }}
            """)
        else:
            self.setStyleSheet(f"""
                ChatMessage {{
                    background: {t['BG_CARD']};
                    border: 1px solid {t['BORDER']};
                    border-radius: 12px;
                    border-bottom-left-radius: 2px;
                    margin-right: 50px;
                }}
                QLabel {{ color: {t['TEXT_PRIMARY']}; {common_style} }}
            """)
            
            # Update source/timestamp colors for assistant
            timestamp.setStyleSheet(f"color: {t['TEXT_TERTIARY']}; font-size: 10px;")
            if sources and not is_user:
                 # We need to find the sources label (it's the second to last widget usually)
                 # But it's easier to just rely on global QLabel styling above or specific overrides if needed
                 pass


class ChatWidget(QWidget):
    """
    Chat interface for the Smart Assistant.
    Supports file upload, message history, and async responses.
    """
    
    message_sent = Signal(str)  # User message
    file_uploaded = Signal(str)  # File path
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.assistant = None
        self.assistant_worker = None
        self.init_ui()
    
    def init_ui(self):
        """Initialize the chat UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Header
        header = self._create_header()
        layout.addWidget(header)
        
        # Chat area (scrollable) - RESPONSIVE: Expands to fill available space
        self.chat_scroll = QScrollArea()
        self.chat_scroll.setWidgetResizable(True)
        self.chat_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.chat_scroll.setStyleSheet("QScrollArea { border: none; background: #1a1a2e; }")
        # Apply expanding size policy for responsive scaling
        self.chat_scroll.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        
        self.chat_container = QWidget()
        self.chat_layout = QVBoxLayout(self.chat_container)
        self.chat_layout.setContentsMargins(15, 15, 15, 15)
        self.chat_layout.setSpacing(10)
        self.chat_layout.addStretch()
        
        self.chat_scroll.setWidget(self.chat_container)
        # Stretch factor 1 ensures chat area takes all available space
        layout.addWidget(self.chat_scroll, 1)
        
        # Loading indicator
        self.loading_bar = QProgressBar()
        self.loading_bar.setRange(0, 0)  # Indeterminate
        self.loading_bar.setMaximumHeight(3)
        self.loading_bar.setTextVisible(False)
        self.loading_bar.hide()
        layout.addWidget(self.loading_bar)
        
        # Input area
        input_area = self._create_input_area()
        layout.addWidget(input_area)
        
        # Add welcome message - Professional formatting without emojis
        self._add_assistant_message(
            "Welcome! I am the Smart Assistant powered by Qwen 2.5-Coder.\n\n"
            "**Capabilities:**\n"
            "- Database queries (Workers, Projects, Finance)\n"
            "- Document and contract analysis\n"
            "- Specialized agents (HR, Financial, Project Manager)\n\n"
            "**Examples:**\n"
            "- Who was absent last week?\n"
            "- What are the unpaid invoices?\n"
            "- Show active projects\n"
            "- What is the penalty clause? (after uploading a contract)"
        )
    
    def _create_header(self) -> QFrame:
        """Create the chat header."""
        header = QFrame()
        header.setObjectName("ChatHeader")
        header.setStyleSheet("""
            #ChatHeader {
                background: #16213e;
                border-bottom: 1px solid #0f3460;
                padding: 10px;
            }
        """)
        
        layout = QHBoxLayout(header)
        
        # Icon and title - Clean text
        icon_label = QLabel("AI")
        icon_label.setStyleSheet("font-size: 18px; font-weight: bold; color: #3A86FF;")
        layout.addWidget(icon_label)
        
        title_layout = QVBoxLayout()
        title = QLabel("المساعد الذكي للموقع")
        title.setStyleSheet("color: white; font-size: 14px; font-weight: bold;")
        title_layout.addWidget(title)
        
        self.status_label = QLabel("جاهز")
        self.status_label.setStyleSheet("color: #4ade80; font-size: 11px;")
        title_layout.addWidget(self.status_label)
        
        layout.addLayout(title_layout)
        layout.addStretch()
        
        # Document count - Clean text
        self.doc_count_label = QLabel("Docs: 0")
        self.doc_count_label.setStyleSheet("color: #888;")
        layout.addWidget(self.doc_count_label)
        
        return header
    
    def _create_input_area(self) -> QFrame:
        """Create the input area with text field and buttons."""
        input_frame = QFrame()
        input_frame.setObjectName("ChatInput")
        # RESPONSIVE: Fixed height to stay docked at bottom
        input_frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        input_frame.setMinimumHeight(60)  # Comfortable touch target
        input_frame.setMaximumHeight(80)  # Prevent over-expansion
        input_frame.setStyleSheet("""
            #ChatInput {
                background: #16213e;
                border-top: 1px solid #0f3460;
                padding: 10px;
            }
        """)
        
        layout = QHBoxLayout(input_frame)
        
        # Upload button
        btn_upload = QPushButton("📎")
        btn_upload.setToolTip("تحميل مستند PDF")
        btn_upload.setFixedSize(40, 40)
        btn_upload.setStyleSheet("""
            QPushButton {
                background: #0f3460;
                border: none;
                border-radius: 20px;
                font-size: 18px;
            }
            QPushButton:hover { background: #1a4a7a; }
        """)
        btn_upload.clicked.connect(self._upload_file)
        layout.addWidget(btn_upload)
        
        # Text input - RESPONSIVE: Expands horizontally, fixed height
        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("اكتب سؤالك هنا...")
        self.input_field.setMinimumHeight(40)  # Touch-friendly minimum
        self.input_field.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.input_field.setStyleSheet("""
            QLineEdit {
                background: #0d1b2a;
                border: 1px solid #1b3a5a;
                border-radius: 20px;
                padding: 10px 15px;
                color: white;
                font-size: 14px;
            }
            QLineEdit:focus { border-color: #0d6efd; }
        """)
        self.input_field.returnPressed.connect(self._send_message)
        layout.addWidget(self.input_field, 1)  # Stretch factor 1 for expansion
        
        # Send button - Arrow icon via text
        btn_send = QPushButton(">")
        btn_send.setFixedSize(40, 40)
        btn_send.setStyleSheet("""
            QPushButton {
                background: #3A86FF;
                border: none;
                border-radius: 20px;
                font-size: 18px;
                font-weight: bold;
                color: white;
            }
            QPushButton:hover { background: #4A90FF; }
        """)
        btn_send.clicked.connect(self._send_message)
        layout.addWidget(btn_send)
        
        return input_frame
    
    def _add_user_message(self, text: str):
        """Add a user message to the chat."""
        msg = ChatMessage(text, is_user=True)
        self.chat_layout.insertWidget(self.chat_layout.count() - 1, msg)
        self._scroll_to_bottom()
    
    def _add_assistant_message(self, text: str, sources: list = None):
        """Add an assistant message to the chat."""
        msg = ChatMessage(text, is_user=False, sources=sources)
        self.chat_layout.insertWidget(self.chat_layout.count() - 1, msg)
        self._scroll_to_bottom()
    
    def _scroll_to_bottom(self):
        """Scroll chat to bottom."""
        from PySide6.QtCore import QTimer
        QTimer.singleShot(100, lambda: self.chat_scroll.verticalScrollBar().setValue(
            self.chat_scroll.verticalScrollBar().maximum()
        ))
    
    def _send_message(self):
        """Send the user's message."""
        text = self.input_field.text().strip()
        if not text:
            return
        
        self.input_field.clear()
        self._add_user_message(text)
        self.message_sent.emit(text)
        
        # Process with assistant if available
        if self.assistant:
            self._process_query(text)
        else:
            self._add_assistant_message(
                "المساعد غير متصل. يرجى تحميل مستندات أولاً."
            )
    
    def _process_query(self, question: str):
        """Process a query with the assistant."""
        self.loading_bar.show()
        self.status_label.setText("جاري التفكير...")
        self.status_label.setStyleSheet("color: #fbbf24;")
        
        if self.assistant_worker:
            self.assistant_worker.response_ready.disconnect()
        
        from ai.rag.qwen_assistant import AssistantWorker
        self.assistant_worker = AssistantWorker(self.assistant)
        self.assistant_worker.response_ready.connect(self._on_response)
        self.assistant_worker.error_occurred.connect(self._on_error)
        self.assistant_worker.ask_async(question)
    
    def _on_response(self, result: dict):
        """Handle assistant response."""
        self.loading_bar.hide()
        self.status_label.setText("جاهز")
        self.status_label.setStyleSheet("color: #4ade80;")
        
        if result.get("success"):
            self._add_assistant_message(
                result.get("answer", "لا توجد إجابة"),
                result.get("sources", [])
            )
        else:
            self._add_assistant_message(result.get("answer", "حدث خطأ"))
    
    def _on_error(self, error: str):
        """Handle assistant error."""
        self.loading_bar.hide()
        self.status_label.setText("خطأ")
        self.status_label.setStyleSheet("color: #ef4444;")
        self._add_assistant_message(f"خطأ: {error}")
    
    def _upload_file(self):
        """Upload a document file."""
        path, _ = QFileDialog.getOpenFileName(
            self,
            "تحميل مستند",
            "",
            "PDF Files (*.pdf);;Text Files (*.txt);;All Files (*)"
        )
        
        if path:
            self._add_assistant_message(f"جاري تحميل: {path.split('/')[-1]}...")
            self.file_uploaded.emit(path)
            
            # Index if assistant available
            if self.assistant:
                self._index_file(path)
    
    def _index_file(self, path: str):
        """Index a file in the vector store."""
        self.loading_bar.show()
        self.status_label.setText("جاري فهرسة المستند...")
        
        from ai.rag.qwen_assistant import AssistantWorker
        worker = AssistantWorker(self.assistant)
        worker.indexing_complete.connect(lambda ok, p: self._on_indexed(ok, p))
        worker.index_async(path)
    
    def _on_indexed(self, success: bool, path: str):
        """Handle indexing completion."""
        self.loading_bar.hide()
        self.status_label.setText("جاهز")
        self.status_label.setStyleSheet("color: #4ade80;")
        
        if success:
            self._add_assistant_message(f"Document indexed successfully. You can now ask questions about its content.")
            self._update_doc_count()
        else:
            self._add_assistant_message(f"Failed to index document.")
    
    def _update_doc_count(self):
        """Update the document count label."""
        if self.assistant:
            count = self.assistant.get_document_count()
            self.doc_count_label.setText(f"Docs: {count}")
    
    def set_assistant(self, assistant):
        """Set the assistant instance."""
        self.assistant = assistant
        self._update_doc_count()
