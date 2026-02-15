"""
Smart Assistant View - Main view for RAG-based document Q&A.
Integrates the chat widget with document management.
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QSplitter, QListWidget, QListWidgetItem, QFileDialog
)
from PySide6.QtCore import Qt
from utils.translation import tr


class AssistantView(QWidget):
    """
    Main view for the Smart Site Assistant feature.
    Provides document management and Q&A interface.
    """
    
    def __init__(self):
        super().__init__()
        self.assistant = None
        self.init_ui()
        self._init_assistant()
    
    def init_ui(self):
        """Initialize the view UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Main splitter
        splitter = QSplitter(Qt.Horizontal)
        
        # Left: Document Manager
        doc_panel = self._create_doc_panel()
        splitter.addWidget(doc_panel)
        
        # Right: Chat Interface
        self._create_chat_panel()
        splitter.addWidget(self.chat_widget)
        
        splitter.setSizes([300, 700])
        layout.addWidget(splitter)
    
    def _create_doc_panel(self) -> QFrame:
        """Create the document management panel."""
        panel = QFrame()
        panel.setObjectName("DocPanel")
        panel.setStyleSheet("""
            #DocPanel {
                background: #16213e;
                border-left: 1px solid #0f3460;
            }
        """)
        
        layout = QVBoxLayout(panel)
        
        # Header
        header = QLabel("📁 مستندات المشروع")
        header.setStyleSheet("font-size: 16px; font-weight: bold; color: white; padding: 15px;")
        layout.addWidget(header)
        
        # Upload button
        btn_upload = QPushButton("📤 تحميل مستند جديد")
        btn_upload.setObjectName("BtnPrimary")
        btn_upload.clicked.connect(self._upload_document)
        layout.addWidget(btn_upload)
        
        # Document list
        self.doc_list = QListWidget()
        self.doc_list.setStyleSheet("""
            QListWidget {
                background: #1a1a2e;
                border: none;
                padding: 5px;
            }
            QListWidget::item {
                background: #252545;
                border-radius: 5px;
                padding: 10px;
                margin: 3px 0;
                color: white;
            }
            QListWidget::item:selected {
                background: #0d6efd;
            }
        """)
        layout.addWidget(self.doc_list)
        
        # Stats
        self.stats_label = QLabel("لم يتم تحميل أي مستندات")
        self.stats_label.setStyleSheet("color: #888; padding: 10px;")
        layout.addWidget(self.stats_label)
        
        return panel
    
    def _create_chat_panel(self):
        """Create or get the chat widget."""
        try:
            from ui.widgets.chat_widget import ChatWidget
            self.chat_widget = ChatWidget()
        except ImportError:
            # Fallback if widget not available
            self.chat_widget = QFrame()
            layout = QVBoxLayout(self.chat_widget)
            layout.addWidget(QLabel("Chat widget not available"))
    
    def _init_assistant(self):
        """Initialize the RAG assistant."""
        try:
            from ai.rag.qwen_assistant import QwenSmartAssistant
            from ai.rag.vector_store import VectorStore
            
            # Try to load existing vector store
            vector_store = VectorStore(persist_dir="./vector_db")
            vector_store.load()
            
            # Initialize QwenSmartAssistant with correct parameters
            self.assistant = QwenSmartAssistant(
                vector_store=vector_store,
                db_path="bashmaqawal.db",
                config_path="config.json"
            )
            
            if hasattr(self.chat_widget, 'set_assistant'):
                self.chat_widget.set_assistant(self.assistant)
            
            self._update_doc_count()
            
        except ImportError as e:
            print(f"[AssistantView] RAG module not available: {e}")
            self.stats_label.setText("RAG module not installed")
    
    def _upload_document(self):
        """Upload and index a document."""
        path, _ = QFileDialog.getOpenFileName(
            self,
            "تحميل مستند",
            "",
            "PDF Files (*.pdf);;Text Files (*.txt);;All Files (*)"
        )
        
        if path:
            self._index_document(path)
    
    def _index_document(self, path: str):
        """Index a document in the vector store."""
        if not self.assistant:
            return
        
        import os
        filename = os.path.basename(path)
        
        # Add to list
        item = QListWidgetItem(f"📄 {filename}")
        item.setData(Qt.UserRole, path)
        self.doc_list.addItem(item)
        
        # Index asynchronously
        success = self.assistant.index_document(path)
        
        if success:
            self._update_doc_count()
    
    def _update_doc_count(self):
        """Update the document count stats."""
        if self.assistant:
            count = self.assistant.get_document_count()
            self.stats_label.setText(f"📊 {count} قطعة مفهرسة")
