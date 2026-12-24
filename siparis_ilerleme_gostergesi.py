"""Small per-copy progress indicators used only in ERP order tracking."""
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget, QSizePolicy, QApplication
from ayar_yonetimi import colorblind_enabled


class TrackProgressPills(QWidget):
    """Render exact copy cells when they fit, otherwise a proportional bar.
    Filled and outlined cells communicate progress independently of color.
    """
    def __init__(self, field, count, amount, parent=None):
        super().__init__(parent)
        self.field=field
        self.count=-1
        self.amount=-1
        self.setMinimumWidth(32)
        self.setFixedHeight(18)
        self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents,False)
        self.set_progress(count,amount)

    def set_progress(self,count,amount):
        amount=max(0,int(amount))
        count=max(0,min(amount,int(count)))
        if (count,amount)==(self.count,self.amount):
            return
        self.count,self.amount=count,amount
        label='Hazırlandı' if self.field=='hazir' else 'Kolilendi'
        caption=f'{label}: {count}/{amount} kitap'
        self.setAccessibleName(caption)
        self.setToolTip(caption)
        self.update()

    def cell_count(self,width):
        # At least five logical pixels per cell plus a two-pixel gap.
        return self.amount if 0<self.amount<=12 and width>=7*self.amount-2 else 0

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        app=QApplication.instance()
        light=bool(app and app.property('alfa_theme')=='acik')
        accessible=colorblind_enabled()
        if self.field=='hazir':
            fill='#755000' if light and accessible else '#ffde2f' if accessible else '#206bc3' if light else '#69b8ff'
        else:
            fill='#005b8c' if light and accessible else '#00dfff' if accessible else '#137c49' if light else '#50d794'
        edge=QColor('#596575' if light else '#a9b9cd')
        empty=QColor('#e6e9ee' if light else '#172330')
        width=max(1,self.width()-2)
        height=9
        y=(self.height()-height)/2
        cells=self.cell_count(width)
        if cells:
            gap=2
            cell=(width-gap*(cells-1))/cells
            for n in range(cells):
                area=QRectF(1+n*(cell+gap),y,cell,height)
                p.setPen(QPen(edge,1))
                p.setBrush(QColor(fill) if n<self.count else empty)
                p.drawRoundedRect(area,2,2)
        else:
            area=QRectF(1,y,width,height)
            p.setPen(QPen(edge,1))
            p.setBrush(empty)
            p.drawRoundedRect(area,3,3)
            if self.amount and self.count:
                filled=max(1,(width-2)*self.count/self.amount)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(fill))
                p.drawRoundedRect(QRectF(2,y+1,filled,height-2),2,2)
        if accessible and self.count:
            # One dot for prepared, a pair for packed. Keep cell boundaries legible.
            span = (cells and self.count*(cell+gap)-gap) or width*self.count/self.amount
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor('#ffffff' if light else '#102237'))
            for i in range(1 if self.field=='hazir' else 2):
                if span >= 6+i*5:
                    p.drawEllipse(QRectF(4+i*5,y+3,3,3))
        p.end()
