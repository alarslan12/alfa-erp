"""Windows shell COM failure regression: every ERP picker uses Qt widgets."""
import ast
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

ROOT=Path(__file__).resolve().parents[1]
ERP_PICKERS={
    'ekran_ayarlar.py':2, 'yonetici_kompakt.py':1, 'ekran_katalog.py':2,
    'ekran_ayarlar_calisan.py':1, 'ekran_kitap_havuzu.py':1,
    'editor_siparis.py':1, 'ekran_envanter.py':1, 'ekran_verimlilik.py':1,
    'ekran_derleme_havuzu.py':2,
}
PICKER_NAMES={'getExistingDirectory','getOpenFileName','getOpenFileNames','getSaveFileName'}


class NativePickerContracts(TestCase):
    def test_all_erp_file_pickers_avoid_native_shell(self):
        for path,minimum in ERP_PICKERS.items():
            with self.subTest(path=path):
                tree=ast.parse((ROOT/path).read_text(encoding='utf-8'))
                calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call)
                       and isinstance(n.func,ast.Attribute) and n.func.attr in PICKER_NAMES
                       and isinstance(n.func.value,ast.Name) and n.func.value.id=='QFileDialog']
                self.assertGreaterEqual(len(calls),minimum)
                for call in calls:
                    options=next((k.value for k in call.keywords if k.arg=='options'),None)
                    self.assertIsNotNone(options, (path,call.lineno))
                    flags={n.attr for n in ast.walk(options) if isinstance(n,ast.Attribute)}
                    self.assertIn('DontUseNativeDialog',flags,(path,call.lineno))
                    self.assertIn('DontUseCustomDirectoryIcons',flags,(path,call.lineno))
                    if call.func.attr=='getExistingDirectory':
                        self.assertIn('ShowDirsOnly',flags)

    def test_cancel_pdf_and_excel_keeps_existing_state(self):
        # Exercise the two exact call sites in the user's native stack.
        from PySide6.QtWidgets import QFileDialog
        from ekran_ayarlar import SettingsPage
        from yonetici_kompakt import OwnerSettingsPage
        pdf=SimpleNamespace(folder=Path('existing'),set_folder=Mock())
        settings=SimpleNamespace(pdf=pdf,show_tab=Mock(),generate_pdf_covers=Mock())
        with patch.object(QFileDialog,'getExistingDirectory',return_value='') as picker:
            SettingsPage.select_pdf(settings)
            self.assertTrue(picker.call_args.kwargs['options'] & QFileDialog.Option.DontUseNativeDialog)
        pdf.set_folder.assert_not_called()
        settings.generate_pdf_covers.assert_not_called()
        owner=SimpleNamespace(catalog_rows=['existing'],upload_btn=Mock(),catalog_note=Mock())
        with patch.object(QFileDialog,'getOpenFileName',return_value=('','Excel (*.xlsx)')) as picker:
            OwnerSettingsPage.pick_catalog(owner)
            self.assertTrue(picker.call_args.kwargs['options'] & QFileDialog.Option.DontUseNativeDialog)
        self.assertEqual(owner.catalog_rows,['existing'])
        owner.upload_btn.setEnabled.assert_not_called()
