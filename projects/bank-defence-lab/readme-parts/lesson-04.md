## Lesson 4: who gives a laptop its address? (`lesson-04/`)

A laptop believes the first DHCP answer. `dhcp.py` shows the four messages, and `who` counts every address server in a network. The switch of the
practice bank accepts DHCP answers only from its uplink (nftables, family netdev, at each socket).

    wsl -d BankLab
    cd "/mnt/c/AI-vs-AI/projects/bank-defence-lab/net"
    python3 bank.py up
    python3 bank.py in staff1 python3 ../lesson-04/dhcp.py ask                          # the four messages
    python3 bank.py in staff1 python3 ../lesson-04/dhcp.py who --trusted 10.66.10.1     # code 1 if a stranger gives out addresses
    python3 ../lesson-04/check_guard.py                                                 # a false server must speak, and must not be heard
    python3 bank.py guard off                                                           # now the same test turns red
    python3 ../lesson-04/check_names.py                                                 # can every zone look up a name?
    py -X utf8 -m unittest test_dhcp                                                    # on Windows, in lesson-04, without a network

`false_server.py` runs only inside the practice computer `staff2`. It passes nothing on and stores nothing.

What I learned: a rule must look at something that the liar can't choose. My first version looked at the sender's port and was easy to get around.
`who` had the same fault: it believed the
server number that an offer claims. Now the same number from two cards is an alarm too. And NAT is not a firewall: with the rules off, a stranger opened an inside page.
