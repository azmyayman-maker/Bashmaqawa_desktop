from PySide6.QtCore import QObject, Signal

class BaseViewModel(QObject):
    """
    Base class for all ViewModels.
    Implements standard signal notification pattern.
    """
    state_changed = Signal(str, object)  # property_name, new_value
    error_occurred = Signal(str)         # error_message

    def __init__(self):
        super().__init__()
        self._is_busy = False

    @property
    def is_busy(self):
        return self._is_busy

    @is_busy.setter
    def is_busy(self, value):
        self._is_busy = value
        self.state_changed.emit("is_busy", value)

    def notify(self, property_name, value):
        self.state_changed.emit(property_name, value)
