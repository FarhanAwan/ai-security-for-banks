## Lesson 1: what really crosses the wire

`wire.py` opens one web page and shows every step: a DNS question built by hand, the TCP connection, the readable name in the first TLS message, the
certificate check and the encrypted request. Python standard library only.

    py -X utf8 wire.py            # the whole trip
    py -X utf8 wire.py --plain    # the same without encryption
    py -X utf8 -m unittest test_wire

What I learned: HTTPS hides the page, not the name of the site. And a failed certificate check is a question to answer, not an error to silence.
