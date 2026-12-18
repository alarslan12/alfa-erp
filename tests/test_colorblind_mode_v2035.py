"""Independent and persistent accessibility preference; no production access."""
import tempfile
import unittest
from ayar_yonetimi import UserSettings,colorblind_styles

class ColorblindModeTests(unittest.TestCase):
    def test_default_and_persistence(self):
        with tempfile.TemporaryDirectory() as directory:
            cfg=UserSettings(directory)
            self.assertFalse(cfg.get('colorblind_mode'))
            cfg.set('tema','acik')
            cfg.set('colorblind_mode',True)
            cfg=UserSettings(directory)
            self.assertTrue(cfg.get('colorblind_mode'))
            self.assertEqual(cfg.get('tema'),'acik')
            cfg.set('colorblind_mode',False)
            self.assertEqual(UserSettings(directory).get('tema'),'acik')

    def test_high_visibility_palette_for_both_themes(self):
        for light in (False,True):
            qss=colorblind_styles(light)
            for token in ('#00dfff','#ffed00','OrderDoneTag','BoxProgress','OrderReviewNew','ProductionMetric','OrderRow[orderStatus="tamamlandi"]'):
                self.assertIn(token,qss)
            self.assertNotIn('#36a86e',qss)

    def test_existing_packed_card_recolors_in_place(self):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication,QFrame
        from kart_siparis import set_boxed_card_style,refresh_accessible_order_widgets
        app=QApplication.instance() or QApplication(['alfa-colorblind-ci'])
        before=app.property('alfa_colorblind')
        before_theme=app.property('alfa_theme')
        card=QFrame(); card.setObjectName('TrackBookCard')
        try:
            app.setProperty('alfa_theme','koyu')
            app.setProperty('alfa_colorblind',False)
            set_boxed_card_style(card,{'adet':2,'koli':2})
            self.assertIn('#36a86e',card.styleSheet())
            app.setProperty('alfa_colorblind',True)
            refresh_accessible_order_widgets()
            self.assertIn('#00dfff',card.styleSheet())
            set_boxed_card_style(card,{'adet':2,'koli':1})
            self.assertEqual(card.property('trackProgressStage'),'partial_boxed')
            self.assertFalse(card.property('bookFullyBoxed'))
            self.assertIn('3px dashed #00dfff',card.styleSheet())
            set_boxed_card_style(card,{'adet':2,'koli':0,'hazir':0})
            self.assertEqual(card.styleSheet(),'')
            set_boxed_card_style(card,{'adet':2,'koli':2})
            app.setProperty('alfa_colorblind',False)
            refresh_accessible_order_widgets()
            self.assertIn('#36a86e',card.styleSheet())
        finally:
            card.close()
            app.setProperty('alfa_colorblind',before)
            app.setProperty('alfa_theme',before_theme)
            refresh_accessible_order_widgets()

    def test_wcag_contrast_and_protanopia_palette(self):
        from ayar_yonetimi import (ACCESSIBLE_SURFACES,accessible_status_colors,
            contrast_ratio,accessible_ink,accessible_base_styles)
        # Machado et al. (2009), severity 1.0 protanopia in linear sRGB.
        # Simulation is supplementary; WCAG contrast uses original sRGB.
        matrix=((.152286,1.052583,-.204868),(.114503,.786281,.099216),
                (-.003882,-.048116,1.051998))
        def simulate(color):
            srgb=[int(color[i:i+2],16)/255 for i in (1,3,5)]
            rgb=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in srgb]
            linear=[min(1,max(0,sum(a*b for a,b in zip(row,rgb)))) for row in matrix]
            return '#%02x%02x%02x'%tuple(round(255*(v*12.92 if v<=.0031308 else 1.055*v**(1/2.4)-.055)) for v in linear)
        for light in (False,True):
            p=accessible_status_colors(light)
            for bg in ACCESSIBLE_SURFACES[light]:
                for name in ('ink','muted','blue','gold'):
                    self.assertGreaterEqual(contrast_ratio(p[name],bg),4.5)
                    self.assertGreaterEqual(contrast_ratio(simulate(p[name]),simulate(bg)),4.5)
                self.assertGreaterEqual(contrast_ratio(p['selected'],bg),3)
            self.assertGreaterEqual(contrast_ratio(p['selected_ink'],p['selected']),4.5)
            self.assertGreaterEqual(contrast_ratio(simulate(p['selected_ink']),simulate(p['selected'])),4.5)
            for raw in ('#dd2222','#008800','#a5b8c7','#ff9d20','#ffffff','#000000'):
                self.assertGreaterEqual(contrast_ratio(accessible_ink(raw,light),ACCESSIBLE_SURFACES[light][1]),4.5)
            qss=accessible_base_styles('QLabel#Test {background:#ff0000;color:#00ff00;font-size:12px;border:1px solid #ff0000;image:url("white.png");}',light)
            self.assertIn('font-size:12px',qss)
            self.assertIn('image:url("white.png")',qss)
            self.assertNotIn('#ff0000',qss)

    def test_checked_mark_and_calendar_symbols_live_in_all_themes(self):
        import os,re
        from pathlib import Path
        from PySide6.QtWidgets import QApplication,QCheckBox,QWidget,QVBoxLayout
        from PySide6.QtGui import QImage
        from ayar_yonetimi import apply_visual_preferences
        from ekran_analitik import AnalitikView,LineChart
        from analitik_pasta import PlatformRevenueDonut
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        app=QApplication.instance() or QApplication(['alfa-colorblind-ci'])
        original=app.styleSheet()
        old_theme=app.property('alfa_theme')
        old_mode=app.property('alfa_colorblind')
        root=QWidget();layout=QVBoxLayout(root)
        tick=QCheckBox('Seçili');tick.setChecked(True);layout.addWidget(tick)
        chart=LineChart('Test',[('a','Bir','#ff0000'),('b','İki','#00ff00')])
        chart.set_data([{'a':1,'b':2,'label':'1'},{'a':2,'b':1,'label':'2'}])
        layout.addWidget(chart)
        donut=PlatformRevenueDonut([{'name':'Bir','gross':100},{'name':'İki','gross':50}])
        layout.addWidget(donut)
        root.resize(700,560)
        try:
            with tempfile.TemporaryDirectory() as directory:
                cfg=UserSettings(directory)
                for theme in ('koyu','acik','kontrast'):
                    cfg.set('tema',theme);cfg.set('colorblind_mode',True)
                    apply_visual_preferences(cfg);root.show();app.processEvents()
                    path=re.search(r'image:url\("([^"]+check_[^"]+\.png)"\)',app.styleSheet())
                    self.assertIsNotNone(path)
                    self.assertTrue(Path(path.group(1)).is_file())
                    img=QImage(path.group(1));self.assertFalse(img.isNull())
                    self.assertTrue(any(img.pixelColor(x,y).alpha()>0 for x in range(img.width()) for y in range(img.height())))
                    self.assertEqual(AnalitikView._day_caption(12,'paid'),'12 ✓')
                    self.assertEqual(AnalitikView._day_caption(12,'done'),'12 ■')
                    self.assertEqual(AnalitikView._day_caption(12,'active'),'12 ○')
                    self.assertTrue(donut.legends[0].text().startswith('1.'))
                    self.assertNotEqual(chart._series_appearance(0,'#ff0000',chart._colors())[1],
                                        chart._series_appearance(1,'#00ff00',chart._colors())[1])
                    self.assertFalse(root.grab().isNull())
                cfg.set('colorblind_mode',False);apply_visual_preferences(cfg)
                self.assertEqual(AnalitikView._day_caption(12,'paid'),'12')
                self.assertTrue(donut.legends[0].text().startswith('●'))
        finally:
            root.close();root.deleteLater();app.processEvents()
            app.setProperty('alfa_theme',old_theme)
            app.setProperty('alfa_colorblind',old_mode)
            app.setStyleSheet(original)
