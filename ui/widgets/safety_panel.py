"""
Safety Panel Widget - PPE violation detection display.
Shows detection results, violation history, and live camera feed.
Refactored for responsive layout support.
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QTableWidget, QTableWidgetItem, QFileDialog,
    QStackedWidget, QHeaderView, QProgressBar, QSplitter, QSizePolicy
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap, QImage, QColor
from datetime import datetime


class SafetyPanel(QWidget):
    """
    Safety monitoring panel for PPE detection.
    Displays violations when safety equipment is not detected.
    """
    
    violation_detected = Signal(dict)  # Emits violation info
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.analyzer = None
        self.current_worker = None
        self.init_ui()
    
    def init_ui(self):
        """Initialize the panel UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Tab buttons
        tab_bar = self._create_tab_bar()
        layout.addWidget(tab_bar)
        
        # Stacked content - RESPONSIVE: Expands to fill available space
        self.stack = QStackedWidget()
        self.stack.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        
        # Tab 1: Upload & Detect
        detect_page = self._create_detect_page()
        self.stack.addWidget(detect_page)
        
        # Tab 2: Violation History
        history_page = self._create_history_page()
        self.stack.addWidget(history_page)
        
        # Tab 3: Live Camera (placeholder)
        camera_page = self._create_camera_page()
        self.stack.addWidget(camera_page)
        
        # Stretch factor 1 ensures stack takes all remaining space
        layout.addWidget(self.stack, 1)
    
    def _create_tab_bar(self) -> QFrame:
        """Create tab bar."""
        bar = QFrame()
        bar.setStyleSheet("background: #16213e; padding: 5px;")
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(10, 5, 10, 5)
        
        self.tab_buttons = []
        
        for i, (text, icon_text) in enumerate([
            ("Image Analysis", "[Scan]"),
            ("Violation History", "[Log]"),
            ("Live Camera", "[Cam]")
        ]):
            btn = QPushButton(f"{icon_text} {text}")
            btn.setCheckable(True)
            btn.setChecked(i == 0)
            btn.setStyleSheet("""
                QPushButton {
                    background: transparent;
                    border: none;
                    padding: 8px 16px;
                    color: #888;
                    font-size: 13px;
                }
                QPushButton:checked {
                    color: white;
                    border-bottom: 2px solid #0d6efd;
                }
                QPushButton:hover { color: #bbb; }
            """)
            btn.clicked.connect(lambda checked, idx=i: self._switch_tab(idx))
            self.tab_buttons.append(btn)
            layout.addWidget(btn)
        
        layout.addStretch()
        return bar
    
    def _switch_tab(self, index: int):
        """Switch to a tab."""
        for i, btn in enumerate(self.tab_buttons):
            btn.setChecked(i == index)
        self.stack.setCurrentIndex(index)
    
    def _create_detect_page(self) -> QWidget:
        """Create the detection page."""
        page = QWidget()
        layout = QVBoxLayout(page)
        
        # Upload area
        upload_frame = QFrame()
        upload_frame.setStyleSheet("""
            QFrame {
                background: #1a1a2e;
                border: 2px dashed #333;
                border-radius: 10px;
                min-height: 200px;
            }
        """)
        upload_layout = QVBoxLayout(upload_frame)
        upload_layout.setAlignment(Qt.AlignCenter)
        
        icon_label = QLabel("[Upload]")
        icon_label.setStyleSheet("font-size: 24px; color: #3A86FF; font-weight: bold;")
        icon_label.setAlignment(Qt.AlignCenter)
        upload_layout.addWidget(icon_label)
        
        text_label = QLabel("اسحب وأفلت صور الموقع هنا\nأو انقر للتحميل")
        text_label.setStyleSheet("color: #888; font-size: 14px;")
        text_label.setAlignment(Qt.AlignCenter)
        upload_layout.addWidget(text_label)
        
        btn_upload = QPushButton("تحميل صور")
        btn_upload.setObjectName("BtnPrimary")
        btn_upload.clicked.connect(self._upload_images)
        upload_layout.addWidget(btn_upload, alignment=Qt.AlignCenter)
        
        layout.addWidget(upload_frame)
        
        # Progress
        self.detect_progress = QProgressBar()
        self.detect_progress.hide()
        layout.addWidget(self.detect_progress)
        
        # Results preview - RESPONSIVE: Expands vertically
        self.preview_label = QLabel()
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setMinimumHeight(200)  # Qt sizing instead of CSS
        self.preview_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.preview_label.setStyleSheet("background: #0d1b2a; border-radius: 8px;")
        layout.addWidget(self.preview_label, 1)  # Stretch factor 1
        
        # Results summary
        self.result_summary = QLabel("لم يتم تحليل أي صور بعد")
        self.result_summary.setStyleSheet("color: #888; padding: 10px;")
        layout.addWidget(self.result_summary)
        
        return page
    
    def _create_history_page(self) -> QWidget:
        """Create the violation history page."""
        page = QWidget()
        layout = QVBoxLayout(page)
        
        # Filter bar
        filter_bar = QHBoxLayout()
        filter_bar.addWidget(QLabel("الفترة:"))
        
        for text in ["اليوم", "هذا الأسبوع", "هذا الشهر", "الكل"]:
            btn = QPushButton(text)
            btn.setStyleSheet("""
                QPushButton {
                    background: #1a1a2e;
                    border: 1px solid #333;
                    padding: 5px 10px;
                    color: #888;
                    border-radius: 4px;
                }
                QPushButton:hover { background: #252545; }
            """)
            filter_bar.addWidget(btn)
        
        filter_bar.addStretch()
        
        btn_export = QPushButton("Export PDF")
        filter_bar.addWidget(btn_export)
        
        layout.addLayout(filter_bar)
        
        # Table
        self.history_table = QTableWidget()
        self.history_table.setColumnCount(6)
        self.history_table.setHorizontalHeaderLabels([
            "التاريخ", "الوقت", "نوع المخالفة", "المشروع", "الثقة", "الحالة"
        ])
        self.history_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.history_table.setStyleSheet("""
            QTableWidget {
                background: #1a1a2e;
                gridline-color: #333;
            }
            QHeaderView::section {
                background: #16213e;
                padding: 8px;
                border: none;
            }
        """)
        layout.addWidget(self.history_table)
        
        # Stats
        stats_frame = QFrame()
        stats_layout = QHBoxLayout(stats_frame)
        
        for label, value, color in [
            ("إجمالي المخالفات", "0", "#ef4444"),
            ("بدون خوذة", "0", "#f97316"),
            ("بدون سترة", "0", "#eab308"),
            ("تم الحل", "0", "#22c55e")
        ]:
            card = self._stat_card(label, value, color)
            stats_layout.addWidget(card)
        
        layout.addWidget(stats_frame)
        
        return page
    
    def _create_camera_page(self) -> QWidget:
        """Create the live camera page."""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setAlignment(Qt.AlignCenter)
        
        # Camera preview placeholder - RESPONSIVE: Expands to fill
        camera_frame = QFrame()
        camera_frame.setMinimumHeight(300)  # Qt sizing instead of CSS
        camera_frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        camera_frame.setStyleSheet("""
            QFrame {
                background: #0d1b2a;
                border-radius: 10px;
            }
        """)
        camera_layout = QVBoxLayout(camera_frame)
        camera_layout.setAlignment(Qt.AlignCenter)
        
        icon = QLabel("[Camera]")
        icon.setStyleSheet("font-size: 24px; color: #3A86FF; font-weight: bold;")
        icon.setAlignment(Qt.AlignCenter)
        camera_layout.addWidget(icon)
        
        self.camera_status = QLabel("الكاميرا غير متصلة")
        self.camera_status.setStyleSheet("color: #888; font-size: 14px;")
        self.camera_status.setAlignment(Qt.AlignCenter)
        camera_layout.addWidget(self.camera_status)
        
        self.camera_label = QLabel()
        self.camera_label.setAlignment(Qt.AlignCenter)
        camera_layout.addWidget(self.camera_label)
        
        layout.addWidget(camera_frame)
        
        # Controls
        controls = QHBoxLayout()
        
        self.btn_start_camera = QPushButton("Start Camera")
        self.btn_start_camera.setObjectName("BtnSuccess")
        self.btn_start_camera.clicked.connect(self._toggle_camera)
        controls.addWidget(self.btn_start_camera)
        
        self.btn_stop_camera = QPushButton("Stop")
        self.btn_stop_camera.setObjectName("BtnDanger")
        self.btn_stop_camera.setEnabled(False)
        self.btn_stop_camera.clicked.connect(self._stop_camera)
        controls.addWidget(self.btn_stop_camera)
        
        layout.addLayout(controls)
        
        # Live stats
        self.live_stats = QLabel("المخالفات المكتشفة: 0")
        self.live_stats.setStyleSheet("color: #888; padding: 10px;")
        layout.addWidget(self.live_stats)
        
        return page
    
    def _stat_card(self, label: str, value: str, color: str) -> QFrame:
        """Create a stat card."""
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background: #1a1a2e;
                border-radius: 8px;
                border-left: 4px solid {color};
                padding: 10px;
            }}
        """)
        layout = QVBoxLayout(card)
        
        val_label = QLabel(value)
        val_label.setStyleSheet(f"color: {color}; font-size: 24px; font-weight: bold;")
        layout.addWidget(val_label)
        
        text_label = QLabel(label)
        text_label.setStyleSheet("color: #888; font-size: 12px;")
        layout.addWidget(text_label)
        
        return card
    
    def _upload_images(self):
        """Upload images for detection."""
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "تحميل صور الموقع",
            "",
            "Images (*.jpg *.jpeg *.png *.bmp);;All Files (*)"
        )
        
        if paths:
            self._analyze_images(paths)
    
    def _analyze_images(self, paths: list):
        """Analyze uploaded images."""
        self.detect_progress.setRange(0, len(paths))
        self.detect_progress.setValue(0)
        self.detect_progress.show()
        
        try:
            from ai.vision.safety_worker import SafetyAnalyzer
            
            if not self.analyzer:
                self.analyzer = SafetyAnalyzer()
            
            self.violation_count = 0
            
            def on_result(result):
                self.violation_count += len(result.violations)
                self.detect_progress.setValue(self.detect_progress.value() + 1)
                
                # Show preview
                if result.annotated_image is not None:
                    self._show_preview(result.annotated_image)
            
            def on_complete(total, violations):
                self.detect_progress.hide()
                self.result_summary.setText(
                    f"تم تحليل {total} صور | تم اكتشاف {violations} مخالفات"
                )
                if violations > 0:
                    self.result_summary.setStyleSheet("color: #ef4444; padding: 10px;")
                else:
                    self.result_summary.setStyleSheet("color: #22c55e; padding: 10px;")
            
            self.analyzer.analyze_images(paths, on_result, on_complete)
            
        except ImportError:
            self.detect_progress.hide()
            self.result_summary.setText("خطأ: مكتبة الرؤية الحاسوبية غير مثبتة")
    
    def _show_preview(self, image):
        """Show image preview."""
        try:
            import cv2
            import numpy as np
            
            # Convert BGR to RGB
            if len(image.shape) == 3:
                image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            
            h, w, ch = image.shape
            bytes_per_line = ch * w
            
            q_img = QImage(image.data, w, h, bytes_per_line, QImage.Format_RGB888)
            pixmap = QPixmap.fromImage(q_img).scaled(
                600, 400, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            self.preview_label.setPixmap(pixmap)
        except Exception as e:
            print(f"Preview error: {e}")
    
    def _toggle_camera(self):
        """Start camera feed."""
        try:
            from ai.vision.safety_worker import SafetyAnalyzer
            
            if not self.analyzer:
                self.analyzer = SafetyAnalyzer()
            
            self.camera_violations = 0
            
            def on_frame(frame, violations):
                self.camera_violations += len(violations)
                self.live_stats.setText(f"المخالفات المكتشفة: {self.camera_violations}")
                self._show_camera_frame(frame)
            
            self.camera_worker = self.analyzer.start_camera(0, on_frame)
            
            self.btn_start_camera.setEnabled(False)
            self.btn_stop_camera.setEnabled(True)
            self.camera_status.setText("الكاميرا تعمل...")
            
        except Exception as e:
            self.camera_status.setText(f"خطأ: {str(e)}")
    
    def _stop_camera(self):
        """Stop camera feed."""
        if hasattr(self, 'camera_worker'):
            self.camera_worker.stop()
        
        self.btn_start_camera.setEnabled(True)
        self.btn_stop_camera.setEnabled(False)
        self.camera_status.setText("الكاميرا متوقفة")
    
    def _show_camera_frame(self, frame):
        """Display camera frame."""
        try:
            import cv2
            
            if len(frame.shape) == 3:
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            h, w, ch = frame.shape
            q_img = QImage(frame.data, w, h, ch * w, QImage.Format_RGB888)
            pixmap = QPixmap.fromImage(q_img).scaled(
                640, 480, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            self.camera_label.setPixmap(pixmap)
        except Exception:
            pass
    
    def load_history(self, violations: list):
        """Load violation history into table."""
        self.history_table.setRowCount(len(violations))
        
        for row, v in enumerate(violations):
            self.history_table.setItem(row, 0, QTableWidgetItem(v.get("date", "-")))
            self.history_table.setItem(row, 1, QTableWidgetItem(v.get("time", "-")))
            self.history_table.setItem(row, 2, QTableWidgetItem(v.get("type", "-")))
            self.history_table.setItem(row, 3, QTableWidgetItem(v.get("project", "-")))
            self.history_table.setItem(row, 4, QTableWidgetItem(f"{v.get('confidence', 0):.0%}"))
            
            status = "تم الحل" if v.get("resolved") else "مفتوح"
            status_item = QTableWidgetItem(status)
            status_item.setForeground(QColor("#22c55e" if v.get("resolved") else "#ef4444"))
            self.history_table.setItem(row, 5, status_item)
