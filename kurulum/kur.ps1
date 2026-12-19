# Kütüphane Otomasyonu - Windows kurulum betiği
#
# Ne yapar?
#   1. Python 3.10+ (Tkinter ile) arar; yoksa winget ile kurmayı önerir.
#   2. Proje klasöründe sanal ortam (venv) oluşturur ve paketleri yükler.
#   3. Testleri çalıştırıp sonucu gösterir.
#   4. Masaüstüne "Kütüphane Otomasyonu" (v1, Tkinter), "Kütüphane Otomasyonu (Web)" (v2)
#      ve "Kütüphane Testleri" kısayollarını koyar.
#
# Çalıştırma: kurulum\Kur.bat dosyasına çift tıklayın (bu betiği doğru ayarlarla başlatır).
# Tekrar çalıştırmak güvenlidir: var olan sanal ortamı ve kısayolları günceller.

$ErrorActionPreference = "Stop"
$Proje = Split-Path -Parent $PSScriptRoot
$Venv = Join-Path $Proje "venv"
$VenvPython = Join-Path $Venv "Scripts\python.exe"
$VenvPythonw = Join-Path $Venv "Scripts\pythonw.exe"

function Baslik($metin) { Write-Host ""; Write-Host "==> $metin" -ForegroundColor Cyan }
function Tamam($metin) { Write-Host "    [OK] $metin" -ForegroundColor Green }
function Uyari($metin) { Write-Host "    [!] $metin" -ForegroundColor Yellow }
function Dur($metin) {
    Write-Host ""
    Write-Host "    [HATA] $metin" -ForegroundColor Red
    Write-Host ""
    exit 1
}

function Python-Bul {
    # Uygun Python'un tam yolunu döndürür (3.10+ ve tkinter yüklü), bulamazsa $null.
    $adaylar = @()
    if (Get-Command py -ErrorAction SilentlyContinue) { $adaylar += , @("py", "-3") }
    if (Get-Command python -ErrorAction SilentlyContinue) { $adaylar += , @("python") }
    $yerel = Join-Path $env:LOCALAPPDATA "Programs\Python"
    if (Test-Path $yerel) {
        Get-ChildItem $yerel -Directory -Filter "Python3*" | Sort-Object Name -Descending | ForEach-Object {
            $exe = Join-Path $_.FullName "python.exe"
            if (Test-Path $exe) { $adaylar += , @($exe) }
        }
    }

    $kontrol = "import sys, tkinter; print(sys.executable if sys.version_info >= (3, 10) else '')"
    foreach ($aday in $adaylar) {
        $komut = $aday[0]
        $ekler = @($aday | Select-Object -Skip 1)
        try {
            # Windows Mağazası'nın sahte "python" kısayolu hata verir; onu atlıyoruz.
            $sonuc = & $komut @ekler -c $kontrol 2>$null
            if ($LASTEXITCODE -eq 0 -and $sonuc -and (Test-Path "$sonuc".Trim())) {
                return "$sonuc".Trim()
            }
        } catch { }
    }
    return $null
}

Write-Host "Kütüphane Otomasyonu - kurulum" -ForegroundColor White
Write-Host "Proje klasörü: $Proje"

if (-not (Test-Path (Join-Path $Proje "main.py"))) {
    Dur "main.py bulunamadı. Kur.bat dosyası projenin 'kurulum' klasöründe olmalı."
}

# --- 1. Python ---
Baslik "Python aranıyor (3.10 veya üzeri, Tkinter ile)"
$Python = Python-Bul
if (-not $Python) {
    Uyari "Uygun bir Python bulunamadı."
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        $cevap = Read-Host "    Python 3.12 winget ile kurulsun mu? (E/H)"
        if ($cevap -match "^[EeYy]") {
            winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
            $Python = Python-Bul
        }
    }
    if (-not $Python) {
        Start-Process "https://www.python.org/downloads/"
        Dur ("Python'u python.org'dan kurun. Kurulumda 'Add python.exe to PATH' ve " +
             "'tcl/tk and IDLE' seçili olsun. Sonra Kur.bat'ı tekrar çalıştırın.")
    }
}
$surum = & $Python -c "import sys; print('%d.%d.%d' % sys.version_info[:3])"
Tamam "Python $surum  ($Python)"

# --- 2. Sanal ortam ve paketler ---
Baslik "Sanal ortam hazırlanıyor"
$venvSaglam = $false
if (Test-Path $VenvPython) {
    & $VenvPython -c "import sys" 2>$null
    $venvSaglam = ($LASTEXITCODE -eq 0)
}
if (-not $venvSaglam) {
    if (Test-Path $Venv) {
        Uyari "Eski sanal ortam çalışmıyor (klasör taşınmış olabilir), yeniden oluşturuluyor."
        Remove-Item $Venv -Recurse -Force
    }
    & $Python -m venv $Venv
    if ($LASTEXITCODE -ne 0) { Dur "Sanal ortam oluşturulamadı." }
}
Tamam "venv: $Venv"

Baslik "Paketler yükleniyor (scikit-learn, Flask, pytest). İlk seferde birkaç dakika sürebilir"
& $VenvPython -m pip install --disable-pip-version-check -q -r (Join-Path $Proje "requirements.txt")
if ($LASTEXITCODE -ne 0) { Dur "Paketler yüklenemedi. İnternet bağlantınızı kontrol edip tekrar deneyin." }
Tamam "Paketler yüklendi."

# --- 3. Testler ---
Baslik "Testler çalıştırılıyor"
Push-Location $Proje
& $VenvPython -m pytest -q -p no:cacheprovider
$testSonucu = $LASTEXITCODE
Pop-Location
if ($testSonucu -eq 0) { Tamam "Tüm testler geçti." }
else { Uyari "Bazı testler geçmedi. Yukarıdaki çıktıya bakın (uygulama yine de kurulacak)." }

# --- 4. Masaüstü kısayolları ---
Baslik "Masaüstü kısayolları oluşturuluyor"
$Masaustu = [Environment]::GetFolderPath("Desktop")   # OneDrive masaüstünü de doğru bulur
$Simge = Join-Path $PSScriptRoot "kutuphane.ico"
$kabuk = New-Object -ComObject WScript.Shell

$kisayol = $kabuk.CreateShortcut((Join-Path $Masaustu "Kütüphane Otomasyonu.lnk"))
$kisayol.TargetPath = $VenvPythonw      # pythonw: arkada siyah konsol penceresi açılmaz
$kisayol.Arguments = "`"$(Join-Path $Proje 'main.py')`""
$kisayol.WorkingDirectory = $Proje
$kisayol.IconLocation = "$Simge,0"
$kisayol.Description = "Kütüphane Otomasyonu (Python + Tkinter)"
$kisayol.Save()
Tamam "Kütüphane Otomasyonu.lnk"

$kisayol = $kabuk.CreateShortcut((Join-Path $Masaustu "Kütüphane Testleri.lnk"))
$kisayol.TargetPath = Join-Path $PSScriptRoot "Testleri_Calistir.bat"
$kisayol.WorkingDirectory = $Proje
$kisayol.IconLocation = "$Simge,0"
$kisayol.Description = "Kütüphane Otomasyonu testlerini çalıştırır"
$kisayol.Save()
Tamam "Kütüphane Testleri.lnk"

# v2: web arayüzü. python.exe (küçültülmüş konsol penceresi) sunucuyu çalıştırır;
# pencere kapatılınca sunucu da kapanır. Tarayıcı kendiliğinden açılır.
$kisayol = $kabuk.CreateShortcut((Join-Path $Masaustu "Kütüphane Otomasyonu (Web).lnk"))
$kisayol.TargetPath = $VenvPython
$kisayol.Arguments = "`"$(Join-Path $Proje 'web_baslat.py')`""
$kisayol.WorkingDirectory = $Proje
$kisayol.IconLocation = "$Simge,0"
$kisayol.WindowStyle = 7                # 7 = küçültülmüş pencere
$kisayol.Description = "Kütüphane Otomasyonu v2 (web arayüzü, tarayıcıda açılır)"
$kisayol.Save()
Tamam "Kütüphane Otomasyonu (Web).lnk"

Write-Host ""
Write-Host "Kurulum tamamlandı." -ForegroundColor Green
Write-Host "Masaüstündeki 'Kütüphane Otomasyonu (Web)' (v2) ya da 'Kütüphane Otomasyonu' (v1) simgesiyle uygulamayı açabilirsiniz."
Write-Host "İlk açılışta veritabanı boş olduğu için örnek veri yüklemek isteyip istemediğiniz sorulur."
$cevap = Read-Host "Uygulama şimdi açılsın mı? (E/H)"
if ($cevap -match "^[EeYy]") {
    Start-Process -FilePath $VenvPythonw -ArgumentList "`"$(Join-Path $Proje 'main.py')`"" -WorkingDirectory $Proje
}
