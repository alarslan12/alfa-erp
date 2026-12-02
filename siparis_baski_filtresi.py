"""ERP-only print-variant filtering. Never mutate order rows."""
def print_matches(item, kind='all', pending=None):
    if kind != 'all' and str(item.get('tur','SB')).upper() != kind:
        return False
    amount = int(item.get('adet',0) or 0)
    return amount > 0 and (pending is None or int(item.get(pending,0) or 0) < amount)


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
    settings = QSettings(str(Path(db.sepet_dosyasi).parent/'erp_view_preferences.ini'), QSettings.Format.IniFormat)
    combo = AlfaTemaliCombo(parent)
    combo.setObjectName('OrderFilter')
    for label, value in PRINT_LABELS:
        combo.addItem(label,value)
    combo.setCurrentIndex(max(0,combo.findData(settings.value(key,'all'))))
    combo.currentIndexChanged.connect(lambda _:settings.setValue(key,combo.currentData()))
    return combo
