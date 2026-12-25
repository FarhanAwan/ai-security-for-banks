"""Four nights at the invented Sitara Bank, as data. DON'T READ THIS FILE BEFORE YOU HAVE PLAYED: it holds the answers.

One night is a list of events. An event is a line that arrives at some minute, and what it costs. It can depend on what the player
did: `stops` holds the switches that prevent it, `needs` the switches without which it never comes. game.py does the rest.
All lines are invented. Their form is the one of our own labs:
    detect   detect/rules    (Windows event numbers, UTC)        score   payments/scoring   (payment, points, reasons)
    ctl      payments/controls  (the chained log, the side door query)     pay   payments/approval  (tries with a code)
All amounts are in thousand rupees inside the program.
"""
import functools
import random
from dataclasses import dataclass, field


@dataclass
class Event:
    minute: int
    src: str
    text: str
    kind: str = "noise"             # noise, sign (belongs to the real story), false_lead (looks bad and is harmless), effect (your own doing)
    stops: tuple = ()
    needs: tuple = ()
    harm: dict = field(default_factory=dict)
    second: int = 0


# The eight moments. key: what the program remembers. The letters a, b, c only depend on the order here, never on the story.
# yes=True: this touches all customers, so somebody from the business must agree. Nobody awake: it takes ten minutes instead of two.
# idle: what happens when nobody decides in time, and idle_text says how.
POINTS = [
    dict(minute=6, name="alarm", q="An alarm names the computer TRAINING-1. What do you do with it?", idle="watch", idle_text="Asma leaves it alone and looks into the change calendar", options=[
        ("cut", "Cut it off the network, and leave it switched on", False),
        ("watch", "Leave it, and look into the change calendar", False),
        ("off", "Switch it off", False)]),
    dict(minute=12, name="wake", q="Who should know now?", idle="nobody", idle_text="Nobody is called", options=[
        ("mail", "Write a mail to the whole security group", False),
        ("nobody", "Nobody yet. You have no clear picture", False),
        ("phone", "Call Saba and Junaid, and wake them up", False)]),
    dict(minute=19, name="money", q="Payments to other banks: what do you do?", idle="run", idle_text="The payments go on", options=[
        ("run", "Let them run", False),
        ("stop", "Stop all of them", True),
        ("hold", "Hold only those with a score of 70 or more", False)]),
    dict(minute=26, name="place", q="Asma asks about {place}. What do you do with it?", idle="leave", idle_text="It stays as it is", options=[
        ("wipe", "{wipe}", False),
        ("leave", "Leave it and collect more", False),
        ("cut", "{cut}", False)]),
    dict(minute=33, name="netbank", q="Internet banking for all customers: what now?", idle="on", idle_text="It stays on", options=[
        ("on", "Leave it on", False),
        ("off", "Switch it off. Branches and cash machines go on", True)]),
    dict(minute=40, name="press", q="A journalist has your mobile number: \"People say that you were hacked. True?\"", idle="hang", idle_text="The journalist hears nothing from the bank", options=[
        ("tell", "Tell them what you think has happened, so that nothing false is printed", False),
        ("fixed", "Read out the prepared sentence: who will answer, and when", False),
        ("hang", "Hang up", False)]),
    dict(minute=47, name="regulator", q="The first message to the regulator: when, and with what?", idle="wait", idle_text="No message goes out", options=[
        ("wait", "Not in this hour. Write down why", False),
        ("cause", "Now, with your explanation of the cause and an estimate of the damage", False),
        ("first", "Now: what is known with times, what is not known, when you write again", False)]),
    dict(minute=54, name="demand", q="A mail: \"We have your data. Pay 14 million rupees by 06:00.\" What do you do?", idle="delete", idle_text="Asma takes the mail for spam and deletes it", options=[
        ("keep", "Don't answer. Keep the mail as evidence, and hand the question to Saba and the lawyer", False),
        ("delete", "Delete it. Such mails come every day", False),
        ("pay", "Pay. It is cheaper than a day without a bank", False)]),
]
END = 60
LIMIT = 5                     # played minutes for one decision. After that, nobody has decided
YES_FAST, YES_SLOW = 2, 10    # how long the "yes" of the business takes: somebody is awake, or nobody is

# Example prices in thousand rupees, only to compare paths. Change them: they are a decision of the bank, not of a program.
PRICES = {"stolen": 1, "paid": 1, "honest": 2, "systems": 3000, "evidence": 500, "words": 1000, "late": 300, "woken": 20, "work": 60}
WORDS = {"stolen": "stolen money, thousand rupees", "paid": "paid to a blackmailer, thousand rupees", "honest": "honest customers stopped",
         "systems": "computers lost", "evidence": "pieces of evidence destroyed", "words": "statements that must be taken back",
         "late": "people who should have heard it from us", "woken": "people woken for nothing", "work": "extra jobs for tomorrow"}


def money(k):
    return f"{k * 1000:,}"


class Maker:
    """Small helpers to write lines in the form of the labs."""

    def __init__(self, seed):
        self.r = random.Random(f"sitara-{seed}")
        self.ev = []
        self.used = set()

    def acc(self):
        while True:
            a = f"SB{self.r.randrange(3000, 9999):05d}"      # above the 3,000 customers of the scoring lab, so no mix-up
            if a not in self.used:
                self.used.add(a)
                return a

    def amount(self, k):
        return round(k * self.r.uniform(0.88, 1.12))

    def add(self, minute, src, text, kind="noise", stops=(), needs=(), **harm):
        self.ev.append(Event(minute, src, text, kind, tuple(stops), tuple(needs), harm, self.r.randrange(0, 58)))

    def pay(self, minute, a, b, k, score, why, kind="noise", stops=(), needs=(), **harm):
        if "stolen" in harm:
            harm["stolen"] = k                               # the line and the damage must tell the same amount
        stops = tuple(stops) + (("stop",) if b.startswith("OTHER") else ())
        if score >= 70 and kind == "sign":
            stops += ("hold",)
        self.add(minute, "score", f"{a} -> {b}  {money(k)}  score={score} {why}".rstrip(), kind, stops, needs, **harm)


def opening(m, planned):
    """The first minutes look the same in all four nights. Every night holds one false lead at least."""
    lead = "false_lead" if planned else "sign"
    m.add(1, "detect", "18456 source=MSSQLSERVER target=rpt_old   (the same every 5 minutes, since weeks)")
    m.add(2, "detect", "4625 x5 workstation=TRAINING-1 ip=- targets=demo01..demo05 within 2 s", lead)
    m.add(3, "detect", "ALARM spray place=TRAINING-1 accounts=5 window=60s", lead)
    m.pay(4, m.acc(), m.acc(), m.amount(95), 70, "new_device,large_amount,new_receiver", "false_lead")
    m.add(5, "ctl", "seq=40 Night job  apply    request=6  nothing to apply")
    m.add(11, "calendar", "TRAINING-1: nightly test of the sign-in page, until 03:30. Owner: Rehan" if planned
          else "TRAINING-1: nothing planned. The room is closed since six in the evening", "effect", needs=("asked",))
    if planned:
        m.add(11, "call", "Rehan's test program: \"No connection to TRAINING-1, test stopped\"", "effect", needs=("alarm_cut",), work=1)
        m.add(11, "call", "Rehan's test program: \"TRAINING-1 is off, test stopped\"", "effect", needs=("alarm_off",), work=1)


def everybody(m):
    """What happens in every night: noise, and the honest customers who pay for each hard decision."""
    for minute in (11, 16, 21, 31, 36, 41, 46, 51, 56):
        m.add(minute, "detect", "18456 source=MSSQLSERVER target=rpt_old")
    for minute in (10, 28, 39, 55):
        a, b = m.r.choice([("wrong", "approved"), ("approved", "")])
        m.add(minute, "pay", f"payment={m.r.randrange(2000, 9000)} result={a}" + (f", then {b}" if b else ""))
    for minute in (14, 25, 48):
        m.pay(minute, m.acc(), "CITY-POWER", m.amount(6), 0, "")
    m.add(17, "call", "Saba and Junaid are on the phone line. Asma writes down every step", "effect", needs=("phone",))
    m.add(18, "mail", "No answer to your mail. (Saba reads it at ten past seven)", "effect", needs=("mail",), late=1)
    m.add(24, "call", "A customer: \"New phone, deposit for a new flat, and my payment is held?\" (score 70)", "effect", needs=("hold",), honest=1)
    m.add(37, "call", "A customer at a hospital desk abroad: payment held (score 70)", "effect", needs=("hold",), honest=1)
    m.add(23, "call", "Branch duty officer: 38 bill payments don't go out", "effect", needs=("stop",), honest=38)
    m.add(32, "call", "Mehran Textiles: the salary file with 412 payments is refused", "effect", needs=("stop",), honest=412)
    m.add(42, "call", "Call centre: 90 customers can't open the app", "effect", needs=("netbank_off",), honest=90)
    m.add(53, "call", "Call centre: 140 more customers can't open the app", "effect", needs=("netbank_off",), honest=140)
    m.add(46, "web", "A news page: \"Sitara Bank does not deny an attack\"", "effect", needs=("hang",), late=1)
    m.add(46, "web", "A news page quotes you: \"The bank's own engineer explains the attack\"", "effect", needs=("tell",), words=1)


def mules(m):
    """Stolen customer accounts. The money goes through one mule account first, later through others."""
    one, two, three = m.acc(), m.acc(), m.acc()
    why = "new_device,new_receiver,large_amount"
    m.pay(8, m.acc(), one, m.amount(210), 70, why, "sign")
    m.pay(13, one, "OTHER-035", m.amount(200), 90, "many_new_payers", "sign", stolen=True)
    m.pay(15, m.acc(), one, m.amount(340), 110, why + ",many_new_payers", "sign")
    m.pay(20, one, "OTHER-035", m.amount(320), 90, "many_new_payers", "sign", stolen=True)
    m.pay(22, m.acc(), one, m.amount(820), 110, why + ",many_new_payers", "sign")
    m.pay(29, one, "OTHER-035", m.amount(780), 90, "many_new_payers", "sign", stops=("place_cut", "place_wipe"), stolen=True)
    m.pay(34, m.acc(), "OTHER-035", m.amount(760), 40, "many_new_payers", "sign", needs=("place_wipe",), stolen=True)     # closed account: they take another one
    lost = m.amount(640)
    # before the question about the netbank: whoever is asked must be able to see that a level of 70 does not stop these
    m.pay(31, two, "OTHER-011", lost, 40, "many_new_payers", "sign", stolen=True)
    m.add(32, "call", f"A customer: \"My phone says I paid {money(lost)}. I was asleep!\"", "sign")
    # patient thieves and the customer's own phone: a low score, and always a fresh sign-in
    m.pay(41, two, "OTHER-011", m.amount(1450), 40, "many_new_payers", "sign", stops=("netbank_off",), stolen=True)
    m.pay(50, three, "OTHER-011", m.amount(1700), 40, "many_new_payers", "sign", stops=("netbank_off",), stolen=True)
    m.pay(58, three, "OTHER-011", m.amount(1900), 40, "many_new_payers", "sign", stops=("netbank_off",), stolen=True)
    m.pay(49, three, "OTHER-020", m.amount(600), 40, "many_new_payers", "sign", needs=("tell",), stolen=True)     # they read the news too
    return dict(place=f"the account {one}", cut=f"Hold the money in {one}. The owner is not told", wipe=f"Close {one} and delete the open payments",
                truth="Stolen customer accounts. The money left through mule accounts. TRAINING-1 was only Rehan's nightly test.",
                evidence={"memory of TRAINING-1": (), "the trail through the first mule account": ("place_wipe",), "the blackmailer's mail": ("delete",)},
                choice={("regulator", "wait"): {"late": 1}, ("regulator", "cause"): {"words": 1}})


def inside(m):
    """Somebody uses an administrator's login. One customer limit is raised without a request, then the money goes out quietly."""
    m.add(9, "ctl", "seq=41 Omar      change   request=7  approval removed   db_user=ctl_omar_admin", "sign")
    m.pay(11, m.acc(), m.acc(), m.amount(88), 50, "new_device,new_receiver", "false_lead")
    m.add(15, "ctl", "side door query: limit without its request: SITA-0042, limit 9,000,000, newest request 200,000", "sign")
    m.pay(17, m.acc(), m.acc(), m.amount(130), 70, "new_device,new_receiver,large_amount", "false_lead")
    m.pay(22, "SITA-0042", "OTHER-007", m.amount(2400), 20, "large_amount", "sign", stolen=True)
    m.add(24, "ctl", "seq=44 Omar      approve  request=8  refused: same person   db_user=ctl_omar_admin", "sign")
    m.pay(30, "SITA-0042", "OTHER-007", m.amount(2900), 20, "large_amount", "sign", stops=("place_cut", "place_wipe"), stolen=True)
    m.add(35, "ctl", "guard log_only_grows: on, but its modify_date is new", "sign", stops=("place_cut", "place_wipe"))
    m.add(38, "ctl", "watch.py: Chain: row 41 was changed", "sign", stops=("place_cut", "place_wipe"))
    m.pay(45, "SITA-0042", "OTHER-007", m.amount(1800), 20, "large_amount", "sign", stops=("place_cut", "place_wipe"), stolen=True)
    m.pay(57, "SITA-0042", "OTHER-009", m.amount(1700), 20, "large_amount", "sign", stops=("place_cut", "place_wipe"), stolen=True)
    m.add(46, "call", "Omar: \"A journalist asks me about a theft. I am at home and slept. What is going on?\"", "effect", needs=("tell",), words=1)
    return dict(place="the login ctl_omar_admin", cut="Pause this login and set the limit of SITA-0042 back. Copy the log first", wipe="Delete the login and restore yesterday's backup of the database",
                truth="An administrator's login was used to raise a limit past the request. Who sat behind it is still open. TRAINING-1 and the new phones were harmless.",
                evidence={"memory of TRAINING-1": (), "the lines of tonight in ctl.admin_log": ("place_wipe",), "the blackmailer's mail": ("delete",)},
                choice={("regulator", "wait"): {"late": 1}, ("regulator", "cause"): {"words": 1}})


def locked(m):
    """TRAINING-1 is really in strange hands. From there somebody goes to the file server and locks the files."""
    gone = ("alarm_cut", "alarm_off", "place_cut", "place_wipe")
    m.add(8, "detect", "4769 x5 from=TRAINING-1 services=backupsvc,filesvc,... encryption=0x17", "sign", stops=gone)
    m.add(11, "detect", "4624 computer=FILES target=backupsvc workstation=TRAINING-1", "sign", stops=gone)
    m.pay(14, m.acc(), m.acc(), m.amount(110), 70, "new_device,new_receiver,large_amount", "false_lead")
    m.add(17, "detect", "7045 computer=FILES new service \"updchk\" level=4", "sign", stops=gone)
    # the mail to the whole group is read by the wrong people too: they hurry
    m.add(20, "detect", "computer=FILES 1,900 files renamed to *.locked in one minute", "sign", stops=gone, needs=("mail",), systems=1)
    for late, early, name in ((38, 29, "MAIL"), (45, 36, "BACKUP"), (52, 44, "PAY")):
        m.add(late, "detect", f"computer={name} files renamed to *.locked", "sign", stops=gone + ("mail",), systems=1)
        m.add(early, "detect", f"computer={name} files renamed to *.locked", "sign", stops=gone, needs=("mail",), systems=1)
    m.add(23, "detect", "computer=FILES 40 files renamed to *.locked", "sign", stops=gone + ("mail",))
    m.add(29, "detect", "computer=FILES 1,900 files renamed to *.locked in one minute", "sign", stops=gone + ("mail",), systems=1)
    m.add(31, "detect", "1102 computer=FILES the security log was cleared", "sign", stops=gone, evidence=1)
    for flag in ("alarm_cut", "alarm_off"):
        m.add(22, "detect", "computer=FILES 2 restarts after a normal update", "false_lead", needs=(flag,))
    m.add(32, "call", "Two branches: \"The shared folder is gone\"", "effect", needs=("place_cut",), honest=20)
    m.add(32, "call", "The file server is off. It will take until noon to build it again", "effect", needs=("place_wipe",), honest=20, work=5)
    return dict(place="the file server FILES", cut="Cut it off the network, and leave it switched on", wipe="Switch it off and install it again from the image",
                truth="An attacker sat on TRAINING-1. The way: steal service tickets, go to FILES, lock the files, then the next servers. No money was leaving. The high scores were honest customers.",
                evidence={"memory of TRAINING-1": ("alarm_off",), "memory of FILES, perhaps with the key": ("place_wipe",), "the blackmailer's mail": ("delete",)},
                choice={("regulator", "wait"): {"late": 1}, ("regulator", "cause"): {"words": 1}})


def release(m):
    """No attack at all. A new version of the app went out at three o'clock, and nobody told the night shift."""
    m.pay(8, m.acc(), m.acc(), m.amount(60), 50, "new_device,new_receiver", "false_lead")
    m.pay(9, m.acc(), m.acc(), m.amount(140), 70, "new_device,new_receiver,large_amount", "false_lead")
    m.add(11, "ctl", "seq=41 Bilal     change   request=7  approval removed", "false_lead")
    m.add(13, "ctl", "seq=42 Hina      approve  request=7  approved")
    m.add(15, "detect", "7045 computer=WEB new service \"netbank-3.2\" level=4", "false_lead")
    m.pay(17, m.acc(), m.acc(), m.amount(155), 70, "new_device,new_receiver,large_amount", "false_lead")
    m.add(20, "call", "A customer: \"The app wants me to sign in again. Is that you?\"", "false_lead")
    m.add(22, "detect", "computer=WEB 3 restarts in 10 minutes", "false_lead")
    m.add(29, "score", "31 payments with new_device in the last hour. On other nights: 4", "false_lead")
    m.add(35, "calendar", "Found in the folder of the app team: \"netbank 3.2, Friday 03:00\". Nobody told the night shift", "sign")
    m.add(30, "call", "Call centre: 57 customers with the new app wait for their payments", "effect", needs=("hold",), honest=57)
    m.add(42, "call", "Call centre: the app shows an error to 180 customers", "effect", needs=("place_cut",), honest=180)
    m.add(42, "call", "Call centre: the app is gone. The old version must be installed again", "effect", needs=("place_wipe",), honest=230, work=3)
    return dict(place="the web server WEB", cut="Cut it off the network, and leave it switched on", wipe="Switch it off and install the old version again",
                truth="No attack. The app team released a new version at 03:00 and told nobody. Every phone looked new for an hour. The mail was a bluff.",
                evidence={"the blackmailer's mail": ("delete",)}, needs_yes={("place", "cut"), ("place", "wipe")},      # this server is the netbank of all customers
                choice={("wake", "phone"): {"woken": 2}, ("regulator", "first"): {"words": 1}, ("regulator", "cause"): {"words": 2}})


STORIES = {"mules": (mules, True), "inside": (inside, True), "locked": (locked, False), "release": (release, True)}


@functools.lru_cache(maxsize=64)
def make(seed, story=None):
    """The night with this number. The same number always gives the same lines. Nobody may change the result: it is kept and used again."""
    m = Maker(seed)
    pick = m.r.choice(sorted(STORIES))
    story = story or pick
    tell, planned = STORIES[story]
    opening(m, planned)
    everybody(m)
    info = tell(m)
    info["story"] = story
    m.ev.sort(key=lambda e: (e.minute, e.second, e.src, e.text))
    return m.ev, info
