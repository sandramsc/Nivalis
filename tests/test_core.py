from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, date, time
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from PIL import Image, ImageDraw

from holiday.art import envelope, letter_card, wrap, font
from holiday.letters import generate_letters
from holiday.schedule import due_slot
from holiday.storage import Store


class LettersAndArt(unittest.TestCase):
    def test_pool_unique(self):
        pool = generate_letters()
        self.assertEqual(len(pool), 4096)
        self.assertEqual(len(set(pool)), len(pool))
        for letter in pool:
            self.assertEqual(len(letter.split("\n\n")), 3)
            self.assertLess(len(letter), 4096)

    def test_render_longest(self):
        body = max(generate_letters(), key=len)
        with Image.open(letter_card(body)) as im:
            self.assertEqual(im.format, "PNG")
            self.assertGreaterEqual(im.height, 880)
            im.verify()

    def test_layout_all_combinations(self):
        d = ImageDraw.Draw(Image.new("RGB", (1, 1)))
        f = font("DejaVuSerif.ttf", 31)
        # Each unique paragraph only needs to be measured once.
        for p in set(p for body in generate_letters() for p in body.split("\n\n")):
            for line in wrap(d, p, f, 840):
                self.assertLessEqual(d.textlength(line, font=f), 840)

    def test_envelope(self):
        with Image.open(envelope()) as im:
            self.assertEqual(im.size, (1200, 675))
            im.verify()


class Storage(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "db.sqlite"
        self.store = Store(self.path, 123)
        self.store.initialize()

    def test_disabled_default(self):
        self.assertEqual(self.store.settings()["state"], "idle")
        self.assertEqual(self.store.claim([1, 2], "slot", "day", 50, 25), ([], False))

    def test_1500_unique_assignments(self):
        letters = [self.store.letter(i) for i in range(1500)]
        self.assertNotIn(None, letters)
        self.assertEqual(len(set(letters)), 1500)
        new_store = Store(self.path, 123)
        new_store.initialize()
        self.assertEqual(new_store.letter(42), letters[42])

    def test_concurrent_assignments(self):
        with ThreadPoolExecutor(max_workers=8) as pool:
            responses = list(pool.map(self.store.letter, [1] * 10 + list(range(2, 42))))
        self.assertEqual(len(set(responses[:10])), 1)
        self.assertEqual(len(set(responses)), 41)

    def test_guild_isolation(self):
        with self.assertRaises(ValueError):
            Store(self.path, 456).initialize()

    def test_exclusions_limits_restart_and_uncertain(self):
        self.store.set_settings(state="running")
        self.store.optout(2)
        self.store.letter(3)
        members = list(range(1, 111))
        ids, _ = self.store.claim(members, "day1T12", "day1", 50, 25)
        self.assertEqual(len(ids), 25)
        self.assertNotIn(2, ids)
        self.assertNotIn(3, ids)
        # Simulate crash before acknowledging Discord send.
        other = Store(self.path, 123)
        other.initialize()
        self.assertEqual(other.claim(members, "day1T12", "day1", 50, 25), ([], False))
        next_ids, _ = other.claim(members, "day1T18", "day1", 50, 25)
        self.assertEqual(len(next_ids), 25)
        self.assertFalse(set(ids) & set(next_ids))
        other.finish("day1T18", True)
        self.assertEqual(other.claim(members, "day1T20", "day1", 50, 25)[0], [])
        third, _ = other.claim(members, "day2T12", "day2", 50, 25)
        self.assertFalse(set(third) & set(ids + next_ids))
        self.assertEqual(other.status()["sent"], 25)
        self.assertEqual(other.status()["uncertain"], 50)

    def test_optout_after_queueing(self):
        self.store.set_settings(state="running")
        ids, _ = self.store.claim([1, 2, 3], "a", "day", 1, 1)
        remain = set([1, 2, 3]) - set(ids)
        excluded = remain.pop()
        self.store.optout(excluded)
        next_ids, _ = self.store.claim([1, 2, 3], "b", "day2", 50, 25)
        self.assertEqual(set(next_ids), remain)
        self.assertEqual(self.store.claim([1, 2, 3], "c", "day3", 50, 25), ([], True))
        self.assertEqual(self.store.settings()["state"], "complete")

    def test_concurrent_delivery_slot(self):
        self.store.set_settings(state="running")
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(
                pool.map(
                    lambda _: self.store.claim(range(100), "a", "day", 50, 25), range(2)
                )
            )
        self.assertEqual(sorted(len(x[0]) for x in results), [0, 25])

    def test_paused_no_claim(self):
        self.store.set_settings(state="paused")
        self.assertEqual(self.store.claim([1], "a", "day", 50, 25), ([], False))


class Schedule(unittest.TestCase):
    def test_window(self):
        d = date(2027, 1, 1)
        slots = (time(12), time(18))
        self.assertIsNone(due_slot(datetime(2027, 1, 1, 11, 59), slots, d))
        self.assertEqual(
            due_slot(datetime(2027, 1, 1, 12, 9), slots, d), "2027-01-01T12:00"
        )
        self.assertIsNone(due_slot(datetime(2027, 1, 1, 12, 10), slots, d))
        self.assertIsNone(due_slot(datetime(2027, 1, 2, 12), slots, d))
