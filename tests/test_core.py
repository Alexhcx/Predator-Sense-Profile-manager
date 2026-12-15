"""Unit tests for PredatorSense Profile Manager core modules."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from predator_manager.i18n import (
    LANG_EN,
    LANG_PT_BR,
    TRANSLATIONS,
    get_language,
    load_language_preference,
    set_language,
    tr,
)
from predator_manager.models import find_profile_conflicts, profile_summary
from predator_manager.scanner import (
    resolve_dropped_paths,
    scan_folder_for_executables,
)
from predator_manager.storage import PredatorSenseStore


SAMPLE_CONFIG = {
    "FavoriteColors": ["#deddd9"],
    "Scenario": {
        "active": 0,
        "select": 0,
        "profiles": [
            {
                "name": "Utilização diária",
                "appNames": [],
                "enabled": False,
                "opMode": 1,
                "fanControl": {"mode": 0},
            },
            {
                "name": "Jogos Simples",
                "appNames": [r"D:\Games\Underrail\underrail.exe"],
                "enabled": True,
                "opMode": 1,
                "fanControl": {"mode": 0},
            },
            {
                "name": "Jogos Pesados",
                "appNames": [
                    r"D:\Steam\Stalker2\Binaries\Win64\Stalker2-Win64-Shipping.exe"
                ],
                "enabled": True,
                "opMode": 4,
                "fanControl": {"mode": 1},
            },
        ],
    },
}


class TestPredatorStorage(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.pool = self.root / "ProfilePool"
        self.backups = self.root / "backups"
        self.pool.mkdir()
        (self.pool / "config.json").write_text(
            json.dumps(SAMPLE_CONFIG, indent="\t", ensure_ascii=False),
            encoding="utf-8",
        )
        (self.pool / "UserAppInfo.json").write_text("[]", encoding="utf-8")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_offline_add_move_remove_and_backup_restore(self) -> None:
        store = PredatorSenseStore(profile_pool_dir=self.pool, backup_root=self.backups)
        store.load(try_live=False)
        self.assertEqual(len(store.profiles), 3)

        # Add 15 apps (> official 12-app UI limit)
        new_exes = [rf"D:\Games\Game{i}\Game{i}.exe" for i in range(15)]
        added, skipped = store.add_apps_to_profile(2, new_exes)
        self.assertEqual(len(added), 15)
        self.assertEqual(len(skipped), 0)
        self.assertEqual(len(store.profiles[2]["appNames"]), 16)

        # Verify UserAppInfo synced and extra keys in config.json preserved
        disk_cfg = json.loads((self.pool / "config.json").read_text(encoding="utf-8"))
        self.assertEqual(disk_cfg["FavoriteColors"], ["#deddd9"])
        self.assertEqual(len(disk_cfg["Scenario"]["profiles"][2]["appNames"]), 16)

        disk_user_apps = json.loads(
            (self.pool / "UserAppInfo.json").read_text(encoding="utf-8")
        )
        self.assertEqual(len(disk_user_apps), 15)

        # Move one app from Jogos Pesados (2) to Jogos Simples (1)
        moved = store.move_apps(2, 1, [r"D:\Games\Game0\Game0.exe"])
        self.assertEqual(moved, 1)
        self.assertIn(r"D:\Games\Game0\Game0.exe", store.profiles[1]["appNames"])
        self.assertNotIn(r"D:\Games\Game0\Game0.exe", store.profiles[2]["appNames"])

        # Remove app and check unused UserAppInfo cleanup
        removed = store.remove_apps_from_profile(1, [r"D:\Games\Game0\Game0.exe"])
        self.assertEqual(removed, 1)
        remaining_ids = {u["id"] for u in store.user_apps}
        self.assertNotIn(r"D:\Games\Game0\Game0.exe", remaining_ids)

        # Restore earliest backup (before adding the 15 games)
        backups = store.list_backups()
        self.assertGreaterEqual(len(backups), 3)
        store.restore_backup(backups[-1])
        self.assertEqual(len(store.profiles[2]["appNames"]), 1)

    def test_manual_backup_creation(self) -> None:
        store = PredatorSenseStore(profile_pool_dir=self.pool, backup_root=self.backups)
        store.load(try_live=False)
        manual_dir = store.create_backup(manual=True)
        self.assertIsNotNone(manual_dir)
        assert manual_dir is not None
        self.assertTrue(manual_dir.name.endswith("_manual"))
        self.assertTrue((manual_dir / "config.json").exists())
        self.assertIn(manual_dir, store.list_backups())

    def test_conflict_detection_and_cross_profile_move(self) -> None:
        store = PredatorSenseStore(profile_pool_dir=self.pool, backup_root=self.backups)
        store.load(try_live=False)

        # underrail.exe is in profile 1 (enabled), so adding to profile 2 is shadowed!
        conflicts = find_profile_conflicts(
            store.profiles, 2, r"D:\Games\Underrail\underrail.exe"
        )
        self.assertEqual(len(conflicts), 1)
        self.assertTrue(conflicts[0].blocks_current)
        self.assertEqual(conflicts[0].other_profile_name, "Jogos Simples")

        # Adding with remove_from_other_profiles=True moves it cleanly
        added, _ = store.add_apps_to_profile(
            2, [r"D:\Games\Underrail\underrail.exe"], remove_from_other_profiles=True
        )
        self.assertEqual(len(added), 1)
        self.assertEqual(len(store.profiles[1]["appNames"]), 0)
        self.assertIn(r"D:\Games\Underrail\underrail.exe", store.profiles[2]["appNames"])


class TestScanner(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.game_dir = Path(self._tmp.name) / "Stalker2"
        self.game_dir.mkdir()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_unreal_shipping_ranks_first(self) -> None:
        # Create realistic Unreal Engine folder structure
        shipping = self.game_dir / "Stalker2" / "Binaries" / "Win64" / "Stalker2-Win64-Shipping.exe"
        shipping.parent.mkdir(parents=True)
        shipping.write_bytes(b"0" * (10 * 1024 * 1024))  # 10 MB

        launcher = self.game_dir / "Stalker2Launcher.exe"
        launcher.write_bytes(b"0" * (500 * 1024))

        crash = self.game_dir / "Engine" / "Binaries" / "Win64" / "CrashReportClient.exe"
        crash.parent.mkdir(parents=True)
        crash.write_bytes(b"0" * (2 * 1024 * 1024))

        unins = self.game_dir / "unins000.exe"
        unins.write_bytes(b"0" * (1 * 1024 * 1024))

        redist = self.game_dir / "_CommonRedist" / "vcredist_x64.exe"
        redist.parent.mkdir(parents=True)
        redist.write_bytes(b"0" * (15 * 1024 * 1024))

        candidates = scan_folder_for_executables(self.game_dir)
        # _CommonRedist should be completely skipped
        names = [c.path.name for c in candidates]
        self.assertNotIn("vcredist_x64.exe", names)

        # Shipping exe must rank #1 and be recommended
        self.assertEqual(candidates[0].path, shipping)
        self.assertTrue(candidates[0].recommended)
        self.assertIn("Unreal", candidates[0].tag)

        # Crash/uninstaller must be marked noise
        by_name = {c.path.name: c for c in candidates}
        self.assertTrue(by_name["CrashReportClient.exe"].is_noise)
        self.assertTrue(by_name["unins000.exe"].is_noise)

    def test_resolve_dropped_paths(self) -> None:
        exe = self.game_dir / "MyGame.exe"
        exe.write_bytes(b"MZ")
        txt = self.game_dir / "readme.txt"
        txt.write_text("hi", encoding="utf-8")

        res = resolve_dropped_paths([exe, self.game_dir, txt])
        self.assertEqual(res.direct_exes, [exe])
        self.assertEqual(len(res.folders_to_scan), 1)
        self.assertEqual(res.folders_to_scan[0][0], self.game_dir)
        self.assertEqual(len(res.warnings), 1)


class TestI18n(unittest.TestCase):
    def tearDown(self) -> None:
        set_language(LANG_PT_BR, persist=False)

    def test_translation_key_parity(self) -> None:
        pt_keys = set(TRANSLATIONS[LANG_PT_BR].keys())
        en_keys = set(TRANSLATIONS[LANG_EN].keys())
        self.assertEqual(pt_keys, en_keys)

    def test_language_persistence_and_switching(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            settings_file = Path(tmp) / "settings.json"
            set_language(LANG_EN, persist=True, settings_path=settings_file)
            self.assertEqual(get_language(), LANG_EN)
            self.assertEqual(tr("btn_reload"), "Reload")
            self.assertEqual(
                profile_summary({"opMode": 4, "fanControl": {"mode": 1}}),
                "Turbo • Fan: Custom",
            )

            # Reset in memory and reload from disk
            set_language(LANG_PT_BR, persist=False)
            self.assertEqual(tr("btn_reload"), "Recarregar")
            loaded = load_language_preference(settings_path=settings_file)
            self.assertEqual(loaded, LANG_EN)
            self.assertEqual(get_language(), LANG_EN)


if __name__ == "__main__":
    unittest.main()
