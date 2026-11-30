"""Only the four bundled Ozan recordings are used for order alerts.

Automatic notifications choose a random clip; explicit IDs are for preview.
"""
SOUND_CHOICES=(("ozan_karisik","Ozan · otomatik rastgele"),)
SOUND_IDS={"ozan_karisik","ozan_1","ozan_2","ozan_3","ozan_4"}


def play_order_sound(mode="ozan_karisik",directory=None,on_error=None):
    from bildirim_dogal_ses import play_local_announcement
    mode=str(mode or "ozan_karisik")
    if mode not in SOUND_IDS:
        mode="ozan_karisik"
    return (play_local_announcement(mode,on_error=on_error)
            if on_error is not None else play_local_announcement(mode))


def configured_sound(directory=None):
    """Legacy preferences cannot select a removed sound."""
    return "ozan_karisik"


UPDATE_ANNOUNCEMENT = "Dikkat. Kontrol edilmesi gereken bir sipariş düzenlemesi var. Lütfen sipariş listesini kontrol edin."
_update_voice = None


def play_update_sound(directory=None):
    """Distinct local speech for edits, never play a misleading new-order clip.

    Optional recorded clip takes precedence; otherwise use an installed Turkish
    Windows voice. If absent, play two distinct system alert tones.
    """
    from pathlib import Path
    from bildirim_dogal_ses import _play_compressed, _play_wav, stop_local_media
    folder = Path(__file__).resolve().parent / "assets" / "notifications"
    def speak():
        global _update_voice
        try:
            from PySide6.QtCore import QLocale
            from PySide6.QtTextToSpeech import QTextToSpeech
            from PySide6.QtWidgets import QApplication
            if QApplication.instance() is None:
                return False
            if _update_voice is None:
                _update_voice = QTextToSpeech(QApplication.instance())
            for locale in _update_voice.availableLocales():
                if locale.language() != QLocale.Language.Turkish:
                    continue
                _update_voice.setLocale(locale)
                voices = _update_voice.availableVoices()
                if voices:
                    _update_voice.setVoice(voices[0])
                    _update_voice.stop()
                    _update_voice.say(UPDATE_ANNOUNCEMENT)
                    return True
        except Exception:
            pass
        return False

    def fallback():
        if speak():
            return True
        try:
            import threading
            import winsound
            def beep():
                try:
                    winsound.Beep(880, 200)
                    winsound.Beep(1320, 350)
                except (OSError, RuntimeError):
                    winsound.MessageBeep()
            threading.Thread(target=beep, daemon=True).start()
            return True
        except (ImportError, OSError, RuntimeError):
            return False

    stop_local_media()
    for suffix in (".m4a", ".mp3", ".wav"):
        path = folder / ("siparis_duzenleme" + suffix)
        if not path.is_file():
            continue
        if suffix == ".wav" and _play_wav(path):
            return True
        if suffix != ".wav" and _play_compressed(path, fallback):
            return True
    return fallback()
