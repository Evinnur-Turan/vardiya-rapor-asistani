"""Giriş kuralı testleri."""
from logic.auth import demo_mu, pin_dogru


def test_pin():
    assert pin_dogru("şifre-42", "şifre-42")
    assert not pin_dogru("1234", "4321")
    assert not pin_dogru("", "")


def test_demo_modu_harici_veritabaninda_kapali():
    assert demo_mu(None, veritabani_tanimli=False)
    assert not demo_mu(None, veritabani_tanimli=True)
    assert demo_mu(True, veritabani_tanimli=True)
    assert not demo_mu("false", veritabani_tanimli=False)
