# Görev ve Bildirim Takip Uygulaması

Görev ekleme, silme ve durum değişikliklerini komut satırından yöneten bir Tasarım Kalıpları dersi projesi. Command işlem geçmişini, Singleton ise bildirim ve sıralama tercihlerini ve ortak etkinlik kaydını yönetir.

## Çalıştırma

Python 3.8 veya üzeri ve standart kütüphane yeterlidir. Proje dizininde aşağıdaki komutları çalıştırabilirsin.

```sh
python main.py
python main.py --demo
python -m unittest discover -v
```

Etkileşimli modda `yardim` komutuyla seçenekleri listeleyebilirsin. Yeni bir oturumda aşağıdaki akış, durum değişikliğini farklı bildirim kanallarıyla geri alıp yinelemeyi gösterir.

```text
ekle "Raporu yaz" 25.12.2026 yuksek
durum 1 devam
kanal sms
geri
ileri
sirala oncelik
listele
gecmis
log
cikis
```

E-posta, SMS ve push adapter’ları yerel servis taklitlerini kullanır. Görevler, ayarlar ve etkinlik kaydı oturum boyunca bellekte tutulur.

## Kalıplar

| Kalıp | Dosya | Roller |
|---|---|---|
| Factory Method | services/notifier_factory.py | Creator: NotifierFactory; ConcreteCreator: Email/Sms/PushNotifierFactory; Product: Notifier |
| Adapter | services/notifiers.py, infrastructure/external_clients.py | Target: Notifier; Adapter: Email/Sms/PushNotifierAdapter; Adaptee: SmtpClient, SmsGatewayApi, PushService |
| Observer | domain/events.py, services/observers.py | Subject: TaskSubject/Task; Observer: TaskObserver; ConcreteObserver: NotificationObserver, ActivityLogObserver |
| Strategy | domain/strategies.py, domain/task_list.py | Context: TaskList; Strategy: SortStrategy; Concrete: Deadline/Priority/StatusSortStrategy |
| Command (yeni) | domain/commands.py | Command; Add/Delete/ChangeStatusCommand; Invoker: CommandManager; Receiver: TaskList, Task |
| Singleton (yeni) | services/app_config.py | AppConfig (kanal tercihi, varsayılan sıralama, ActivityLog) |

## Akış
`durum` komutu -> CommandManager ChangeStatusCommand'ı çalıştırır (Command) -> Task gözlemcileri bilgilendirir (Observer)
-> NotificationObserver kanalı AppConfig'ten okur (Singleton), NotifierFactory'den Notifier ister (Factory Method)
-> Notifier dış servisi saran adapter'dır (Adapter). `listele` aktif SortStrategy ile sıralar (Strategy).
`geri` önceki durumu, `ileri` ise yeni durumu uygular. Her durum değişikliği o anda seçili kanaldan bir bildirim üretir ve etkinlik kaydına eklenir.

## Genişletme
- Yeni kanal: Notifier + NotifierFactory yaz, `register_factory("ad", Fabrika)`.
- Yeni sıralama: SortStrategy'den türet, `register_strategy(Sinif)`.
- Yeni tepki: TaskObserver'dan türet, `task.attach(...)`.
