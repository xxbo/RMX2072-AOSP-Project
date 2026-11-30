# November 30: boot-logo stall after reported battery depletion

Current goal: recover boot and charging, before continuing Wi-Fi. The user
reports that the battery ran out and the handset remains at the realme logo.
They confirm only computer USB or short charging, not a sustained wall charge.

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
identifiers. F.20 recovery and charging acceptance remain pending.
