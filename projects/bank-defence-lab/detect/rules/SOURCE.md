# Where the recording comes from

- Project: Security-Datasets by the Open Threat Research Forge (OTRF), https://github.com/OTRF/Security-Datasets
- Data set: SDWIN-201022042947, "PurpleSharp Active Directory Playbook I", recorded on 22 October 2020 in a test network
- Fetched on 25 December 2026 from commit d9d40ef123d2c87d5d3df28c96bcab4f0faccc87
- Licence: MIT, text in `LICENSE-OTRF.txt`

| File | What it is |
|---|---|
| `data/recording.json` | The whole recording, 25,993 events. Not in git, `fetch.py` gets it |
| `extract.jsonl` | 107 of its events, only the fields that our rules read. Made by `load_exercise.py --make-extract` |
| `diary.csv` | 20 steps from the attacker's own screen output, which the project publishes with the data set. This is our answer key |

The people, computers and addresses in it belong to the test network. The normal day (`normal_day.py`) is invented by us.
