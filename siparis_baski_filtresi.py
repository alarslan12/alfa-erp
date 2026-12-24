"""ERP-only print-variant filtering. Never mutate order rows."""

def billed_pages(pages, half=False):
    """Round per physical book, not after summing copies."""
    return (pages + 1) // 2 if half else pages


def print_matches(item, kind='all', pending=None):
    if kind != 'all' and str(item.get('tur','SB')).upper() != kind:
        return False
    try:
        amount = int(item.get('adet',0) or 0)
        return amount > 0 and (pending is None or int(item.get(pending,0) or 0) < amount)
    except (TypeError,ValueError):
        return False


def filtered_group(group, kind='all'):
    if kind == 'all':
        return group
    key = kind.lower()
    result = dict(group)
    other = 'rnk' if key == 'sb' else 'sb'
    for suffix in ('','_hazir','_koli'):
        result[other+suffix] = 0
    result['adet'] = group.get(key,0)
    result['hazir'] = group.get(key+'_hazir',0)
    result['koli'] = group.get(key+'_koli',0)
    result['sayfa_toplam'] = result['adet'] * group.get('sayfa_birim',0)
    result['hazir_sayfa'] = (result['adet']-result['hazir'])*group.get('sayfa_birim',0)
    return result


def order_date(order, mode='created'):
    field = 'tamamlanma_tarihi' if mode=='completed' else 'tarih'
    return str(order.get(field) or '')[:10]


PRINT_LABELS = (('Tüm baskılar','all'),('⚫ SİYAH-BEYAZ','SB'),('🎨 RENKLİ','RNK'))


def print_filter_combo(db, parent, key):
    from pathlib import Path
    from PySide6.QtCore import QSettings
    from temali_combo import AlfaTemaliCombo

    class PrintFilterCombo(AlfaTemaliCombo):
        def __init__(self, parent):
            super().__init__(parent)
            self._settings=QSettings(str(Path(db.sepet_dosyasi).parent/'erp_view_preferences.ini'),
                                     QSettings.Format.IniFormat,self)
            self._settings_key=key
            self.setObjectName('OrderFilter')
            for label,value in PRINT_LABELS:
                self.addItem(label,value)
            self.setCurrentIndex(max(0,self.findData(self._settings.value(key,'all'))))
            self.currentIndexChanged.connect(self._remember)

        def _remember(self, _):
            self._settings.setValue(self._settings_key,self.currentData())
            self._settings.sync()

    return PrintFilterCombo(parent)


def print_filter_buttons(db, parent, key):
    """Click-to-select filter, with the same selection API as the combo."""
    from pathlib import Path
    from PySide6.QtCore import QSettings, Signal
    from PySide6.QtWidgets import QWidget, QHBoxLayout, QPushButton, QButtonGroup

    class PrintFilterButtons(QWidget):
        currentIndexChanged=Signal(int)

        def __init__(self,parent):
            super().__init__(parent)
            self.setObjectName('TrackPrintFilters')
            self._settings=QSettings(str(Path(db.sepet_dosyasi).parent/'erp_view_preferences.ini'),
                                     QSettings.Format.IniFormat,self)
            self._key=key
            self._index=max(0,self.findData(self._settings.value(key,'all')))
            self.group=QButtonGroup(self)
            self.group.setExclusive(True)
            layout=QHBoxLayout(self)
            layout.setContentsMargins(0,0,0,0)
            layout.setSpacing(3)
            self.buttons={}
            for i,(label,value) in enumerate(PRINT_LABELS):
                control=QPushButton(('Tümü','⚫ Siyah-Beyaz','🎨 Renkli')[i],self)
                control.setObjectName('TrackPrintFilter')
                control.setAccessibleName(label)
                control.setToolTip(label)
                control.setCheckable(True)
                control.setFixedHeight(28)
                self.buttons[value]=control
                self.group.addButton(control,i)
                layout.addWidget(control,1)
            self.group.button(self._index).setChecked(True)
            self.group.idClicked.connect(self.setCurrentIndex)

        def findData(self,value):
            return next((i for i,(_,kind) in enumerate(PRINT_LABELS) if kind==value),-1)

        def currentData(self):
            return PRINT_LABELS[self._index][1]

        def currentIndex(self):
            return self._index

        def setCurrentIndex(self,index):
            if not 0<=index<len(PRINT_LABELS):
                return
            self.group.button(index).setChecked(True)
            if self._index==index:
                return
            self._index=index
            self._settings.setValue(self._key,self.currentData())
            self._settings.sync()
            self.currentIndexChanged.emit(index)

    return PrintFilterButtons(parent)
