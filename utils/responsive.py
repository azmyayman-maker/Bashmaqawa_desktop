"""
Responsive UI Utilities for PyQt6/PySide6.
Provides mixins and helpers for creating adaptive, scalable interfaces.
"""
from PySide6.QtWidgets import QWidget, QSizePolicy, QApplication
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtCore import Qt


class ResponsiveMixin:
    """
    Mixin class providing responsive UI utilities.
    Inherit from this alongside QWidget to gain responsive capabilities.
    
    Usage:
        class MyWidget(QWidget, ResponsiveMixin):
            def __init__(self):
                super().__init__()
                self.setup_responsive()
    """
    
    # Base DPI for scaling calculations (96 is Windows default)
    BASE_DPI = 96
    
    # Minimum card width for flow layout calculations
    MIN_CARD_WIDTH = 250
    
    def setup_responsive(self):
        """Initialize responsive features for the widget."""
        # Store base font size for scaling
        self._base_font_size = 12
    
    def get_dpi_scale(self) -> float:
        """Get current DPI scale factor relative to base."""
        screen = QApplication.primaryScreen()
        if screen:
            return screen.logicalDotsPerInch() / self.BASE_DPI
        return 1.0
    
    def get_scaled_font(self, base_size: int = 12, bold: bool = False) -> QFont:
        """
        Get a font scaled according to current DPI.
        
        Args:
            base_size: Base font size at 96 DPI
            bold: Whether the font should be bold
            
        Returns:
            QFont scaled appropriately
        """
        scale = self.get_dpi_scale()
        scaled_size = int(base_size * scale)
        
        font = QFont()
        font.setPointSize(max(8, scaled_size))  # Minimum 8pt for readability
        if bold:
            font.setBold(True)
        return font
    
    def get_scaled_size(self, base_size: int) -> int:
        """
        Scale a pixel value according to DPI.
        
        Args:
            base_size: Base size in pixels at 96 DPI
            
        Returns:
            Scaled size in pixels
        """
        return int(base_size * self.get_dpi_scale())
    
    @staticmethod
    def setup_expanding_policy(widget: QWidget, horizontal: bool = True, vertical: bool = True):
        """
        Configure a widget to expand in specified directions.
        
        Args:
            widget: The widget to configure
            horizontal: Whether to expand horizontally
            vertical: Whether to expand vertically
        """
        h_policy = QSizePolicy.Policy.Expanding if horizontal else QSizePolicy.Policy.Preferred
        v_policy = QSizePolicy.Policy.Expanding if vertical else QSizePolicy.Policy.Preferred
        widget.setSizePolicy(h_policy, v_policy)
    
    @staticmethod
    def setup_fixed_policy(widget: QWidget, horizontal: bool = False, vertical: bool = True):
        """
        Configure a widget with fixed sizing in specified directions.
        
        Args:
            widget: The widget to configure
            horizontal: Whether to fix horizontal size
            vertical: Whether to fix vertical size
        """
        h_policy = QSizePolicy.Policy.Fixed if horizontal else QSizePolicy.Policy.Expanding
        v_policy = QSizePolicy.Policy.Fixed if vertical else QSizePolicy.Policy.Expanding
        widget.setSizePolicy(h_policy, v_policy)
    
    @staticmethod
    def setup_preferred_policy(widget: QWidget):
        """
        Configure a widget with preferred sizing (takes hint but can shrink/grow).
        
        Args:
            widget: The widget to configure
        """
        widget.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
    
    @staticmethod
    def calculate_grid_columns(available_width: int, min_card_width: int = 250, max_columns: int = 6) -> int:
        """
        Calculate optimal number of columns for a grid layout.
        
        Args:
            available_width: Total available width in pixels
            min_card_width: Minimum width each card should have
            max_columns: Maximum number of columns allowed
            
        Returns:
            Optimal number of columns (minimum 1)
        """
        columns = max(1, available_width // min_card_width)
        return min(columns, max_columns)
    
    @staticmethod
    def apply_minimum_touch_size(widget: QWidget, min_height: int = 44):
        """
        Apply minimum touch-friendly size to interactive widgets.
        Per Apple HIG, minimum touch target is 44pt.
        
        Args:
            widget: The widget to configure
            min_height: Minimum height in pixels (default 44 for touch)
        """
        widget.setMinimumHeight(min_height)


class FlowLayoutHelper:
    """
    Helper for implementing flow/wrap layouts that adapt to container width.
    Use this in resizeEvent to dynamically adjust grid columns.
    """
    
    def __init__(self, min_item_width: int = 250, spacing: int = 16):
        """
        Initialize flow layout helper.
        
        Args:
            min_item_width: Minimum width for each item
            spacing: Spacing between items
        """
        self.min_item_width = min_item_width
        self.spacing = spacing
        self._last_columns = -1
    
    def get_columns_for_width(self, width: int, max_columns: int = 6) -> int:
        """
        Calculate columns for given width.
        
        Args:
            width: Available container width
            max_columns: Maximum columns to return
            
        Returns:
            Number of columns to use
        """
        usable_width = width - self.spacing  # Account for margins
        columns = max(1, (usable_width + self.spacing) // (self.min_item_width + self.spacing))
        return min(columns, max_columns)
    
    def should_relayout(self, width: int, max_columns: int = 6) -> bool:
        """
        Check if layout needs to be recalculated.
        
        Args:
            width: Current container width
            max_columns: Maximum columns allowed
            
        Returns:
            True if column count has changed
        """
        new_columns = self.get_columns_for_width(width, max_columns)
        if new_columns != self._last_columns:
            self._last_columns = new_columns
            return True
        return False


# Convenience functions for common patterns

def make_expanding(widget: QWidget) -> QWidget:
    """Apply expanding policy and return widget for chaining."""
    ResponsiveMixin.setup_expanding_policy(widget)
    return widget


def make_fixed_height(widget: QWidget, height: int = None) -> QWidget:
    """Apply fixed vertical policy and optional height."""
    ResponsiveMixin.setup_fixed_policy(widget, horizontal=False, vertical=True)
    if height:
        widget.setFixedHeight(height)
    return widget


def make_min_touch_target(widget: QWidget) -> QWidget:
    """Apply minimum touch-friendly sizing."""
    ResponsiveMixin.apply_minimum_touch_size(widget)
    return widget
