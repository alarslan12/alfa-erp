"""Kod bazlı yerel PDF kütüphanesi; Qt bağımlılığı yoktur.

Örnekler: 31.pdf, 031.pdf, kitap_31.pdf, kod-31.pdf, 31-endodonti.pdf.
31 kodu asla 131 / 310 numaralı dosyayla eşleşmez.
"""
from pathlib import Path
from functools import lru_cache
import json
import os
import re
import tempfile
import unicodedata

PDF_PREFIXES = ('kitap', 'kod', 'book', 'pdf', 'alfa')
_COVER_SUFFIXES = ('kapak', 'cover', 'baski', 'pdf')
_TOPIC_DECORATIONS = frozenset(('cilt','cildi','kitap','kitabi','kapagi','kapak','cover','baski','pdf'))


def _topic_signature(value):
    """Exact multiset for TUSDATA Konu names; order and 'cilt' may differ.

    Course, publisher, series and *each volume number* must all agree.
    Do not fall back to fuzzy similarity that could swap adjacent volumes.
    """
    source = _title_words(value)
    words = []
    index = 0
    roman = {'i':'1', 'ii':'2', 'iii':'3', 'iv':'4'}
    while index < len(source):
        token = source[index]
        if token in ('tus', 'dus') and index+1 < len(source) and source[index+1] == 'data':
            token += 'data'
            index += 1
        elif token in roman and index > 0 and source[index-1] in ('cilt','cildi'):
            token = roman[token]
        if token in ('konulari','konular'):
            token = 'konu'
        if token.isdecimal():
            token = str(int(token))
        if token not in _TOPIC_DECORATIONS:
            words.append(token)
        index += 1
    if len(words) < 3 or 'tusdata' not in words or 'konu' not in words:
        return None
    return tuple(sorted(words))



def _title_words(value):
    raw = unicodedata.normalize(
        'NFKD', str(value or '').replace('İ', 'I').replace('ı', 'i'))
    folded = ''.join(ch for ch in raw.casefold()
                     if not unicodedata.combining(ch))
    return re.findall(r'[a-z0-9]+', folded)


def _title_keys(value):
    """Only exact book-name variants; never guess from volume alone."""
    words = _title_words(value)
    while words and words[-1] in _COVER_SUFFIXES:
        words.pop()
    if not words:
        return set()
    variants = [words]
    # Excel: DUSDATA DENTTEST 12; a PDF may say only DENTTEST 12.
    if len(words) >= 3 and words[:2] == ['dusdata', 'denttest']:
        variants.append(words[1:])
    keys = set()
    for parts in variants:
        keys.add(''.join(parts))
        # "ADÇ Cerrahi" can be printed as just "Cerrahi" on the cover.
        if len(parts) >= 4 and 'adc' in parts:
            keys.add(''.join(word for word in parts if word != 'adc'))
    return keys


def match_score(stem, code):
    """Only explicitly placed numeric catalog codes, not series/volume IDs."""
    key = str(code).strip()
    if not key.isdecimal():
        return None
    number = int(key)
    if re.fullmatch(rf'0*{number}', stem, re.I):
        return 0
    # 31-endodonti.pdf, 031 Endodonti.pdf are explicit book codes.
    if re.match(rf'^\s*0*{number}(?=$|[^0-9])', stem, re.I):
        return 1
    # kitap_31.pdf, kod-31-endodonti.pdf are explicit book codes.
    if re.match(
            rf'^\s*(?:kitap|kod|book|pdf|alfa)[\s._-]*0*{number}(?=$|[^0-9])',
            stem, re.I):
        return 1
    return None


@lru_cache(maxsize=8192)
def _file_keys(stem):
    # Only leading numbers and supported prefixes can pass match_score.
    number = re.match(r'^\s*(?:(?:kitap|kod|book|pdf|alfa)[\s._-]*)?(\d+)', stem, re.I)
    code = str(int(number.group(1))) if number else None
    return code, _topic_signature(stem), frozenset(_title_keys(stem))


def affected_books(changed_paths, titles):
    """A new PDF can also invalidate an existing, formerly unique title."""
    numbers, topics, names = set(), set(), set()
    for path in changed_paths:
        code, topic, keys = _file_keys(Path(path).stem)
        if code:numbers.add(code)
        if topic:topics.add(topic)
        names.update(keys)
    if not names and not topics:
        return numbers
    for code,title in titles.items():
        if not title:continue
        if (names.intersection(_title_keys(title)) or ''.join(_title_words(title)) in names
                or (topics and _topic_signature(title) in topics)):
            numbers.add(code)
    return numbers


class PdfKutuphane:
    def __init__(self, data_dir):
        self.data_dir = Path(data_dir)
        self.settings_file = self.data_dir / 'alfa_pdf_ayarlari.json'
        self.folder = None
        self._index = {}
        self._name_index = {}
        self._topic_index = {}
        self._files = []
        self._directories = {}
        self._scanned = False
        self._read_settings()

    def _read_settings(self):
        try:
            stored = json.loads(self.settings_file.read_text(encoding='utf-8'))
            folder = Path(stored.get('pdf_klasoru', ''))
            if folder.is_dir():
                self.folder = folder.resolve()
        except (OSError, ValueError, TypeError):
            pass

    def set_folder(self, path):
        folder = Path(path).expanduser().resolve()
        if not folder.is_dir():
            raise ValueError('PDF klasörü bulunamadı.')
        self.data_dir.mkdir(parents=True, exist_ok=True)
        fd, name = tempfile.mkstemp(prefix='.alfa_pdf_', suffix='.tmp', dir=self.data_dir)
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as handle:
                json.dump({'pdf_klasoru': str(folder)}, handle, ensure_ascii=False)
            os.replace(name, self.settings_file)
        finally:
            if os.path.exists(name):
                os.unlink(name)
        self.folder = folder
        self._scanned = False
        self._directories.clear()

    def invalidate_directory(self, path):
        self._directories.pop(Path(path),None)

    @property
    def directories(self):
        return tuple(self._directories)

    def inventory(self, force=False):
        """Reuse unchanged directory listings. Never follow directory symlinks."""
        current, files = {}, []
        pending = [self.folder] if self.folder else []
        while pending:
            directory = pending.pop()
            try:
                stamp = directory.stat().st_mtime_ns
                cached = self._directories.get(directory)
                if force or not cached or cached[0] != stamp:
                    children, pdfs = [], []
                    with os.scandir(directory) as rows:
                        for row in rows:
                            if row.is_dir(follow_symlinks=False):
                                children.append(Path(row.path))
                            elif row.name.lower().endswith('.pdf') and row.is_file():
                                pdfs.append(Path(row.path))
                    cached = (stamp, children, pdfs)
                current[directory] = cached
                pending.extend(cached[1])
                files.extend(cached[2])
            except FileNotFoundError:
                continue
        self._directories = current
        if not self._scanned or set(files) != set(self._files):
            self._files = sorted(files)
            self._scanned = False
        return self._files

    def scan(self):
        self.inventory(force=True)
        self.index_files()

    def index_files(self):
        self._index = {}
        self._name_index = {}
        self._topic_index = {}
        for file in self._files:
            code, topic, keys = _file_keys(file.stem)
            if topic is not None:
                self._topic_index.setdefault(topic, set()).add(file)
            for key in keys:
                self._name_index.setdefault(key, set()).add(file)
            if code is not None:
                score = match_score(file.stem,code)
                prev = self._index.get(code)
                if score is not None and (prev is None or (score,str(file)) < (prev[0],str(prev[1]))):
                    self._index[code] = score,file
        self._scanned = True

    def find(self, code, title=None):
        if self.folder is None:
            return None
        key = str(int(code)) if str(code).isdigit() else str(code)
        if not self._scanned:
            self.scan()
        # Prefer one unambiguous *full title*, not arbitrary fuzzy matches.
        if title:
            names = _title_keys(title)
            exact_key = ''.join(_title_words(title))
            direct = self._name_index.get(exact_key, set())
            if len(direct) == 1:
                return next(iter(direct))
            if len(direct) > 1:
                return None
            matches = set().union(*(self._name_index.get(k, set()) for k in names))
            if len(matches) == 1:
                return next(iter(matches))
            if len(matches) > 1:
                return None
            topic_key = _topic_signature(title)
            if topic_key is not None:
                topic_matches = self._topic_index.get(topic_key, set())
                if len(topic_matches) == 1:
                    return next(iter(topic_matches))
                if len(topic_matches) > 1:
                    return None
        found = self._index.get(key)
        if found is not None and not found[1].is_file():
            self.scan()
            found = self._index.get(key)
        return found[1] if found else None

    def resolve_many(self, codes):
        # An order popup can stay open while more PDFs are copied in.
        self.inventory()
        if not self._scanned:
            self.index_files()
        found, missing = [], []
        seen = set()
        for code in codes:
            key = str(code)
            if key in seen:
                continue
            seen.add(key)
            file = self.find(key)
            if file:
                found.append(file)
            else:
                missing.append(key)
        return found, missing
