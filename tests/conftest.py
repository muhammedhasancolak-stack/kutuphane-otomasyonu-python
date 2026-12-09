"""Testlerde ortak kullanılan hazırlıklar (fixture'lar).

Her test, RAM'de (":memory:") sıfırdan oluşturulan ayrı bir veritabanı alır;
böylece testler birbirini ve gerçek kutuphane.db dosyasını etkilemez.
"""

import pytest

from database import baglanti_al, tablolari_olustur
from seed import veri_yukle


@pytest.fixture
def bos_db():
    """Tabloları olan ama içi boş veritabanı."""
    b = baglanti_al(":memory:")
    tablolari_olustur(b)
    yield b
    b.close()


@pytest.fixture
def dolu_db(bos_db):
    """seed.py'deki örnek verilerle doldurulmuş veritabanı."""
    veri_yukle(bos_db)
    return bos_db
