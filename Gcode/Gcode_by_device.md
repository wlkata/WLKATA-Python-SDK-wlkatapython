# G-code by device (from SDK)

Compiled from `wlkatapython/gcode.py` and the commands each robot class actually sends.  
Tables list **single instructions**; compound lines are built from these. On RS485 the SDK prefixes `@address` automatically.

---

## Mirobot

| Command | Meaning |
|---|---|
| `$h` / `$h{mode}` | Homing; `mode` is the homing mode number (default often `$h8`) |
| `M20` | Enter Cartesian (coordinate) mode |
| `M21` | Enter joint (angle) mode |
| `G90` | Absolute coordinates / angles |
| `G91` | Relative (incremental) coordinates / angles |
| `G00` | Rapid move; also used for joint moves in joint mode |
| `G01` | Linear interpolation |
| `G05` | Door-type / gate trajectory |
| `G04 P{s}` | Dwell; `P` in seconds |
| `F{n}` | Motion speed |
| `X Y Z A B C` | Axis targets: Cartesian pose or joints 1–6 |
| `D{d}` | Expand axis (7th axis) target |
| `M3 S{n}` | End-effector PWM (pump / gripper); `S` is PWM value |
| `o117` | Cancel current motion |
| `o100` | Restart controller |
| `o111{file}` | Run offline file once |
| `o112{file}` | Loop offline file |
| `?` | Query status and pose |
| `$V` | Query firmware version |
| `o130` | GPIO mode read/write |
| `o131` | GPIO digital/analog output |
| `o132` | GPIO enable |
| `o133` | GPIO trigger config |
| `o134` | GPIO trigger offline file |

Common `M3 S` values (SDK): `S0` off; `S40` gripper open; `S60` gripper close; `S500` blow; `S1000` suck.

Examples: `M20 G90 G00 X180 Y0 Z150`; `M21 G90 G00 X0 Y0 Z0 A0 B0 C0` (zero pose).

---

## MT4

| Command | Meaning |
|---|---|
| `$h` / `$h{mode}` | Homing; modes `0,1,2,3,4,7,8,9,10`, others fall back to `$h` |
| `M20` | Cartesian mode |
| `M21` | Joint mode |
| `G90` | Absolute |
| `G91` | Relative |
| `G00` | Rapid / joint move |
| `G01` | Linear interpolation |
| `G05` | Door-type trajectory |
| `G04 P{s}` | Dwell (seconds) |
| `F{n}` | Speed |
| `X Y Z A` | Four-axis targets (Cartesian or joint) |
| `D{d}` | Expand axis |
| `M3 S{n}` | End-effector PWM |
| `o117` | Cancel motion |
| `o100` | Restart |
| `o111{file}` / `o112{file}` | Offline file once / loop |
| `?` | Status query |
| `$V` | Firmware version |
| `o130` … `o134` | GPIO (same meanings as Mirobot) |

Zero pose: `M21 G90 G00 X0 Y0 Z0 A0`.

---

## E4

Command set matches **MT4** (SDK shares the `mt4`/`e4` tables).

| Command | Meaning |
|---|---|
| `$h` / `$h{mode}` | Homing (same mode rules as MT4) |
| `M20` | Cartesian mode |
| `M21` | Joint mode |
| `G90` / `G91` | Absolute / relative |
| `G00` | Rapid / joint move |
| `G01` | Linear interpolation |
| `G05` | Door-type trajectory |
| `G04 P{s}` | Dwell |
| `F{n}` | Speed |
| `X Y Z A` | Four-axis targets |
| `D{d}` | Expand axis |
| `M3 S{n}` | End-effector PWM |
| `o117` | Cancel motion |
| `o100` | Restart |
| `o111{file}` / `o112{file}` | Offline files |
| `?` / `$V` | Status / version |
| `o130` … `o134` | GPIO |

---

## MiroMax

| Command | Meaning |
|---|---|
| `$h` | Homing (used by `homing(8)`) |
| `$h{mode}` | Homing with mode |
| `G90` | Absolute |
| `G91` | Relative |
| `G07` | Cartesian point-to-point (PTP) rapid |
| `G01` | Cartesian linear interpolation |
| `G00` | Expand-axis rapid |
| `G09` / `G9` | Joint-angle motion |
| `G04 P{s}` | Dwell |
| `F{n}` | Speed |
| `X Y Z A B C` | Cartesian or joints 1–6 |
| `D{d}` | Expand axis or joint 7 |
| `M67 E{ch} Q{v}` | Analog end-effector output: channel `E`, value `Q` |
| `!` | Pause |
| `%` | Stop; with `!` forms the cancel sequence |
| `o100` | Restart |
| `o111{file}` / `o112{file}` | Offline file once / loop |
| `?` | Status query |
| `$V` | Firmware version |

`M67` channels (SDK):

| Channel | Meaning |
|---|---|
| `E10` / `E11` | Pneumatic EE (suction / air gripper / soft gripper) |
| `E20`–`E23` | Electric gripper |
| `E24` | Auto tool changer: `Q0` open, `Q100` close |

Zero pose: `G9 G90 X0 Y0 Z0 A0 B0 C0`. Cancel: send `!` then `%`.

---

## Harobot

| Command | Meaning |
|---|---|
| `$h{mode}` | Homing |
| `G90` / `G91` | Absolute / relative |
| `G07` | Cartesian PTP |
| `G01` | Cartesian linear |
| `G00` | Expand-axis rapid |
| `G09` / `G9` | Joint motion |
| `G04 P{s}` | Dwell |
| `F{n}` | Speed |
| `X Y Z A B C` | Cartesian or joints 1–6 |
| `D{d}` | Expand axis or joint 7 |
| `M67 E{ch} Q{v}` | Analog EE; channels often `E0`/`E1` |
| `o117` | Cancel motion |
| `o100` | Restart |
| `o111{file}` / `o112{file}` | Offline files |
| `?` | Status query |
| `$V` | Firmware version |

Zero pose: `G9 G90 X0 Y0 Z0 A0 B0 C0`.

---

## MS4220

| Command | Meaning |
|---|---|
| `$h` | Homing (current position becomes zero after home) |
| `G90` | Absolute position mode |
| `G91` | Relative position mode |
| `G01` | Move to position (`E` target, `F` speed) |
| `E{pos}` | Stepper axis target position |
| `F{n}` | Speed (percent; also used in speed mode) |
| `G6` | Continuous speed (jog) mode |
| `o100` | Restart controller |
| `?` | Status query (e.g. Idle / MPos / FPct) |

Examples: `G90 G01 E100 F50` (absolute to 100); `G6 F20` (forward jog).
