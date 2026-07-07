# Hardware & wiring

## The board

The Waveshare **SIM7080G Cat‑M/NB‑IoT HAT** sits on the Pi's 40‑pin header and
uses these pins:

| Function | Pi pin (BCM) | Notes |
|---|---|---|
| 5 V (VCC) | 5V header pins | Powers the module — the weak spot, see below |
| GND | GND header pins | Common ground |
| UART TXD | GPIO14 | Pi → module |
| UART RXD | GPIO15 | module → Pi |
| **PWRKEY** | **GPIO4** | Power on/off control (inverting driver — see [power-control](../README.md#3-power-control-pwrkey--gpio4)) |

Two u.FL antenna connectors, which are **not interchangeable**:

* **MAIN** — cellular. Put your Cat‑M1 antenna here.
* **GNSS** — GPS only. A cellular antenna here will get you nowhere on the
  network, and vice‑versa. Label them.

There is **no USB data path** in the GPIO‑header wiring: `lsusb` shows only the
root hub. Everything is UART + GPIO.

---

## The power problem (why you need the capacitor)

A Cat‑M1 / LTE‑M module is quiet most of the time (tens of mA) but every time
it transmits — during registration, and on every uplink — it demands a short,
sharp **current spike up to ~2 A** (worst on the 700 MHz Band 28) lasting only
a few milliseconds.

The path from the Pi's 5 V regulator, through the header pins, to the module
has small but non‑zero resistance and inductance. Under a 2 A spike the voltage
at the module **momentarily sags**. If it sags below the module's brown‑out
threshold, the module resets. If it drags the whole 5 V rail down, the Pi
itself reboots.

The symptoms are maddening because they don't look like a power problem:

* the module **registers, then drops, then registers again** on a loop —
  volatile AT settings (e.g. `AT+CEREG=2`) revert within seconds;
* or the **entire Pi reboots** at seemingly random times, often correlated with
  network activity;
* and crucially **`vcgencmd get_throttled` reads `0x0`** afterwards, because the
  under‑voltage events are fast transients that reset the SoC *without* setting
  the sticky flag. Do **not** take `0x0` as "power is fine."

---

## The 1000 µF capacitor mod

Add **bulk decoupling capacitance right across the module's VCC and GND**. It's
a local energy reservoir: it charges up between transmissions and dumps current
into the module during the TX spike, so the rail voltage barely moves.

### Parts

* **1× electrolytic capacitor, 1000 µF** (470–1000 µF is the useful range),
  **low‑ESR** type, voltage rating **≥ 6.3 V** (10 V or 16 V gives margin and
  is physically fine).
* Optional: a small **100 nF ceramic** in parallel handles the very
  high‑frequency edge the electrolytic is too slow for. Nice‑to‑have, not
  essential.

### Where to connect it

Across the HAT's **VCC (5 V)** and **GND** pins, **as close to the SIM7080G
module as you can** — the closer to the module, the more effective (less
inductance between the cap and the load). Good options, in rough order of
preference:

1. Directly on the module's VCC/GND pads or the HAT's VBAT/GND test points.
2. Across a spare 5V and GND pin on the HAT.
3. Across a 5V and GND pin on the Pi's 40‑pin header (still helps).

### Polarity — get this right

An electrolytic is **polarised**. Connect it backwards and it will draw large
leakage current, **get hot, and can eventually vent/burst**.

* The leg on the side with the **printed stripe / shorter lead is NEGATIVE →
  connect to GND**.
* The other leg (longer lead) is **POSITIVE → connect to VCC / 5 V**.

Before powering on, double‑check the stripe is on the GND side. After powering
on, **touch‑test the cap** — it should stay cool. Any warmth means it's
reversed; disconnect immediately.

### Wiring diagram

```
   Pi / HAT  +5V (VCC) ───────────────┬─────────────►  SIM7080G  VCC
                                       │
                                  (+) ─┴─ longer lead
                                 ╔══════════╗
                                 ║ 1000 µF  ║   low-ESR electrolytic
                                 ║ ≥6.3 V   ║   (optional 100 nF ceramic
                                 ╚══════════╝    in parallel)
                                  (−) ─┬─ stripe / shorter lead
                                       │
   Pi / HAT  GND ──────────────────────┴─────────────►  SIM7080G  GND
```

### Also recommended (do as many as you can)

* Power the Pi from a **genuine 2.5–3 A** 5 V supply with a **short, thick**
  cable — thin/long cables drop voltage under load.
* Or give the **HAT its own 5 V supply**, sharing a **common ground** with the
  Pi (don't rely on the header to carry the modem's peak current).

### Confirming it worked

* `AT+CEREG?` should now return a **steady** `+CEREG: 0,1` instead of cycling.
* `journalctl --list-boots` should stop showing short, unexpected reboots.
* If you have a scope, the 5 V rail should hold within a few hundred mV during
  a TX burst instead of dipping a volt or more.
