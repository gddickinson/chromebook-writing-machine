"""In-window lists for the reader (pop-up windows are misplaced by the cage kiosk, so these are drawn
inside the main window): the title suggestions under the search box, and the Contents panel.

ListPanel(parent, on_choose): show_items([(text, data, indent)], rect), move(+1/-1), current(), hide().
"""
from PyQt6.QtCore import QSize, Qt
from PyQt6.QtWidgets import QListWidget, QListWidgetItem

ROW_H = 50


class ListPanel(QListWidget):
    def __init__(self, parent, on_choose):
        super().__init__(parent)
        self.on_choose = on_choose
        self.setObjectName("panel")
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)          # typing stays in the search box
        self.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.itemClicked.connect(lambda item: self.on_choose(item.data(Qt.ItemDataRole.UserRole)))
        self.hide()

    def show_items(self, entries, x, y, width, max_height):
        """entries: [(text, data, indent_level)]."""
        self.clear()
        for text, data, indent in entries:
            item = QListWidgetItem(("      " * indent) + text)
            item.setData(Qt.ItemDataRole.UserRole, data)
            item.setSizeHint(QSize(width - 20, ROW_H))
            self.addItem(item)
        self.setGeometry(x, y, width, min(max_height, ROW_H * len(entries) + 20))
        self.setCurrentRow(-1)
        self.show()
        self.raise_()

    def move_selection(self, step):
        if self.isVisible() and self.count():
            self.setCurrentRow(max(0, min(self.count() - 1, self.currentRow() + step)))

    def current(self):
        item = self.currentItem() if self.currentRow() >= 0 else None
        return item.data(Qt.ItemDataRole.UserRole) if item else None
