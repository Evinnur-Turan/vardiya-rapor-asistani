"""Hesap mantığı testleri (sahte tatil takvimiyle, kütüphaneden bağımsız)."""
from datetime import date

import pytest

from logic.calendar_tr import izin_hesapla


def sahte_takvim(yil):
    tam = {date(2026, 10, 29): "Cumhuriyet Bayramı",
           date(2027, 1, 1): "Yılbaşı"}
    yarim = {date(2026, 10, 28): "Cumhuriyet Bayramı arefesi"}
    return ({d: a for d, a in tam.items() if d.year == yil},
            {d: a for d, a in yarim.items() if d.year == yil})


def test_resmi_ve_yarim_gun_tatil():
    h = izin_hesapla(date(2026, 10, 26), date(2026, 10, 30), 6, sahte_takvim)
    assert (h.takvim_gun, h.net_gun) == (5, 3.5)
    assert h.ise_donus == date(2026, 10, 31)  # Cumartesi çalışılıyor


def test_yil_gecisi_ve_hafta_tatili():
    h = izin_hesapla(date(2026, 12, 31), date(2026, 12, 31), 5, sahte_takvim)
    assert h.ise_donus == date(2027, 1, 3)  # 1 Ocak tatil, 2 Ocak Cumartesi


def test_ters_tarih_hata_verir():
    with pytest.raises(ValueError):
        izin_hesapla(date(2026, 1, 2), date(2026, 1, 1), 6, sahte_takvim)


def test_gercek_kutuphane_bayramlari():
    pytest.importorskip("holidays")
    from logic.calendar_tr import yil_tatilleri

    tam, yarim = yil_tatilleri(2026)
    assert date(2026, 3, 20) in tam   # Ramazan Bayramı 1. gün
    assert date(2026, 5, 27) in tam   # Kurban Bayramı 1. gün
    assert date(2026, 10, 28) in yarim
