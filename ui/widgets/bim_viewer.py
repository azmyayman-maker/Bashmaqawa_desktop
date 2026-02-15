"""
BIM Viewer Widget - OpenGL-based IFC model viewer.
Supports rotation, zoom, and element selection for Building Information Models.
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QFileDialog, QSplitter, QTreeWidget, QTreeWidgetItem,
    QSlider, QGroupBox
)
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QColor
import os
import math


class BIMViewer(QWidget):
    """
    3D IFC Model Viewer widget.
    Embeds an OpenGL view for rendering BIM models with interactive controls.
    """
    
    model_loaded = Signal(str)  # Emits filepath when model loads
    element_selected = Signal(dict)  # Emits element info when clicked
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.ifc_file = None
        self.model_data = None
        self._opengl_available = False
        self._ifcopenshell_available = False
        
        self._check_dependencies()
        self.init_ui()
    
    def _check_dependencies(self):
        """Check availability of OpenGL and IfcOpenShell."""
        try:
            from PySide6.QtOpenGLWidgets import QOpenGLWidget
            from OpenGL.GL import glClear
            self._opengl_available = True
        except ImportError:
            print("[BIMViewer] PyOpenGL not installed. Run: pip install PyOpenGL")
        
        try:
            import ifcopenshell
            self._ifcopenshell_available = True
        except ImportError:
            print("[BIMViewer] IfcOpenShell not installed. Run: pip install ifcopenshell")
    
    def init_ui(self):
        """Initialize the viewer UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Toolbar
        toolbar = self._create_toolbar()
        layout.addWidget(toolbar)
        
        # Main content: 3D view + info panel
        splitter = QSplitter(Qt.Horizontal)
        
        # 3D Viewer
        if self._opengl_available:
            self.gl_widget = BIMGLWidget(self)
        else:
            self.gl_widget = self._create_fallback_view()
        splitter.addWidget(self.gl_widget)
        
        # Info Panel
        info_panel = self._create_info_panel()
        splitter.addWidget(info_panel)
        
        splitter.setSizes([700, 300])
        layout.addWidget(splitter)
        
        # Status bar
        self.status_label = QLabel("No model loaded")
        self.status_label.setStyleSheet("color: #888; padding: 5px;")
        layout.addWidget(self.status_label)
    
    def _create_toolbar(self) -> QFrame:
        """Create the toolbar with controls."""
        toolbar = QFrame()
        toolbar.setObjectName("BIMToolbar")
        toolbar_layout = QHBoxLayout(toolbar)
        toolbar_layout.setContentsMargins(10, 5, 10, 5)
        
        # Load button
        btn_load = QPushButton("📂 تحميل نموذج IFC")
        btn_load.clicked.connect(self.load_model_dialog)
        toolbar_layout.addWidget(btn_load)
        
        toolbar_layout.addStretch()
        
        # View controls
        btn_reset = QPushButton("🔄 إعادة تعيين العرض")
        btn_reset.clicked.connect(self.reset_view)
        toolbar_layout.addWidget(btn_reset)
        
        btn_top = QPushButton("⬆ من أعلى")
        btn_top.clicked.connect(lambda: self.set_view('top'))
        toolbar_layout.addWidget(btn_top)
        
        btn_front = QPushButton("⬅ أمامي")
        btn_front.clicked.connect(lambda: self.set_view('front'))
        toolbar_layout.addWidget(btn_front)
        
        btn_iso = QPushButton("📐 متساوي")
        btn_iso.clicked.connect(lambda: self.set_view('isometric'))
        toolbar_layout.addWidget(btn_iso)
        
        return toolbar
    
    def _create_info_panel(self) -> QFrame:
        """Create the info panel showing element details."""
        panel = QFrame()
        panel.setObjectName("BIMInfoPanel")
        panel.setMinimumWidth(250)
        layout = QVBoxLayout(panel)
        
        # Element tree
        tree_group = QGroupBox("عناصر النموذج")
        tree_layout = QVBoxLayout(tree_group)
        
        self.element_tree = QTreeWidget()
        self.element_tree.setHeaderLabels(["العنصر", "النوع"])
        self.element_tree.itemClicked.connect(self._on_element_clicked)
        tree_layout.addWidget(self.element_tree)
        
        layout.addWidget(tree_group)
        
        # Properties
        props_group = QGroupBox("خصائص العنصر")
        props_layout = QVBoxLayout(props_group)
        
        self.props_labels = {}
        for prop in ["Name", "Type", "Material", "Volume", "Area"]:
            lbl = QLabel(f"{prop}: -")
            self.props_labels[prop] = lbl
            props_layout.addWidget(lbl)
        
        layout.addWidget(props_group)
        
        return panel
    
    def _create_fallback_view(self) -> QFrame:
        """Create a fallback view when OpenGL is not available."""
        frame = QFrame()
        frame.setStyleSheet("background: #1a1a2e; border-radius: 8px;")
        layout = QVBoxLayout(frame)
        layout.setAlignment(Qt.AlignCenter)
        
        icon_label = QLabel("🏗️")
        icon_label.setStyleSheet("font-size: 64px;")
        icon_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(icon_label)
        
        msg_label = QLabel("OpenGL غير متوفر\n\nقم بتثبيت PyOpenGL:\npip install PyOpenGL PyOpenGL_accelerate")
        msg_label.setStyleSheet("color: #fff; font-size: 14px;")
        msg_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(msg_label)
        
        return frame
    
    def load_model_dialog(self):
        """Show file dialog to load IFC model."""
        path, _ = QFileDialog.getOpenFileName(
            self,
            "تحميل نموذج BIM",
            "",
            "IFC Files (*.ifc);;All Files (*)"
        )
        if path:
            self.load_model(path)
    
    def load_model(self, filepath: str):
        """
        Load an IFC model file.
        
        Args:
            filepath: Path to the IFC file
        """
        if not os.path.exists(filepath):
            self.status_label.setText(f"ملف غير موجود: {filepath}")
            return
        
        if not self._ifcopenshell_available:
            self.status_label.setText("IfcOpenShell غير مثبت - لا يمكن تحميل الملف")
            return
        
        try:
            import ifcopenshell
            
            self.status_label.setText("جاري تحميل النموذج...")
            
            self.ifc_file = ifcopenshell.open(filepath)
            
            # Extract model data
            self._extract_model_data()
            
            # Update element tree
            self._populate_element_tree()
            
            # Render if OpenGL available
            if self._opengl_available and hasattr(self.gl_widget, 'load_geometry'):
                self.gl_widget.load_geometry(self.model_data)
            
            self.status_label.setText(f"تم تحميل: {os.path.basename(filepath)}")
            self.model_loaded.emit(filepath)
            
        except Exception as e:
            self.status_label.setText(f"خطأ في التحميل: {str(e)}")
    
    def _extract_model_data(self):
        """Extract geometry and metadata from IFC file."""
        if not self.ifc_file:
            return
        
        import ifcopenshell
        import ifcopenshell.geom
        
        self.model_data = {
            "elements": [],
            "meshes": [],
            "bounds": {"min": [0, 0, 0], "max": [0, 0, 0]}
        }
        
        settings = ifcopenshell.geom.settings()
        settings.set(settings.USE_WORLD_COORDS, True)
        
        for product in self.ifc_file.by_type("IfcProduct"):
            if product.Representation:
                try:
                    shape = ifcopenshell.geom.create_shape(settings, product)
                    
                    element = {
                        "id": product.id(),
                        "name": product.Name or "Unnamed",
                        "type": product.is_a(),
                        "geometry": shape.geometry
                    }
                    
                    self.model_data["elements"].append(element)
                    
                except Exception:
                    pass  # Some elements may not have geometry
    
    def _populate_element_tree(self):
        """Populate the element tree from model data."""
        self.element_tree.clear()
        
        if not self.model_data:
            return
        
        # Group by type
        by_type = {}
        for elem in self.model_data["elements"]:
            elem_type = elem["type"]
            if elem_type not in by_type:
                by_type[elem_type] = []
            by_type[elem_type].append(elem)
        
        for elem_type, elements in by_type.items():
            type_item = QTreeWidgetItem([elem_type, f"({len(elements)})"])
            self.element_tree.addTopLevelItem(type_item)
            
            for elem in elements[:50]:  # Limit for performance
                child = QTreeWidgetItem([elem["name"], ""])
                child.setData(0, Qt.UserRole, elem)
                type_item.addChild(child)
    
    def _on_element_clicked(self, item, column):
        """Handle element selection."""
        elem = item.data(0, Qt.UserRole)
        if elem:
            self._update_properties(elem)
            self.element_selected.emit(elem)
            
            if self._opengl_available and hasattr(self.gl_widget, 'highlight_element'):
                self.gl_widget.highlight_element(elem["id"])
    
    def _update_properties(self, elem: dict):
        """Update the properties panel."""
        self.props_labels["Name"].setText(f"الاسم: {elem.get('name', '-')}")
        self.props_labels["Type"].setText(f"النوع: {elem.get('type', '-')}")
        self.props_labels["Material"].setText("المادة: -")
        self.props_labels["Volume"].setText("الحجم: -")
        self.props_labels["Area"].setText("المساحة: -")
    
    def reset_view(self):
        """Reset the 3D view to default."""
        if self._opengl_available and hasattr(self.gl_widget, 'reset_view'):
            self.gl_widget.reset_view()
    
    def set_view(self, view_name: str):
        """Set a predefined view angle."""
        if self._opengl_available and hasattr(self.gl_widget, 'set_view'):
            self.gl_widget.set_view(view_name)


class BIMGLWidget(QWidget):
    """
    OpenGL widget for rendering 3D BIM geometry.
    Uses QOpenGLWidget for hardware-accelerated rendering.
    """
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.rotation = [30, 45, 0]  # x, y, z rotation angles
        self.zoom = 1.0
        self.pan = [0, 0]
        self.meshes = []
        self.highlighted_id = None
        
        # Mouse tracking
        self.last_mouse_pos = None
        self.setMouseTracking(True)
        
        self._init_gl_widget()
    
    def _init_gl_widget(self):
        """Initialize the actual OpenGL widget."""
        try:
            from PySide6.QtOpenGLWidgets import QOpenGLWidget
            layout = QVBoxLayout(self)
            layout.setContentsMargins(0, 0, 0, 0)
            
            self._gl = _BIMOpenGLWidget(self)
            layout.addWidget(self._gl)
        except ImportError:
            # Fallback if OpenGL not available
            pass
    
    def load_geometry(self, model_data: dict):
        """Load geometry from model data."""
        if model_data and "elements" in model_data:
            self.meshes = []
            for elem in model_data["elements"]:
                if "geometry" in elem:
                    self.meshes.append({
                        "id": elem["id"],
                        "verts": list(elem["geometry"].verts),
                        "faces": list(elem["geometry"].faces)
                    })
            
            if hasattr(self, '_gl'):
                self._gl.meshes = self.meshes
                self._gl.update()
    
    def highlight_element(self, elem_id: int):
        """Highlight a specific element."""
        self.highlighted_id = elem_id
        if hasattr(self, '_gl'):
            self._gl.highlighted_id = elem_id
            self._gl.update()
    
    def reset_view(self):
        """Reset view to default."""
        self.rotation = [30, 45, 0]
        self.zoom = 1.0
        self.pan = [0, 0]
        if hasattr(self, '_gl'):
            self._gl.rotation = self.rotation.copy()
            self._gl.zoom = self.zoom
            self._gl.update()
    
    def set_view(self, view_name: str):
        """Set predefined view."""
        views = {
            'top': [90, 0, 0],
            'front': [0, 0, 0],
            'side': [0, 90, 0],
            'isometric': [35, 45, 0]
        }
        if view_name in views:
            self.rotation = views[view_name].copy()
            if hasattr(self, '_gl'):
                self._gl.rotation = self.rotation.copy()
                self._gl.update()


class _BIMOpenGLWidget:
    """
    Actual OpenGL widget implementation.
    Only imported when OpenGL is available.
    """
    
    def __new__(cls, *args, **kwargs):
        try:
            from PySide6.QtOpenGLWidgets import QOpenGLWidget
            
            class GLWidget(QOpenGLWidget):
                def __init__(self, parent=None):
                    super().__init__(parent)
                    self.rotation = [30, 45, 0]
                    self.zoom = 1.0
                    self.meshes = []
                    self.highlighted_id = None
                    self.last_pos = None
                
                def initializeGL(self):
                    from OpenGL.GL import (
                        glClearColor, glEnable, GL_DEPTH_TEST,
                        GL_LIGHTING, GL_LIGHT0, GL_COLOR_MATERIAL
                    )
                    glClearColor(0.12, 0.12, 0.18, 1.0)
                    glEnable(GL_DEPTH_TEST)
                    glEnable(GL_LIGHTING)
                    glEnable(GL_LIGHT0)
                    glEnable(GL_COLOR_MATERIAL)
                
                def resizeGL(self, w, h):
                    from OpenGL.GL import glViewport, glMatrixMode, glLoadIdentity
                    from OpenGL.GL import GL_PROJECTION, GL_MODELVIEW
                    from OpenGL.GLU import gluPerspective
                    
                    glViewport(0, 0, w, h)
                    glMatrixMode(GL_PROJECTION)
                    glLoadIdentity()
                    gluPerspective(45, w / h if h else 1, 0.1, 1000)
                    glMatrixMode(GL_MODELVIEW)
                
                def paintGL(self):
                    from OpenGL.GL import (
                        glClear, GL_COLOR_BUFFER_BIT, GL_DEPTH_BUFFER_BIT,
                        glLoadIdentity, glTranslatef, glRotatef, glScalef,
                        glBegin, glEnd, glVertex3f, glColor3f,
                        GL_TRIANGLES, GL_LINES
                    )
                    
                    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
                    glLoadIdentity()
                    
                    # Camera
                    glTranslatef(0, 0, -5 / self.zoom)
                    glRotatef(self.rotation[0], 1, 0, 0)
                    glRotatef(self.rotation[1], 0, 1, 0)
                    glRotatef(self.rotation[2], 0, 0, 1)
                    
                    # Draw meshes
                    for mesh in self.meshes:
                        is_highlighted = mesh["id"] == self.highlighted_id
                        
                        if is_highlighted:
                            glColor3f(1.0, 0.5, 0.0)  # Orange highlight
                        else:
                            glColor3f(0.7, 0.7, 0.8)  # Gray
                        
                        verts = mesh["verts"]
                        faces = mesh["faces"]
                        
                        glBegin(GL_TRIANGLES)
                        for i in range(0, len(faces), 3):
                            for j in range(3):
                                idx = faces[i + j] * 3
                                if idx + 2 < len(verts):
                                    # Scale down for visibility
                                    glVertex3f(
                                        verts[idx] / 1000,
                                        verts[idx + 1] / 1000,
                                        verts[idx + 2] / 1000
                                    )
                        glEnd()
                    
                    # Draw grid if no meshes
                    if not self.meshes:
                        glColor3f(0.3, 0.3, 0.4)
                        glBegin(GL_LINES)
                        for i in range(-10, 11):
                            glVertex3f(i, 0, -10)
                            glVertex3f(i, 0, 10)
                            glVertex3f(-10, 0, i)
                            glVertex3f(10, 0, i)
                        glEnd()
                
                def mousePressEvent(self, event):
                    self.last_pos = event.position()
                
                def mouseMoveEvent(self, event):
                    if self.last_pos:
                        dx = event.position().x() - self.last_pos.x()
                        dy = event.position().y() - self.last_pos.y()
                        
                        if event.buttons() & Qt.LeftButton:
                            self.rotation[0] += dy * 0.5
                            self.rotation[1] += dx * 0.5
                            self.update()
                        
                        self.last_pos = event.position()
                
                def wheelEvent(self, event):
                    delta = event.angleDelta().y()
                    self.zoom *= 1.1 if delta > 0 else 0.9
                    self.zoom = max(0.1, min(10.0, self.zoom))
                    self.update()
            
            return GLWidget(*args, **kwargs)
            
        except ImportError:
            # Return a placeholder widget if OpenGL not available
            return QLabel("OpenGL not available")
