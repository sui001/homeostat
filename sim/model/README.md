# Prof. Thomas Fischer's homeostat models

The reference models that the browser sim and the pot nodes are ported from. Prof. Thomas Fischer wrote them in
Python (tkinter GUI, with a 4-D view of the four deflections inside the ±45° tesseract). Added 3 Dec 2026,
unchanged from the versions he sent in Nov 2026.

| File | What |
|---|---|
| `essential_Homeostat_EN_physically_realistic_with_4D_plotter.py` | **The model the sim follows**: four magnets with inertia and heavy damping, a tanh output valve, 25-position uniselectors, a relay limit at 45°, a shared timer. `../volkshomeostat.html` and `builds/node/.../unit.h` match it step for step (same RNG draw order) |
| `homeostat_EN_with_4D_plotter.py` | The fuller emulator: each unit's input channels A–C, coil D, zero-set E, relay F, hand and uniselector paths, a strip chart and an event log |

    python essential_Homeostat_EN_physically_realistic_with_4D_plotter.py

Credit and copyright: Prof. Thomas Fischer.
