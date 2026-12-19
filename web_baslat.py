"""Web arayüzünü (v2) başlatır ve tarayıcıda açar.

Çalıştırma:  python web_baslat.py
Sunucu sadece bu bilgisayardan erişilebilir (127.0.0.1). Kapatmak için bu pencereyi kapatın.
Uygulama zaten açıksa yeni sunucu başlatmaz, sadece tarayıcıyı açar.
"""

import socket
import sys
import threading
import webbrowser

ADRES = "127.0.0.1"
PORT = 5050
URL = f"http://{ADRES}:{PORT}"


def port_dolu_mu():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((ADRES, PORT)) == 0


def main():
    if port_dolu_mu():
        print("Uygulama zaten çalışıyor, tarayıcı açılıyor...")
        webbrowser.open(URL)
        return

    from web import create_app

    app = create_app()
    print("Kütüphane Otomasyonu (web) çalışıyor:", URL)
    print("Kapatmak için bu pencereyi kapatın.")
    threading.Timer(1.0, webbrowser.open, args=(URL,)).start()
    app.run(host=ADRES, port=PORT, debug=False, use_reloader=False)


if __name__ == "__main__":
    try:
        main()
    except Exception as hata:  # Kısayoldan açıldığında hata görünsün diye bekle
        print("Hata:", hata)
        input("Kapatmak için Enter'a basın...")
        sys.exit(1)
