# Autonomous staged startup and charging

Current goal: remove the host-only display start gate, then implement the
board's charging path before resuming Wi-Fi. Preserve the accepted kernel
patches, display/GPU/90 Hz, source vendor, GSI and isolated RAM test volumes.

## Startup change

The new explicit `--display-autostart` mode keeps the existing three-stage
pins/fabric/core bind sequence and all accepted panel settings. The phone
creates its own same-boot start token after checking the previous-boot journal.
It does not launch the ACM shell or write stage progress to an unattached
serial console. A failed/pending/unreadable journal still enters recovery.

The historical host-gated mode remains available for deliberate experiments.
Ramdisk, boot provenance and trial runner now distinguish the two modes;
the autonomous observer never sends a display-release command. A vendor-only
rebuild must retain the selected startup policy.

Trial 105 reached authenticated API 37 ADB without a host display release.
The first-stage witness reports `display_autostart=1`, the source boot
components validate and the same boot later reports `sys.boot_completed=1`
at uptime 294 seconds. The kernel, trees, GSI, vendor and test seeds match
trial 104 exactly. Only the startup marker/scripts and trial identifier differ.

Full stability acceptance **failed**: Android's 121-second screen timeout
triggered sleep, and 1.204 seconds later adbd reported its FunctionFS
endpoint shutdown. USB repeatedly disappeared/reappeared; the later ADB
capture still had the original boot ID. This is evidence of a suspend/USB
problem, not evidence of a system restart or a proven root cause. The user
observed black screen and repeated host USB sounds. A guarded rollback was
acknowledged; 9008 subsequently returned and F.20 restoration completed.
F.20 ADB, boot completion and both LP metadata slots passed. The original
backup was reused without full stock partition re-reading.

Source review narrows the USB follow-up: the pinned
[DWC3 core](https://github.com/xxbo/RMX2072-AOSP-Project/blob/cfa72fb3d7f89372c7e449a4de2477551ea4c29c/drivers/usb/dwc3/core.c)
calls gadget suspend and core exit in device mode, and
[gadget suspend](https://github.com/xxbo/RMX2072-AOSP-Project/blob/cfa72fb3d7f89372c7e449a4de2477551ea4c29c/drivers/usb/dwc3/gadget.c)
explicitly soft-disconnects before resume reconnects. The Qcom wake-IRQ
enable path currently applies to host mode. Adding `wakeup-source` alone
therefore does not establish a fix for this peripheral-mode failure.
The [2023 upstream RFC](https://lkml.rescloud.iu.edu/2303.2/04359.html)
describes this system-sleep/device-disconnect boundary, but its proposed
keep-connected property is absent from our pinned implementation. This is
source-level explanation consistent with the log, not a captured kernel
suspend trace or proof of the full black-screen cause.

Trial 106 uses the existing temporary `--keep-awake`
capture option on the RAM test volume. It retries between framework dumps
so that late boot completion cannot leave it waiting for another full capture
iteration past the observed screen timeout. This only isolates the charger
test from sleep; USB suspend/wake acceptance remains failed.

Before flashing, F.20 reported 20% with the 15% threshold. The late GSI
reading was 22%, 7.726 V pack and 35.6 C, with `USB powered: false` despite
the cable. Returned F.20 reported 22% and USB power. This is not a qualified
GSI charging result: inherited firmware settings and gauge reporting still
need to be separated from project-owned charging control.

The user explicitly selected a 15% minimum on November 30. Both F.20 and GSI
trial entry use the same live-reading validator and record the threshold.
Missing, malformed, below-15 and above-100 readings remain rejected. This
does not change battery reporting or establish charging acceptance.

## Trial 106: physical charging observation

The corrected observer kernel and its source-built trees pass the 17 bounded
preflight checks and all 17 candidate-super readback chunks. The GSI, vendor,
test seeds and existing kernel patches are unchanged. The only new kernel
configuration is `CONFIG_RMX2072_MP2650_OBSERVER=y`; the new device-tree
resources are limited to the verified observer path.

The phone again starts Android without a host display-release command.
API 37, kernel 6.18.32, enforcing and boot completion are verified in boot
`b2e749b6-16da-400e-885a-584fd23dda19`. Same-boot ADB passes 194.906 seconds
with a temporary 30-minute screen timeout. This is an awake-only result:
Android still reports `mIsPowered=false`, `mStayOn=false` and `mPlugType=0`.
Setting stay-awake-while-plugged-in alone would not prevent this timeout.
Trial 105's sleep/USB failure remains unresolved.

The MP2650 observer binds at SE5 `0x994000`, address `0x5c` (`1-005c`).
It reads the whitelist at probe uptime 7.359 seconds and again before Android
at 43.76 seconds. All 13 configuration/status bytes match between those two
snapshots; ADC bytes change but their freshness is not qualified. The observer
performs no charger-configuration writes. Direct Android sysfs access is denied
under enforcing; this failure is retained without weakening policy, and the
pre-Android snapshot is retrieved from the saved display log.

The inherited state has charge enabled, input power good and fast-charge phase,
with the I2C watchdog disabled, termination and safety timer enabled, and the
NTC comparator disabled. This differs from the F.20 reference. The test does
not establish whether boot firmware, OTP or an earlier reset selected that
state, and does not demonstrate a watchdog timeout or reset.

Three BQ28Z610 samples report **+294 mA into the battery**, 7.826–7.827 V pack
voltage and 35.5–35.7 C. The signed upstream gauge implementation defines
positive current as charging. GSI capacity advances from 33% to 34%.
Android still reports `USB powered: false`. These readings establish actual
charging during this bounded run, not project-owned charging control,
long-term charging, fast charge or depleted-battery boot acceptance.

After capture, guarded rollback and the waiting 9008 runner restore F.20.
Boot completion and both LP metadata slots pass in new F.20 boot
`08728f1b-7b4a-4d50-aecb-e0b8098935fb`. The final battery read reports 35%,
USB power, Charging and 37.6 C. Recovery reuses the sole original backup and
verifies write acknowledgements, boot and metadata; full original partition
readback is not repeated. The phone remains in F.20 for charging.

The next charging work is to expose measured input-online status to Android
and implement a bounded charging policy with validated temperature, input
current, termination and watchdog handling. Preserve DA9313/OTG/VOOC ownership.
Fix suspend/USB recovery as a separate open failure; extending the screen timeout
is only a diagnostic aid. [Machine-readable trial record](../build/device/m3-charger-106-2026-11-30.json).

## F.20 charging reference

Read-only capture remains in the same restored F.20 boot. Capacity advances
from the recovery's 17% to 18% and then 19%, with USB power and Charging status.
No charger register/GPIO write, I2C scan, battery override or partition read is
used. This establishes reported charge gain in F.20, not GSI charging or fast
charge acceptance. The separate SMB `main` health still reports Overheat while
battery health is Good; its meaning is not yet qualified on this firmware.

Actual bound devices and DT paths:

| Component | F.20 evidence | Current 6.18 state |
| --- | --- | --- |
| MP2650 | `6-005c`, SE5 at `0x994000`, `oplus,mp2650-charger` | Read-only observer binds and reads registers in trial 106; control not implemented |
| DA9313 divider | `9-0068`, SE16 at `0x888000` | Not bound |
| BQ28Z610 gauge | `9-0055`, OEM bq27541 driver; DT has `qcom,batt_bq28z610` | Accepted upstream measurement-only driver |
| VOOC controller | `9-0026`, `stm8s-fastcg` driver; actual IC revision not read | Not bound |
| PM8150B SMB5 | platform `qcom,qpnp-smb5`; owns exposed USB/main/battery supplies | Not bound |

The [official SM8250 charger glue](https://github.com/realme-kernel-opensource/realmeX50Pro-5GPlay_AndroidQ-kernel-source/blob/24a15224fbae8ab0e8ba29a9046c06ee7a9f53a4/drivers/power/oppo/charger_ic/oppo_battery_msm8250.c#L16202)
selects SMB5 charging operations for one cell and the external charger
operations for the two-cell branch. The [MP2650 operations](https://github.com/realme-kernel-opensource/realmeX50Pro-5GPlay_AndroidQ-kernel-source/blob/24a15224fbae8ab0e8ba29a9046c06ee7a9f53a4/drivers/power/oppo/charger_ic/oppo_mp2650.c#L1748)
control charge enable, current, float voltage and watchdog. Board20607 source
sets `qcom,vbatt_num=2`; verify against captured live DT properties too.
The original probe resets/enables the charger and programs a 40-second
watchdog. Copying that probe blindly would change power before validating
its 6.18 dependencies. Original Q source is a reference, not an exact F.20
binary-source match.

The community [SMB5 v4 proposal](https://lists.openwall.net/linux-kernel/2026/08/20/748)
is useful for PM8150B register/Type-C boundaries. Its single-cell validation
on another handset does not cover this board's MP2650 dual-cell path.

Trial 106 establishes SE5 access and reads the external charger's actual state.
Next, port normal USB charging with measured pack/current/temperature feedback
and watchdog handling while preserving DA9313/OTG/VOOC ownership.
Gauge visibility alone must never be recorded as a working charger.

The captured live DT confirms `qcom,vbatt_num=2`. A new opt-in
`--charger-observer` profile adds native SE5 and only the MP2650 at 0x5c.
QUP0 uses the ACK SID 0x5a3 and aggre2 NoC; GPIO12/13 are the only additional
unreserved pads. The applied board overlay explicitly parks the old SE5 and
QUP0 providers. The completed effective-DT checks cover pins, clocks, IRQ,
power/ICC providers, SID and absence of extra bus devices.

The observer reads a whitelist of configuration/status/ADC bytes, excludes
the 0x14 fault latch, and provides a read-only snapshot. It performs no
charger writes, reset, watchdog kick, ADC setup, OTG/VOOC/divider operation
and does not register a power supply. ADC freshness remains unqualified.
The corrected kernel build (Actions run 46427645495, source 7b3467d)
passes and physical read-only access is verified in trial 106. Charging control
remains unimplemented.

The first observer build (Actions run 46423142776) failed before producing
a kernel: the pinned 6.18 headers provide `devm_device_add_group`, not the
plural helper used initially. The observer now registers its single read-only
attribute group through the supported API. This failed build was never flashed;
only the corrected kernel was used for trial 106.

The pinned [Oplus implementation](https://github.com/SM8250-Common/android_kernel_realme_sm8250/blob/b76eb6c93add8152b1aa873da0d8d7f495cccab0/drivers/power/oplus/charger_ic/oplus_mp2650.c)
matches the F.20 dump layout, including a word read at 0x1c and the named
0x48/49/2d/30 tail. Its checked Git blob is
`9447a11abda963f24c32d89868ff475aee6e994f`; matching log layout does not prove
complete binary-source equivalence.

Offline decoding of all 24 captured F.20 dumps finds charge enabled, OTG off,
input power good, fast-charge state and a 40-second I2C watchdog. Hardware
termination, safety timer and the NTC battery-temperature comparator are
disabled in those snapshots. This does not mean the chip's separate die
thermal shutdown is disabled. Software temperature/termination policy is
therefore an essential part of the charging port. The raw live-DT cold and
removed-temperature values also require the OEM parser's explicit negation;
they cannot be copied as positive thresholds.

The decoder uses the [MPS Rev 1.0 register tables](https://www.monolithicpower.com/en/documentview/productdocument/index/version/2/document_type/Datasheet/lang/en/sku/MP2650GV/):
ACOK at REG13 bit1 is high for input power good, contrary to the inverted
labels in the old official header. It preserves the ADC raw word without
claiming a fresh voltage/current reading. Three decoder tests cover polarity,
incomplete/duplicate input, and OEM word-read register alignment.

Wi-Fi address initialization/scan/connection remains deferred until these
startup and charging tasks have their own device evidence.
