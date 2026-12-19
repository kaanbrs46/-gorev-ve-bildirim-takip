import threading
import unittest
from datetime import date

from domain.commands import AddTaskCommand, ChangeStatusCommand, CommandManager, DeleteTaskCommand
from domain.events import TaskObserver
from domain.strategies import (DeadlineSortStrategy, PrioritySortStrategy, SortStrategy,
                               StatusSortStrategy, get_strategy, register_strategy)
from domain.task import Priority, Status, Task, User
from domain.task_list import TaskList
from infrastructure.external_clients import PushService, SmsGatewayApi, SmtpClient
from main import handle
from services.app_config import AppConfig
from services.notifier_factory import (EmailNotifierFactory, NotifierFactory, PushNotifierFactory,
                                       SmsNotifierFactory, factory_for, register_factory)
from services.notifiers import (EmailNotifierAdapter, NotificationError, Notifier,
                                PushNotifierAdapter, SmsNotifierAdapter)
from services.observers import ActivityLogObserver, NotificationObserver
from services.task_service import TaskService

USER = User("Test", "t@example.com", "+90 555 111 22 33", "tok-1")


class Base(unittest.TestCase):
    def setUp(self):
        AppConfig.reset_for_tests()


class SingletonTests(Base):
    def test_zero_log_entries(self):
        log = AppConfig().activity_log
        log.add("örnek")
        self.assertEqual(log.entries(last=0), [])

    def test_same_instance(self):
        self.assertIs(AppConfig(), AppConfig())

    def test_shared_state(self):
        AppConfig().notification_channel = "sms"
        self.assertEqual(AppConfig().notification_channel, "sms")

    def test_thread_safe_creation(self):
        AppConfig.reset_for_tests()
        ids, barrier = [], threading.Barrier(20)

        def work():
            barrier.wait()
            ids.append(id(AppConfig()))

        threads = [threading.Thread(target=work) for _ in range(20)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertEqual(len(set(ids)), 1)


class FactoryAdapterTests(Base):
    def test_factories_create_right_adapters(self):
        self.assertIsInstance(EmailNotifierFactory().create_notifier(), EmailNotifierAdapter)
        self.assertIsInstance(SmsNotifierFactory().create_notifier(), SmsNotifierAdapter)
        self.assertIsInstance(PushNotifierFactory().create_notifier(), PushNotifierAdapter)

    def test_factory_for_uses_config_channel(self):
        AppConfig().notification_channel = "push"
        self.assertIsInstance(factory_for(), PushNotifierFactory)
        self.assertIsInstance(factory_for("eposta"), EmailNotifierFactory)

    def test_unknown_channel(self):
        with self.assertRaises(ValueError):
            factory_for("telegram")

    def test_adapters_call_adaptee(self):
        smtp, sms, push = SmtpClient(), SmsGatewayApi(), PushService()
        EmailNotifierAdapter(smtp).send(USER, "m")
        SmsNotifierAdapter(sms).send(USER, "m")
        PushNotifierAdapter(push).send(USER, "m")
        self.assertEqual(smtp.outbox[0]["to"], "t@example.com")
        self.assertEqual(sms.sent[0], ("+90 555 111 22 33", "m"))
        self.assertEqual(push.pushed[0]["token"], "tok-1")

    def test_sms_truncates_long_message(self):
        gw = SmsGatewayApi()
        SmsNotifierAdapter(gw).send(USER, "x" * 500)
        self.assertEqual(len(gw.sent[0][1]), 160)

    def test_missing_contact_raises(self):
        with self.assertRaises(NotificationError):
            EmailNotifierAdapter(SmtpClient()).send(User("x"), "m")

    def test_new_channel_without_changing_existing_code(self):
        class FaxNotifier(Notifier):
            def send(self, recipient, message):
                return "fax:" + message

        class FaxFactory(NotifierFactory):
            def create_notifier(self):
                return FaxNotifier()

        register_factory("fax", FaxFactory)
        self.assertEqual(factory_for("fax").notify(USER, "x"), "fax:x")


class ObserverTests(Base):
    def make(self):
        task = Task("T", USER)
        obs = NotificationObserver()
        task.attach(obs)
        task.attach(ActivityLogObserver())
        return task, obs

    def test_status_change_notifies_and_logs(self):
        task, obs = self.make()
        task.set_status(Status.DONE)
        out = obs.drain()
        self.assertEqual(len(out), 1)
        self.assertIn("E-posta", out[0])
        self.assertTrue(any("DURUM" in e for e in AppConfig().activity_log.entries()))

    def test_same_status_no_notification(self):
        task, obs = self.make()
        self.assertFalse(task.set_status(Status.TODO))
        self.assertEqual(obs.drain(), [])

    def test_channel_switch_at_runtime(self):
        task, obs = self.make()
        AppConfig().notification_channel = "sms"
        task.set_status(Status.DONE)
        self.assertIn("SMS", obs.drain()[0])

    def test_detach(self):
        task, obs = self.make()
        task.detach(obs)
        task.set_status(Status.DONE)
        self.assertEqual(obs.drain(), [])

    def test_delivery_failure_is_reported_not_raised(self):
        task = Task("T", User("no-contact"))
        obs = NotificationObserver()
        task.attach(obs)
        task.set_status(Status.DONE)
        self.assertIn("gönderilemedi", obs.drain()[0])


class StrategyTests(Base):
    def setUp(self):
        super().setUp()
        self.a = Task("a", USER, date(2026, 12, 30), Priority.LOW)
        self.b = Task("b", USER, date(2026, 12, 20), Priority.HIGH)
        self.c = Task("c", USER, None, Priority.MEDIUM)
        self.c.status = Status.DONE
        self.all = [self.a, self.b, self.c]

    def test_deadline(self):
        self.assertEqual(DeadlineSortStrategy().sort(self.all), [self.b, self.a, self.c])

    def test_priority(self):
        self.assertEqual(PrioritySortStrategy().sort(self.all), [self.b, self.c, self.a])

    def test_status(self):
        self.assertEqual(StatusSortStrategy().sort(self.all)[-1], self.c)

    def test_context_switches_at_runtime(self):
        tl = TaskList()
        for t in self.all:
            tl.add(t)
        self.assertEqual(tl.sorted_tasks()[0], self.b)  # varsayılan: deadline
        AppConfig().default_sort = "priority"
        self.assertEqual(tl.sorted_tasks()[1], self.c)
        tl.set_strategy(DeadlineSortStrategy())
        self.assertEqual(tl.sorted_tasks()[1], self.a)

    def test_new_strategy_without_changing_context(self):
        class TitleSort(SortStrategy):
            name = "title"

            def sort(self, tasks):
                return sorted(tasks, key=lambda t: t.title, reverse=True)

        register_strategy(TitleSort)
        self.assertEqual(get_strategy("title").sort(self.all)[0], self.c)


class CommandTests(Base):
    def setUp(self):
        super().setUp()
        self.tl, self.mgr, self.task = TaskList(), CommandManager(), Task("T", USER)

    def test_add_undo_redo(self):
        self.mgr.run(AddTaskCommand(self.tl, self.task))
        self.assertEqual(len(self.tl), 1)
        self.mgr.undo()
        self.assertEqual(len(self.tl), 0)
        self.mgr.redo()
        self.assertEqual(len(self.tl), 1)

    def test_delete_restores_position(self):
        other = Task("O", USER)
        self.tl.add(self.task)
        self.tl.add(other)
        self.mgr.run(DeleteTaskCommand(self.tl, self.task))
        self.mgr.undo()
        self.assertEqual(self.tl.index_of(self.task), 0)

    def test_status_undo_triggers_observers(self):
        obs = NotificationObserver()
        self.task.attach(obs)
        self.mgr.run(ChangeStatusCommand(self.task, Status.DONE))
        self.mgr.undo()
        self.assertEqual(self.task.status, Status.TODO)
        out = obs.drain()
        self.assertEqual(len(out), 2)
        self.assertIn("geri alındı", out[1])

    def test_new_command_clears_redo(self):
        self.mgr.run(AddTaskCommand(self.tl, self.task))
        self.mgr.undo()
        self.mgr.run(AddTaskCommand(self.tl, Task("N", USER)))
        self.assertIsNone(self.mgr.redo())

    def test_failed_undo_can_be_retried(self):
        self.mgr.run(AddTaskCommand(self.tl, self.task))
        self.tl.remove(self.task)
        with self.assertRaises(ValueError):
            self.mgr.undo()
        self.assertEqual(len(self.mgr.history()), 1)
        self.tl.add(self.task)
        self.assertIsNotNone(self.mgr.undo())
        self.assertEqual(len(self.tl), 0)

    def test_empty_stacks(self):
        self.assertIsNone(self.mgr.undo())
        self.assertIsNone(self.mgr.redo())

    def test_commands_are_logged(self):
        self.mgr.run(AddTaskCommand(self.tl, self.task))
        self.mgr.undo()
        log = "\n".join(AppConfig().activity_log.entries())
        self.assertIn("ÇALIŞTIR", log)
        self.assertIn("GERİ AL", log)


class IntegrationTests(Base):
    def test_full_flow_via_cli(self):
        svc = TaskService()
        handle(svc, 'ekle "Rapor" 25.12.2026 yuksek')
        i = svc.list_tasks()[0].id
        self.assertIn("[BİLDİRİM] E-posta", handle(svc, f"durum {i} bitti"))
        handle(svc, "kanal sms")
        self.assertIn("[BİLDİRİM] SMS", handle(svc, "geri"))
        self.assertIn("Yapılacak", handle(svc, "listele"))
        self.assertIn("Silindi", handle(svc, f"sil {i}"))
        self.assertIn("Görev yok", handle(svc, "listele"))
        self.assertIn("Geri alındı", handle(svc, "geri"))
        self.assertIn("Rapor", handle(svc, "listele"))

    def test_invalid_profile_does_not_apply_partial_changes(self):
        svc = TaskService()
        original = svc.user.name
        self.assertIn("Hata", handle(svc, "profil ad=Yeni bilinmeyen=x"))
        self.assertEqual(svc.user.name, original)

    def test_extra_arguments_do_not_change_tasks_or_settings(self):
        svc = TaskService()
        self.assertIn("Hata", handle(svc, 'ekle "Rapor" - orta fazla'))
        self.assertEqual(svc.list_tasks(), [])
        self.assertIn("Hata", handle(svc, "kanal sms fazla"))
        self.assertEqual(AppConfig().notification_channel, "email")

    def test_invalid_undo_and_redo_leave_history_untouched(self):
        svc = TaskService()
        handle(svc, 'ekle "Rapor"')
        self.assertIn("Hata", handle(svc, "geri fazla"))
        self.assertEqual(len(svc.list_tasks()), 1)
        self.assertIn("Geri alındı", handle(svc, "geri"))
        self.assertIn("Hata", handle(svc, "redo fazla"))
        self.assertEqual(svc.list_tasks(), [])
        self.assertIn("Yinelendi", handle(svc, "ileri"))
        self.assertEqual(len(svc.list_tasks()), 1)

    def test_observer_failure_preserves_status_history_and_other_observers(self):
        class FailingObserver(TaskObserver):
            def update(self, event):
                raise RuntimeError("test observer failure")

        class RecordingObserver(TaskObserver):
            def __init__(self):
                self.statuses = []

            def update(self, event):
                self.statuses.append(event.new_status)

        svc = TaskService()
        task = svc.create_task("Rapor")
        recorder = RecordingObserver()
        task.attach(FailingObserver())
        task.attach(recorder)

        with self.assertLogs("domain.events", level="ERROR") as errors:
            svc.change_status(task.id, Status.DONE)
            self.assertEqual(len(svc.commands.history()), 2)
            self.assertIsNotNone(svc.undo())
            self.assertIs(task.status, Status.TODO)
            self.assertEqual(len(svc.commands.history()), 1)
            self.assertIsNotNone(svc.redo())
            self.assertIs(task.status, Status.DONE)
            self.assertEqual(len(svc.commands.history()), 2)

        self.assertEqual(len(errors.records), 3)
        self.assertEqual(recorder.statuses, [Status.DONE, Status.TODO, Status.DONE])
        self.assertEqual(len(svc.drain_notifications()), 3)

    def test_cli_errors_do_not_crash(self):
        svc = TaskService()
        self.assertIn("Hata", handle(svc, "durum 99 bitti"))
        self.assertIn("Hata", handle(svc, "kanal telegram"))
        self.assertIn("Hata", handle(svc, 'ekle "x" 32.13.2026'))
        self.assertIn("Bilinmeyen", handle(svc, "zzz"))
        with self.assertRaises(EOFError):
            handle(svc, "cikis")


if __name__ == "__main__":
    unittest.main()
