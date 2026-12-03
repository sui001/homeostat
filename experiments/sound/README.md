# Sound experiments

Making the homeostat audible on one ESP32-S3 Supermini (June – July 2026, between Homeostat i and the
distributed units). Each sketch runs the four coupled equations locally, with no ESP-NOW and no LEDs, and turns
the four states into sound. Kept as they were; they came from the old `working/` folder.

| Sketch | What |
|---|---|
| `buzzer_diag_v1_0` | Tells active buzzers from bare piezos, one test at a time |
| `homeostat_dual_active_v1_0`, `_v1_1` | Two active buzzers click at a rate set by x[0] and x[1]: slow near rest, rapid when agitated, a double click when the uniselector steps |
| `homeostat_quad_active_v1_0` | The same with four buzzers, low and high clickers |
| `homeostat_quad_piezo_v1_2` | Four bare piezos, one tone per unit |
| `homeostat_audio_test` | MAX98357A I2S DAC test: four sine voices from simulated states |
| `homeostat_i2s_v1_0` | The equations driving four sine voices over I2S: a consonant chord at rest that drifts and clashes while hunting |

The clicking idea came back later as the uniselector clack on the sim page and the click relay on the v1.24 pot
node. The relay and step-relay experiments are in [`../uniselector`](../uniselector/README.md).
