"""Görev ve Bildirim Takip Uygulaması - komut satırı arayüzü.

Kullanım:
    python main.py          etkileşimli mod
    python main.py --demo   hazır senaryoyu çalıştırır
"""
import shlex
import sys
from typing import List

from domain.strategies import available_strategies, get_strategy
from domain.task import Priority, Status
from domain.utils import normalize, parse_date
from services.app_config import AppConfig
from services.notifier_factory import available_channels
from services.reports import render
from services.task_service import TaskService

HELP = """Komutlar:
  ekle "başlık" [son_tarih|-] [öncelik]   Görev ekler (tarih: GG.AA.YYYY, öncelik: dusuk/orta/yuksek)
  listele                                 Görevleri seçili sıralamayla listeler
  durum <id> <yapilacak|devam|bitti>      Görev durumunu değiştirir (bildirim gönderir)
  sil <id>                                Görevi siler
  geri                                    Son işlemi geri alır
  ileri                                   Geri alınan işlemi yineler
  sirala [tarih|oncelik|durum]            Sıralama ölçütünü gösterir / değiştirir
  kanal [email|sms|push]                  Bildirim kanalını gösterir / değiştirir
  profil [ad=.. email=.. telefon=.. token=..]   Kullanıcı bilgilerini gösterir / günceller
  grup "ad" ["üst grup"]                 Grup veya alt grup oluşturur
  gruba <görev_id> "grup"                 Görevi gruba ekler
  gruplar                                 Grup adlarını ve üst grupları listeler
  rapor <ozet|detay> ["grup"]            Tüm görevler veya bir grup için rapor üretir
  gecmis                                  Geri alınabilir işlemleri listeler
  log                                     Etkinlik kaydını gösterir
  yardim | cikis"""

ALIASES = {
    "add": "ekle", "list": "listele", "status": "durum", "delete": "sil", "undo": "geri",
    "redo": "ileri", "sort": "sirala", "channel": "kanal", "profile": "profil",
    "history": "gecmis", "help": "yardim", "exit": "cikis", "quit": "cikis",
}


def _need(args: List[str], n: int, usage: str, maximum: int) -> None:
    if len(args) < n:
        raise ValueError(f"Eksik argüman. Kullanım: {usage}")
    if len(args) > maximum:
        raise ValueError(f"Fazla argüman. Kullanım: {usage}")


def cmd_ekle(svc: TaskService, args: List[str]) -> str:
    _need(args, 1, 'ekle "başlık" [son_tarih] [öncelik]', 3)
    deadline = parse_date(args[1]) if len(args) > 1 else None
    priority = Priority.parse(args[2]) if len(args) > 2 else Priority.MEDIUM
    task = svc.create_task(args[0], deadline, priority)
    return f"Eklendi: #{task.id} {task.title}"


def cmd_listele(svc: TaskService, args: List[str]) -> str:
    return f"Sıralama: {svc.tasks.strategy.label}\n" + render(svc.list_tasks())


def cmd_durum(svc: TaskService, args: List[str]) -> str:
    _need(args, 2, "durum <id> <durum>", 2)
    task = svc.change_status(int(args[0]), Status.parse(args[1]))
    return f"#{task.id} -> {task.status.label}"


def cmd_sil(svc: TaskService, args: List[str]) -> str:
    _need(args, 1, "sil <id>", 1)
    return f"Silindi: #{svc.delete_task(int(args[0])).id}"


def cmd_geri(svc: TaskService, args: List[str]) -> str:
    done = svc.undo()
    return f"Geri alındı: {done}" if done else "Geri alınacak işlem yok."


def cmd_ileri(svc: TaskService, args: List[str]) -> str:
    done = svc.redo()
    return f"Yinelendi: {done}" if done else "Yinelenecek işlem yok."


def cmd_sirala(svc: TaskService, args: List[str]) -> str:
    _need(args, 0, "sirala [tarih|oncelik|durum]", 1)
    if args:
        svc.set_sort(args[0])
    return (f"Sıralama: {get_strategy(AppConfig().default_sort).label}\n"
            f"Seçenekler: {', '.join(available_strategies())} (tarih, oncelik, durum da olur)")


def cmd_kanal(svc: TaskService, args: List[str]) -> str:
    _need(args, 0, "kanal [email|sms|push]", 1)
    if args:
        svc.set_channel(args[0])
    return f"Bildirim kanalı: {AppConfig().notification_channel}\nSeçenekler: {', '.join(available_channels())}"


def cmd_profil(svc: TaskService, args: List[str]) -> str:
    fields = {"ad": "name", "email": "email", "telefon": "phone", "token": "device_token"}
    updates = {}
    for arg in args:
        key, sep, value = arg.partition("=")
        field = fields.get(normalize(key))
        if not sep or field is None:
            raise ValueError(f"Geçersiz alan: '{key}' (ad=, email=, telefon=, token=)")
        updates[field] = value
    for field, value in updates.items():
        setattr(svc.user, field, value)
    u = svc.user
    return f"Ad: {u.name}\nE-posta: {u.email or '-'}\nTelefon: {u.phone or '-'}\nCihaz token: {u.device_token or '-'}"


def cmd_grup(svc: TaskService, args: List[str]) -> str:
    _need(args, 1, 'grup "ad" ["üst grup"]', 2)
    group = svc.create_group(args[0], args[1] if len(args) == 2 else None)
    return f"Grup oluşturuldu: {group.name}"


def cmd_gruba(svc: TaskService, args: List[str]) -> str:
    _need(args, 2, 'gruba <görev_id> "grup"', 2)
    group = svc.add_to_group(int(args[0]), args[1])
    return f"#{args[0]} gruba eklendi: {group.name}"


def cmd_gruplar(svc: TaskService, args: List[str]) -> str:
    return "\n".join(svc.list_groups()) or "Grup yok."


def cmd_rapor(svc: TaskService, args: List[str]) -> str:
    _need(args, 1, 'rapor <ozet|detay> ["grup"]', 2)
    return svc.report(args[0], args[1] if len(args) == 2 else None)


def cmd_gecmis(svc: TaskService, args: List[str]) -> str:
    items = svc.commands.history()
    return "\n".join(f"{i}. {d}" for i, d in enumerate(items, 1)) if items else "Geçmiş boş."


def cmd_log(svc: TaskService, args: List[str]) -> str:
    entries = AppConfig().activity_log.entries(last=20)
    return "\n".join(entries) if entries else "Kayıt yok."


def cmd_yardim(svc: TaskService, args: List[str]) -> str:
    return HELP


HANDLERS = {n[4:]: f for n, f in globals().items() if n.startswith("cmd_")}
NO_ARGUMENT_COMMANDS = {"listele", "geri", "ileri", "gecmis", "log", "yardim", "cikis", "gruplar"}


def handle(svc: TaskService, line: str) -> str:
    """Tek bir komut satırını işler ve çıktıyı döndürür. Çıkış için EOFError fırlatır."""
    try:
        parts = shlex.split(line)
    except ValueError:
        return "Hata: tırnak işaretleri kapatılmamış."
    if not parts:
        return ""
    name = normalize(parts[0])
    name = ALIASES.get(name, name)
    if name in NO_ARGUMENT_COMMANDS and len(parts) > 1:
        return f"Hata: Fazla argüman. Kullanım: {name}"
    if name == "cikis":
        raise EOFError
    handler = HANDLERS.get(name)
    if handler is None:
        return f"Bilinmeyen komut: '{parts[0]}'. Yardım için: yardim"
    try:
        out = handler(svc, parts[1:])
    except ValueError as exc:
        out = f"Hata: {exc}"
    notes = svc.drain_notifications()
    if notes:
        out += "\n" + "\n".join(f"  [BİLDİRİM] {n}" for n in notes)
    return out


DEMO = [
    'ekle "Hata düzeltme" 20.12.2026 yuksek',
    'ekle "Toplantı notları" 19.12.2026 dusuk',
    'ekle "Rapor teslimi" 25.12.2026 orta',
    "listele",
    "durum 1 devam",
    "kanal sms",
    "durum 1 bitti",
    "geri",
    "kanal push",
    "ileri",
    "sirala oncelik",
    "listele",
    "sil 2",
    "geri",
    "listele",
    'grup "Teslim"',
    'grup "Belgeler" "Teslim"',
    'gruba 3 "Belgeler"',
    "gruplar",
    'rapor ozet "Teslim"',
    'rapor detay "Teslim"',
    "gecmis",
    "log",
]


def main(argv: List[str]) -> None:
    svc = TaskService()
    if "--demo" in argv:
        for line in DEMO:
            print(f"\n> {line}")
            print(handle(svc, line))
        return
    print("Görev ve Bildirim Takip Uygulaması. Yardım için: yardim")
    while True:
        try:
            line = input("> ")
        except (EOFError, KeyboardInterrupt):
            break
        try:
            out = handle(svc, line)
        except EOFError:
            break
        if out:
            print(out)
    print("Görüşürüz.")


if __name__ == "__main__":
    main(sys.argv[1:])
