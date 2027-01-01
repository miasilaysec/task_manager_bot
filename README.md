# Task Manager Bot

Küçük ekiplerin görevlerini Discord üzerinden yönetmesini sağlayan bot. Görevler SQLite veritabanında saklanır.

## Komutlar

| Komut | Ne yapar |
| --- | --- |
| `!add_task <description>` | Yeni görev ekler (en fazla 200 karakter) |
| `!show_tasks` | Bütün görevleri durumlarıyla listeler |
| `!complete_task <task_id>` | Görevi tamamlandı olarak işaretler ve kullanıcıyı kutlar |
| `!delete_task <task_id>` | Görevi siler |
| `!celebrate <task_id>` | Tamamlanan görev için rozet görseli üretip kanalda paylaşır |

## Kurulum

Python 3.11 veya üstü gerekir.

**1. Bağımlılıkları kurun**

Windows (PowerShell):

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

macOS / Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

**2. Discord botunu oluşturun**

1. [Discord Developer Portal](https://discord.com/developers/applications)'da **New Application** ile bir uygulama açın.
2. **Bot** sayfasında **Message Content Intent** seçeneğini açın. Kapalı kalırsa bot başlamaz.
3. Aynı sayfada **Reset Token** ile token alın.
4. **OAuth2 > URL Generator** sayfasında `bot` kapsamını, ardından *View Channels*, *Send Messages* ve *Attach Files* izinlerini seçin. Oluşan bağlantıyla botu sunucunuza ekleyin.

**3. Anahtarları girin**

`.env.example` dosyasını `.env` adıyla kopyalayıp doldurun:

```
DISCORD_TOKEN=...
REVE_API_KEY=...
```

`.env` dosyası `.gitignore` içindedir; anahtarlarınızı depoya yüklemeyin.

## Başlatma

```powershell
.venv\Scripts\python bot.py
```

macOS / Linux: `.venv/bin/python bot.py`

## Testler

```powershell
.venv\Scripts\python run_tests.py
```

Her test geçici bir klasördeki kendi veritabanını kullanır. Testler Discord'a veya Reve'ye bağlanmaz, bu yüzden token ve API anahtarı gerekmez.

## Reve API hakkında

`!celebrate` görseli Reve API ile üretir. Anahtar yoksa, kredi bittiyse veya servis cevap vermiyorsa bot rozeti Pillow ile kendisi çizer ve bunu mesajında belirtir. 31 Aralık 2026'da yapılan denemede `api.reve.com` 503 hatası döndürdü; bu nedenle Reve entegrasyonu gerçek servisle değil, yerel bir sahte sunucuyla test edildi.

## Proje yapısı

```
task_manager_bot/
├── bot.py            # Discord komutları ve hata mesajları
├── database.py       # SQLite işlemleri
├── celebration.py    # Reve API istemcisi ve yedek rozet
├── images/           # Üretilen rozetler
├── tests/
├── requirements.txt
├── .env.example
└── run_tests.py
```

`database.py` Discord'dan bağımsızdır; böylece görev mantığı bot çalıştırılmadan test edilebilir.
