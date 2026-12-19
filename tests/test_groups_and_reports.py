import unittest
from datetime import date

from domain.task import Status
from main import handle
from services.app_config import AppConfig
from services.task_service import TaskService


class GroupAndReportTests(unittest.TestCase):
    def setUp(self):
        AppConfig.reset_for_tests()
        self.service = TaskService()

    def test_parent_report_includes_nested_tasks_and_excludes_unrelated_tasks(self):
        svc = self.service
        svc.create_group("Teslim")
        svc.create_group("Belgeler", "Teslim")
        svc.create_group("Kaynaklar", "Belgeler")
        earlier = svc.create_task("Kaynakça", date(2026, 12, 20))
        later = svc.create_task("Rapor", date(2026, 12, 27))
        svc.create_task("Alışveriş")
        svc.add_to_group(later.id, "Belgeler")
        svc.add_to_group(earlier.id, "Kaynaklar")

        report = svc.report("detay", "Teslim")
        self.assertIn("Toplam: 2", report)
        self.assertLess(report.index("Kaynakça"), report.index("Rapor", report.index("ID")))
        self.assertNotIn("Alışveriş", report)
        self.assertIn("Kaynaklar (üst grup: Belgeler)", svc.list_groups())

    def test_delete_undo_and_redo_keep_group_report_consistent(self):
        svc = self.service
        svc.create_group("Teslim")
        task = svc.create_task("Rapor")
        svc.add_to_group(task.id, "Teslim")
        svc.delete_task(task.id)
        self.assertIn("Toplam: 0", svc.report("özet", "Teslim"))
        svc.undo()
        self.assertIn("Toplam: 1", svc.report("özet", "Teslim"))
        svc.redo()
        self.assertIn("Toplam: 0", svc.report("özet", "Teslim"))

    def test_both_report_types_share_current_status_counts(self):
        svc = self.service
        task = svc.create_task("Biten görev")
        svc.create_task("Açık görev")
        svc.change_status(task.id, Status.DONE)
        summary = svc.report("özet")
        detail = svc.report("detay")
        self.assertEqual(summary.splitlines()[1:3], detail.splitlines()[1:3])
        self.assertIn("Tamamlanma: %50.0", summary)
        self.assertNotIn("Biten görev", summary)
        self.assertIn("Biten görev", detail)
        self.assertIn("Açık görev", detail)
        svc.undo()
        self.assertIn("Tamamlanma: %0.0", svc.report("ozet"))

    def test_rejects_invalid_groups_and_duplicate_membership(self):
        svc = self.service
        self.assertIn("Hata", handle(svc, 'grup "Alt" "Olmayan"'))
        self.assertEqual(svc.list_groups(), [])
        self.assertIn("oluşturuldu", handle(svc, 'grup "Teslim"'))
        self.assertIn("Hata", handle(svc, 'grup "teslim"'))
        self.assertIn("Hata", handle(svc, 'gruba 999 "Teslim"'))
        task = svc.create_task("Rapor")
        self.assertIn("eklendi", handle(svc, f'gruba {task.id} "Teslim"'))
        self.assertIn("Hata", handle(svc, f'gruba {task.id} "Teslim"'))
        self.assertIn("Hata", handle(svc, "rapor gecersiz"))

    def test_cli_empty_group_reports(self):
        svc = self.service
        handle(svc, 'grup "Boş Grup"')
        self.assertIn("Tamamlanma: %0.0", handle(svc, 'rapor ozet "Boş Grup"'))
        self.assertIn("Görev yok.", handle(svc, 'rapor detay "Boş Grup"'))
