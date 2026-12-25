## Lesson 23: a yes for exactly one action

Sentinel proposes, a signed-in person decides about the fingerprint of one proposal, and the
desk seals an order (HMAC-SHA256 over its exact bytes). The bridge inside the bank checks the
seal and its own rules, writes "used" to the disk, and then blocks one address for minutes.

    py -X utf8 -m sentinel.approval.approve <token> list | show | yes | no
    py -X utf8 -m sentinel.bridge.liars          # 12 bad orders, all refused
    py -X utf8 -m sentinel.bridge.liars --ram    # used-list only in memory: one gets through
    bash sentinel/bridge/practice.sh <order>     # in BankLab: a real nftables firewall
    py -X utf8 -m sentinel.approval.compare      # every action has a yes

The sign-in is simulated, and the seal uses one key on both sides. Next step: Ed25519.

What I learned: a signature says where an order comes from. It doesn't say that it is a good
idea. The part that acts needs its own no.
