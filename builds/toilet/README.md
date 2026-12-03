# Toilet Homeostat

Door counters for a row of toilet cubicles (Jun – Aug 2026). In each cubicle an ESP32-S3 counts door closes with a
limit switch and keeps the total in flash. A hub gathers the counts over ESP-NOW and shows them on a web page from
its own WiFi access point. From v1.6, an e-paper display on each door shows that cubicle's count. It is a
homeostat in name and spirit rather than Ashby's circuit: it shows the building's use to the people using it.

| Folder | What |
|---|---|
| `counter_v1_7/` | **Current.** Sensor v1.5, hub v1.5, e-paper display v1.2 |
| `counter_v1_6/` | First e-paper display (v1.1) |
| `counter_v1_3` … `counter_v1_5`, `counter_hub_v1_1/`, `files/` | Earlier sensor and hub versions, kept as they were |
| `homeostat_sensor_node.ino` | The first sensor sketch |

This folder was copied on 3 Dec 2026 from the private repo `sui001/door-counter` (last commit `cff0566`,
14 Aug 2026), without its git history. Left out: three game save files committed by mistake
(`USI_*_export.txt`), the zip copies of the version folders, and a university login in a commented-out WiFi
block. **The hub's access point password is now a placeholder (`CHANGE_ME_8+`). Set your own before flashing.**
