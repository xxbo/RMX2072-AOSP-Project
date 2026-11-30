# November 30: boot-logo stall after reported battery depletion

Current goal: recover boot and charging, before continuing Wi-Fi. The user
reports that the battery ran out and the handset remains at the realme logo.
They confirm only computer USB or short charging, not a sustained wall charge.

Update after the user reports 30 minutes of wall charging: **F.20 is restored,
ADB and boot completion pass, and the user confirms normal display without
repeated restarts.** The phone remains in F.20. The earlier failed attempt and
its unknown cause are preserved below; they do not describe the final state.

## Confirmed startup blocker

The live USB interface is initially absent, then becomes diagnostic ACM COM7
(`1d6b:0104`). It replies with trial 104, kernel
`6.18.32-android17-5-maybe-dirty-4k`, boot
`49a742c9-dd04-4b15-98e1-84eb42ecac7b`, uptime 130.57 seconds and return timer
180 seconds. This proves the handset has reached the diagnostic kernel.

`/run/m3-display-gate-ready` contains that boot ID. The corresponding
`/run/m3-display-start` is absent and previous guard is `none`; Android handoff
has not begun. The staged branch of `bootstrap/m1-autoboot.sh` waits for this
host-written marker on every boot. The observed logo stall is this test gate,
not evidence of a dead display or a failure to execute the kernel. The outer
`diag-supervisor.sh` timer subsequently returns to EDL at approximately the
configured 180 seconds. No extra cold-start test is performed.

The command line reports `androidboot.startupmode=dc_charger`, but that does
not prove a working charging service. No power_supply node is available at
this gated stage, so current capacity/voltage/current remain unknown. The
November 28 reading of 60% is historical. The source Health integration
explicitly omits charger-mode UI/policy; its ability to read a gauge does not
qualify unattended or depleted-battery charging. The cause of depletion itself
has not been measured.

## Recovery attempt and current limitation

The first 9008 appearance is COM8 (`05c6:9008`) and lasts approximately 15
seconds before the handset returns to the diagnostic boot. The first host
gate does not release before that window ends; no programming occurs.

The existing original recovery set and programmer hashes are then verified.
The host is armed before a software EDL request from the next matching trial
104 diagnostic boot. COM8 appears after 0.515 seconds and Sahara successfully
uploads the verified programmer. The first Firehose `configure` transmission
fails with Windows WriteFile errors, before any storage program/erase command.
A separate configure/NOP-only probe also fails while opening the port. One
user USB replug then exposes COM9, `05c6:900e`, labelled Qualcomm Diagnostics.
This is not a successful Firehose session or a completed F.20 restoration.

No boot, DTBO, super or user-data partition is changed by this attempt. No
original partition is reread and no image copy is made. Whether the programmer
failure is caused by low supply, retained boot state or another transport/
programmer fault remains unresolved; the 900E identifier alone does not prove
the cause or permanent hardware damage.

The user is asked to charge on an original/reliable wall charger for at least
30 minutes, consistent with [realme's depleted-battery guidance](https://www.realme.com/in/support/kw/doc/2083404).
This is a troubleshooting step, not a claim that charging has been verified in
900E. No flasher remains active. The new passive port recorder only lists COM
and ADB states, never opens/reset/programs the handset, and has a bounded run.

On reconnection, check the actual USB state first. If necessary use one hardware
reset to obtain a fresh 9008 session, establish working Firehose, and restore
the single verified F.20 set. Then check actual battery capacity, voltage,
charging current/status and boot completion. Address the normal-startup and
charging gaps before treating retained GSI ADB as usable away from the host.
Keep accepted display/GPU/input work; Wi-Fi is deferred, not abandoned.

[Machine-readable evidence](../build/device/power-recovery-2026-11-30.json)
records the port sequence and hashes of private logs without publishing device
identifiers. At that initial checkpoint, F.20 recovery and charging acceptance
were still pending.

## After wall charging: F.20 recovery completed

Reconnection initially still shows COM9/900E. With verified original images
and the recovery listener ready, one requested hardware reset returns the
handset to the realme logo and diagnostic COM7 rather than directly to 9008.
The matching trial104 diagnostic then receives a software EDL request at
56.34 seconds uptime; COM8 appears 0.547 seconds later.

This time both Sahara and Firehose work. All 17 original super chunks, original
boot and original DTBO receive successful programming acknowledgements, then
the reset command completes. The existing original set is reused. No duplicate
images are made and no full original-partition reread is performed.

F.20 boot `154513cd-827c-4867-8abc-9bc77f3d9ddc` reports
`RMX2072_11_F.20`, kernel 4.19, `sys.boot_completed=1`, working ADB and both
original LP metadata slots matching. The user confirms the original screen
looks normal and is not repeatedly restarting. This is a recovery result,
not a new cold-start qualification.

Three read-only same-boot power samples, approximately 20 seconds apart, show:

- Battery level remains 17%; reported voltage is 3691, 3778, 3749 mV and
  temperature is 29.4, 33.2, 31.8 C. These are F.20's reported values and are
  not equated to the GSI gauge's pack-voltage representation.
- Android identifies USB power, battery status 2; battery sysfs reports
  `Charging`, `Good`, present=1. USB sysfs reports online=1, `USB_CDP`.
- Fast charger is false. Charge-counter readings are 546000, 544000, 546000;
  this short interval does not establish net charge gain or fast charging.
- OEM raw current readings are retained without assuming standard microamp
  units. The separate `main` supply reports `Overheat`, while battery health
  is `Good` and battery-die/USB-connector health are `Cool`. This discrepancy
  is recorded as unresolved, not silently treated as an overall charging pass.

No battery overrides, charging-control writes or further GSI trial are issued.
The bounded passive port observer is stopped after recovery and physical
confirmation. No recovery writer or automatic phone action remains running.
Continue wall charging in F.20 and confirm the percentage rises before further
bring-up. The successful retry changes both charge duration and reset history;
it does not prove low supply was the sole cause of the earlier failure.

Before leaving GSI for routine use again, address its host-dependent display
startup and unfinished charger/low-battery path. Preserve the accepted hardware
work and Wi-Fi findings; do not resume Wi-Fi during this recovery.
