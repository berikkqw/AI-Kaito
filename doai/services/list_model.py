"""Keep delegates alive while timers tick and streaming text changes."""
import copy
from PySide6.QtCore import QAbstractListModel,QModelIndex,Qt
class ListModel(QAbstractListModel):
    Role=Qt.UserRole+1
    def __init__(self,parent=None):super().__init__(parent);self.rows=[]
    def roleNames(self):return {self.Role:b'modelData'}
    def rowCount(self,parent=QModelIndex()):return 0 if parent.isValid() else len(self.rows)
    def data(self,index,role=Qt.DisplayRole):return self.rows[index.row()] if index.isValid() and role==self.Role else None
    def sync(self,rows):
        if len(rows)<len(self.rows):
            self.beginResetModel();self.rows=copy.deepcopy(rows);self.endResetModel();return
        count=len(self.rows)
        for index in range(count):
            if rows[index]!=self.rows[index]:
                self.rows[index]=copy.deepcopy(rows[index]);self.dataChanged.emit(self.index(index),self.index(index),[self.Role])
        if len(rows)>count:
            self.beginInsertRows(QModelIndex(),count,len(rows)-1);self.rows.extend(copy.deepcopy(rows[count:]));self.endInsertRows()
