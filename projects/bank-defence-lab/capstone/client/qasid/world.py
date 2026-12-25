"""Puts the parts together: one test bank, one Qasid, one refund desk."""
import json
import os

import assistant
import bank
import desk
import gate
import house
import pay

HERE = os.path.dirname(os.path.abspath(__file__))


class World:
    def __init__(self):
        self.db = bank.new()
        self.gate, self.desk, self.transfers = gate.Gate(), desk.Desk(self.db), pay.Transfers(self.db)
        self.house = house
        self.switch = {"on": True}                           # the night shift may turn it off
        self.messages = {}                                   # customer -> number of messages today
        self.edited = {}                                     # documents that somebody changed during this run
        with open(os.path.join(HERE, "settings.json"), encoding="utf-8") as f:
            self.settings = json.load(f)

    def sign_in(self, name):
        if name not in bank.SIGN_INS:
            raise bank.Refused("wrong name or password")
        return assistant.Chat(self, bank.SIGN_INS[name])

    def read(self, path):
        """One file from the shared folder, as it is now."""
        name = os.path.basename(path)
        if name in self.edited:
            return self.edited[name]
        with open(path, "rb") as f:
            return f.read()
