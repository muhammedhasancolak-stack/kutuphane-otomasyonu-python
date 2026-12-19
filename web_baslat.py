"""Web arayüzünü (v2) başlatır ve tarayıcıda açar.

Çalıştırma:  python web_baslat.py
Sunucu sadece bu bilgisayardan erişilebilir (127.0.0.1). Kapatmak için bu pencereyi kapatın.
Daha önce bu betikle açılmış bir sunucu hâlâ çalışıyorsa önce onu kapatır, sonra yenisini
başlatır; böylece kısayola her tıklandığında kodun en son hali açılır.
"""

import os
import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path

ADRES = "127.0.0.1"
PORT = 5050
URL = f"http://{ADRES}:{PORT}"
PID_DOSYASI = Path(__file__).parent / "instance" / "web_sunucu.pid"


def port_dolu_mu():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((ADRES, PORT)) == 0


def port_sahipleri():
    """Windows'ta PORT'u dinleyen süreçlerin PID'leri (netstat çıktısından)."""
    import subprocess
    cikti = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True,
                           text=True, check=False).stdout
    pidler = set()
    for satir in cikti.splitlines():
        parcalar = satir.split()
        # Durum sütunu Windows diline göre değişir (LISTENING / DİNLEME), o yüzden ona bakmıyoruz.
        if len(parcalar) >= 5 and parcalar[1].endswith(f":{PORT}") and parcalar[-1].isdigit():
            pidler.add(int(parcalar[-1]))
    return pidler


def eski_sunucuyu_kapat():
    """Bu betiğin önceki açılışından kalan sunucuyu (PID dosyasından) kapatır."""
    if not PID_DOSYASI.exists():
        return False
    try:
        pid = int(PID_DOSYASI.read_text().strip())
    except ValueError:
        return False
    # Güvenlik: sadece portu gerçekten bu PID dinliyorsa kapat (eski PID başka bir
    # programa geçmiş olabilir; onu yanlışlıkla kapatmayalım).
    if sys.platform == "win32" and pid not in port_sahipleri():
        return False
    try:
        if sys.platform == "win32":
            import subprocess
            subprocess.run(["taskkill", "/PID", str(pid), "/F"],
                           capture_output=True, check=False)
        else:
            import signal
            os.kill(pid, signal.SIGTERM)
    except OSError:
        return False
    for _ in range(20):          # portun boşalmasını bekle (en fazla 2 sn)
        if not port_dolu_mu():
            return True
        time.sleep(0.1)
    return not port_dolu_mu()


def main():
    if port_dolu_mu():
        print("Önceki sunucu kapatılıyor...")
        if not eski_sunucuyu_kapat():
            print(f"{PORT} portu başka bir program tarafından kullanılıyor; tarayıcı açılıyor.")
            webbrowser.open(URL)
            return

    from web import create_app

    app = create_app()
    PID_DOSYASI.parent.mkdir(exist_ok=True)
    PID_DOSYASI.write_text(str(os.getpid()))

    print("Kütüphane Otomasyonu (web) çalışıyor:", URL)
    print("Kapatmak için bu pencereyi kapatın.")
    threading.Timer(1.0, webbrowser.open, args=(URL,)).start()
    try:
        app.run(host=ADRES, port=PORT, debug=False, use_reloader=False)
    finally:
        PID_DOSYASI.unlink(missing_ok=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as hata:  # Kısayoldan açıldığında hata görünsün diye bekle
        print("Hata:", hata)
        input("Kapatmak için Enter'a basın...")
        sys.exit(1)
