# CI/CD Pipeline Studio

PyQt5 ile yazılmış, **DevOps Journey: Introduction to CI/CD** görselindeki 8 aşamayı
(CODE → INTEGRATE → BUILD → TEST → QUALITY → PACKAGE → DEPLOY → MONITOR) hem
**simüle eden** hem de gerçek komutlarla **gerçekten çalıştırabilen** masaüstü
uygulaması. Kendi Python projenizi (veya JS/Java/Go) yükleyip pipeline'ı baştan
sona, her aşamayı tek tek açıklayarak yürütür.

## Akış (her aşama için aynı sırayla işler)

1. **Açıklama** — aşamanın ne yaptığı gösterilir.
2. **Simülasyon** — adım adım, sahte ama gerçekçi bir çıktıyla aşama canlandırılır.
3. **Soru** — simülasyon bitince: *"Bunu şimdi gerçekten çalıştırmak ister misiniz?"*
   - **Hayır** → aşama "simüle edildi" olarak işaretlenir, pipeline devam eder.
   - **Evet** → aşamaya özel bir sihirbaz açılır (örn. DEPLOY için: yerel mi,
     Docker Compose mu, SSH ile uzak sunucu mu, yoksa Kubernetes mı?). Her
     seçeneğin altında ne yapacağı yazılıdır. Sihirbaz bitince **gerçek komutlar**
     (git, pip, pytest, flake8, docker, ssh, kubectl, ...) bu makinede çalıştırılır
     ve çıktı canlı olarak gösterilir.
4. Aşama bitince otomatik olarak bir sonrakine geçilir; sonunda özet rapor.

## Çalıştırma

**En kolay yol:**
- **Windows** → `run_windows.bat` dosyasına çift tıkla.
- **Mac / Linux** → terminalde `./run_mac_linux.sh` çalıştır (veya çift tıkla, "Run" seç).

Bu scriptler gerekli kütüphaneleri (PyQt5, psutil) otomatik kurar ve uygulamayı
açar. Bir hata olursa pencere kapanmadan hata mesajını gösterir ve bekler.

**Manuel yol (terminal/cmd biliyorsanız):**
```bash
pip install -r requirements.txt
python main.py
```

> ⚠️ Bu bir **masaüstü uygulamasıdır** — bir bilgisayarda (Windows/Mac/Linux)
> çalışır, telefonda veya tarayıcıda açılmaz. Zip'i bilgisayarınıza indirip
> çıkardıktan sonra yukarıdaki adımları izleyin.

Gerçek mod için ek araçlar (pytest, flake8, Docker, kubectl, vb.) sistemde
kuruluysa kullanılır; kurulu değilse uygulama çökmez, "bu araç bulunamadı"
diyerek bilgi verir.

### Bir şey ters giderse
Artık **hiçbir buton sessizce başarısız olmaz** — herhangi bir hata olursa
ekranda kırmızı bir hata penceresi çıkar ve aynı zamanda klasördeki
`error_log.txt` dosyasına kaydedilir. Sorun yaşarsanız o dosyanın içeriğini
paylaşmanız teşhisi çok hızlandırır.

## Proje yapısı

```
cicd_app/
├── main.py                      # Giriş noktası, tema/palette kurulumu
├── core/
│   └── pipeline_engine.py       # 8 aşamanın tanımı + simülasyon + gerçek mod mantığı
├── ui/
│   ├── main_window.py           # Ana pencere, aşamalar arası akışı yönetir
│   ├── pipeline_flow_view.py    # Üstteki görsel 8-daire akış (orijinal görsele benzer)
│   ├── stage_dialog.py          # Açıklama + simülasyon + "gerçek mi?" sorusu
│   ├── real_config_wizard.py    # Aşamaya özel adım adım sorular (server/tool seçimi)
│   ├── real_execution_dialog.py # Gerçek komutları çalıştırıp canlı log gösterir
│   ├── project_panel.py         # Proje klasörü seçimi + otomatik dil/araç tespiti
│   └── log_console.py           # Renkli, zaman damgalı log konsolu
└── utils/
    └── styles.py                 # Karanlık neon tema (QSS)
```

## Her aşamada gerçek modda ne olur?

| Aşama | Gerçek modda ne çalışır |
|---|---|
| CODE | `git status`, `git log`, proje dili/çatısı otomatik tespiti |
| INTEGRATE | `git branch`, `git fetch` (varsa) |
| BUILD | Dile göre: `pip install` / `npm install` / `mvn compile` / `go build`, ardından syntax kontrolü |
| TEST | `pytest` / `npm test` / `mvn test` / `go test` — **gerçek sonuç**, başarısız test pipeline'ı kırmızı işaretler |
| QUALITY | `flake8` + `pylint` (varsa) veya gerçek bir SonarQube sunucusuna bağlanma |
| PACKAGE | Gerçek Docker image build (`docker build`) veya `python -m build` ile `.whl`/`.tar.gz` |
| DEPLOY | Yerel / Docker Compose / SSH (`ssh -o BatchMode=yes ...`) / Kubernetes (`kubectl apply`) |
| MONITOR | Gerçek CPU/RAM/Disk (psutil) + Docker konteyner sağlık durumu |

Test/Build/Package/Deploy aşamaları **gerçek exit code'a** göre başarı/başarısızlık
döndürür — yani testleriniz gerçekten kırmızıysa pipeline da bunu doğru yansıtır,
"her şey yeşil" diye yalan söylemez.

## Notlar

- Hiçbir aşama gerçek modda zorla çalıştırılmaz; her zaman önce kullanıcıya sorulur.
- `pip install` gibi komutlar, ortam "externally managed" ise otomatik olarak
  `--break-system-packages` ile yeniden denenir (Debian/Ubuntu uyumluluğu için),
  ama bu bayrak her ortamda zorla kullanılmaz.
- SSH deploy, parola istemiyle asılı kalmamak için `BatchMode=yes` ve
  `ConnectTimeout=10` kullanır; anahtar tabanlı kimlik doğrulama gerekir.
- Yaklaşık 2350 satır, tamamen modüler (engine / UI bileşenleri ayrı dosyalarda).
