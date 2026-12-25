## Lesson 11: mail, cloud keys and other people's code

Three ways into a bank that never touch the firewall, and one small tool for each.

    py -X utf8 records.py --all            # public SPF and DMARC records
    py -X utf8 mailcheck.py my.zone        # who gets through with my records?
    py -X utf8 planted_repo.py             # a key that was "deleted"
    py -X utf8 find_keys.py
    py -X utf8 parts.py                    # what my own project is built from
    py -X utf8 -m unittest test_outside

The mails, the cloud and the keys are invented. The DNS records and my package list are real.

What I learned: a deleted key is not gone, so replace it first. And three lines in a
requirements file can mean 65 packages that nobody chose.
