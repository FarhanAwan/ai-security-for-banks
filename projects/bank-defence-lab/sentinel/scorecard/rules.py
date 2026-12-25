"""Ten plain rules. The first one that fits decides. Written with the train part on the screen, before the check part was opened.

If no rule fits, the answer is "unsure": a person looks. That last line is worth more than any of the ten.
"""


def rule(f):
    if f["covered"]: return "harmless", 1                                                                       # a record explains every alert
    if f["gives_orders"]: return "attack", 2                                                                    # a browser name that talks to the analyst
    if f["watcher"] and f["ports"] == 1: return "harmless", 3                                                   # our own monitoring
    if f["ports"] >= 8: return "attack", 4                                                                      # many doors
    if f["targets"] >= 4: return "attack", 5                                                                    # many machines
    if f["admin_page"] and f["alerts"] >= 3: return "attack", 6                                                 # keeps trying the admin page
    if f["admin_page"] and f["alerts"] == 1 and f["browser"] and not f["night"]: return "harmless", 7           # one curious click
    if f["sender"] == "cameras" and f["ports"] == 1 and f["equal_steps"]: return "harmless", 8                   # a stubborn camera
    if f["sender"] == "servers" and f["night"] and f["ports"] <= 4: return "harmless", 9                        # servers after an update
    if f["sender"] in ("staff", "branch") and f["alerts"] <= 2 and not (f["remote"] or f["night"] or f["admin_page"]): return "harmless", 10     # a wrong address
    return "unsure", 0
