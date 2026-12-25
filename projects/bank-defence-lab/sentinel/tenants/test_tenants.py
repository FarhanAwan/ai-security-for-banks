"""py -X utf8 -m unittest test_tenants -v
The sign-in needs no database. The desk tests need SQL Server and are skipped where it is missing."""
import unittest

import desk
import signin

KEY = b"k" * 32
T0 = 1_800_000_000


class SignIn(unittest.TestCase):
    def setUp(self): self.token = signin.issue("dania", KEY, T0)

    def test_good_token(self):
        self.assertEqual(signin.read(self.token, KEY, T0), ("dania", "noor", "analyst"))

    def test_another_bank_written_into_the_token(self):
        with self.assertRaisesRegex(signin.NotSignedIn, "changed it"):
            signin.read(self.token.replace("noor", "sitara"), KEY, T0)

    def test_old_token(self):
        with self.assertRaisesRegex(signin.NotSignedIn, "too old"):
            signin.read(self.token, KEY, T0 + signin.LIFE)

    def test_token_of_another_service(self):
        with self.assertRaises(signin.NotSignedIn): signin.read(self.token, b"x" * 32, T0)

    def test_rubbish(self):
        for bad in ("", ".", "dania", "dania.noor.analyst.1", "ü.ü"):
            with self.assertRaises(signin.NotSignedIn): signin.read(bad, KEY, T0)


class TwoBanks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import doors
            doors.SqlServer().script(doors.os.path.join(doors.HERE, "sqlserver.sql"))
        except Exception as e:
            raise unittest.SkipTest(f"no SQL Server here: {type(e).__name__}")

    def as_(self, person):
        d = desk.Desk(signin.issue(person)); self.addCleanup(d.close); return d

    def test_each_sees_only_their_own(self):
        self.assertEqual({t.split(":")[0] for _, _, t in self.as_("dania").list()}, {"Noor"})
        self.assertEqual(len(self.as_("asma").list()), 4)

    def test_foreign_and_missing_get_the_same_words(self):
        d = self.as_("dania")
        self.assertEqual(self.as_("asma").show("f2f0a18a")[:8], "f2f0a18a")      # the case is real
        self.assertEqual(d.show("f2f0a18a"), d.show("00000000"))
        self.assertEqual(d.comment("f2f0a18a", "hello"), d.comment("00000000", "hello"))

    def test_the_query_that_forgets_the_bank(self):
        self.assertEqual(self.as_("dania").search("mail server"), [])
        self.assertEqual(len(self.as_("asma").search("mail server")), 1)


if __name__ == "__main__":
    unittest.main()
