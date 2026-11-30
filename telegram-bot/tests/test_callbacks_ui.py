import unittest
from helpers import *
from aihbot import callbacks, ui


class CallbackGrammar(unittest.TestCase):
    def test_valid(self):
        for data, exp in (("h", ("h", ())), ("m:discover", ("m", ("discover",))), ("d:free:2", ("d", ("free", 2))),
                          ("c:writing:oss:1", ("c", ("writing", "oss", 1))), ("t:fixture-writer", ("t", ("fixture-writer",))),
                          ("a:tc:writing", ("a", ("tc", "writing"))), ("s:3", ("s", (3,)))):
            self.assertEqual(callbacks.parse(data), exp, data)

    def test_forged_or_malformed_are_rejected(self):
        for bad in ("", "zzz", "m:", "m:admin", "d:free", "d:free:0", "d:free:-1", "d:free:1:2", "c:nocat:all:1", "c:writing:all:x", "t:../../etc",
                    "t:UPPER", "t:" + "a" * 61, "a:tc:nocat", "a:sp:gold", "a:unknown", "pv:" + "x" * 41, "h:extra", "m:discover;DROP", None, 5, "é" * 40, "w:a b"):
            self.assertIsNone(callbacks.parse(bad), repr(bad))

    def test_callback_length_enforced(self):
        with self.assertRaises(ValueError): ui.Button("x", "a" * 65)
        with self.assertRaises(ValueError): ui.Button("x", "bad data!")
        with self.assertRaises(ValueError): ui.Button("x", url="http://insecure.example")
        with self.assertRaises(ValueError): ui.Button("x")


class MessageFit(unittest.TestCase):
    def test_fit_limits(self):
        self.assertLessEqual(len(ui.fit("x" * 10000)), 4096)
        self.assertEqual(ui.fit("short"), "short")
        self.assertTrue(ui.fit("   "))

    def test_pager(self):
        self.assertEqual(ui.pager_row(lambda p: f"s:{p}", 1, 1), [])
        r = ui.pager_row(lambda p: f"s:{p}", 2, 3)
        self.assertEqual([b.text for b in r], ["Prev", "2/3", "Next"])


class EveryScreenIsWithinTelegramLimits(unittest.TestCase):
    def test_walk_menu_tree(self):
        d, c, conn, ids = make()
        seen, queue, n = set(), ["h"], 0
        while queue and n < 120:
            data = queue.pop(0)
            if data in seen: continue
            seen.add(data); n += 1
            c.edited.clear()
            d.handle_update(cbq(7, data))
            self.assertTrue(c.edited, data)
            text, markup = c.edited[-1][2], c.edited[-1][3]
            self.assertLessEqual(len(text), 4096, data)
            for b in all_buttons(markup):
                if "callback_data" in b:
                    self.assertLessEqual(len(b["callback_data"].encode()), 64)
                    self.assertIsNotNone(callbacks.parse(b["callback_data"]), b["callback_data"])
                    if not b["callback_data"].startswith("a:delok"):
                        queue.append(b["callback_data"])
        self.assertGreater(len(seen), 25)
