# RMX2072 development plan

Updated 2026-11-15 for the realme X50 Pro Player Edition (RMX2072, Snapdragon 865 / SM8250). This plan defines progress by what the handset can boot and operate. The [earlier M0–M8 plan](https://github.com/xxbo/RMX2072-AOSP-Project/blob/dfd17d95f25a0cda113af939adaa2be14142d798/plan.md) preserves the source research, legacy builds and original checklists.

## Target system

Boot an Android 17 ARM64 GSI from internal UFS on a project-built ACK 6.18 kernel. Build the RMX2072 device trees, boot ramdisk, device-specific vendor configuration, HALs and required kernel drivers from pinned source. Reuse working upstream drivers and port the board-specific parts. The release must operate independently of the realme Android partitions, F.20 kernel and modules, extracted Android HAL binaries and factory DTB/DTBO. The selected GSI is recorded in [build/gsi.json](build/gsi.json).

| Dependency | Treatment |
| --- | --- |
| F.20 Android, vendor/odm, boot and DTBO | Use for measurements, controlled comparisons and recovery. Identify each borrowed item in a trial and the milestone that replaces it. |
| Board and Android integration | Build the board DTB/DTBO, boot-v2 ramdisk and minimal vendor image from source. Own the fstab, init rules, VINTF declarations, SELinux policy and HAL integration. Test the GSI against this vendor image. |
| Silicon boot ROM, subsequent boot stages, secure world, modem/DSP or peripheral firmware, and calibration | Record each required component separately: source or provenance, who loads it, affected functions and replacement status. Distinguish immutable hardware from replaceable shipped binaries. Any retained factory binary remains an explicit dependency in the release report. A claim of complete factory independence requires evidence accounting for every entry. |

## Verified starting point

| Where the result lives | What the physical test established | What remains open |
| --- | --- | --- |
| [Mainline USB record](build/device/usb-soak-2026-11-09.json) | 6.18 reached the RAM diagnostic and passed 606 seconds of paced ACM traffic. The F.20 boot reader and original DTBO were restored and checked. | Uncapped USB transfers showed short reads. Android ADB and a full `super` restore have separate acceptance tests. |
| [Watchdog](https://github.com/xxbo/RMX2072-AOSP-Project/pull/2), [EDL](https://github.com/xxbo/RMX2072-AOSP-Project/pull/3) and [UFS HS-G3](https://github.com/xxbo/RMX2072-AOSP-Project/blob/f2f6385af354d1c157b319030d5d458134a66acf/build/device/ufs-g3-2026-11-10.json) | Two warm boots enumerated six LUNs at two-lane HS-G3 and completed 76 MiB of direct reads each. Software return to EDL worked. | The accepted profiles use the factory-derived DTB and original DTBO. Cold start on project-built trees remains open. |
| [Dynamic partitions](https://github.com/xxbo/RMX2072-AOSP-Project/pull/7) and [verified mounts](https://github.com/xxbo/RMX2072-AOSP-Project/pull/8) | 6.18 read both F.20 super metadata slots and mounted stock system, vendor and product read-only through dm-verity. | The later UFS first-stage trial covers the target GSI and project vendor. [Handset evidence](docs/M1_UFS_FIRST_STAGE.md) |
| [Stock super recovery](build/device/m1-super-layout-2026-11-13.json) | 9008 programmed the full F.20 super and read back all 17 chunks. After a new F.20 boot, ADB confirmed boot completion, both LP dumps and the full device-side digest. | The subsequent signed candidate was exercised in a USB-attached 6.18 boot. Disconnected cold boot is pending. |
| [Android 17 trial](https://github.com/xxbo/RMX2072-AOSP-Project/blob/f2f6385af354d1c157b319030d5d458134a66acf/build/device/gsi17-usb-mount-2026-11-10.json) | The phone mounted CP3A.260905.010 over USB and ran its toybox in a chroot. Android release 17 and API 37 came from the mounted image. | The diagnostic init remained PID 1. The recorded `sys.boot_completed=1` belongs to the restored F.20 system. |
| [F.20 vendor/ODM comparison](https://github.com/xxbo/RMX2072-AOSP-Project/blob/da4385b38212ea8f84307f672a741da77172ecc5/build/device/gsi17-init-policy-2026-11-11.json) | Isolated compilation against stock policy produced 299 neverallow reports at 262 distinct locations. | This result characterizes the F.20/GSI pairing. Release policy and HAL development use the project vendor. |
| [Android first-stage handoff](https://github.com/xxbo/RMX2072-AOSP-Project/blob/da4385b38212ea8f84307f672a741da77172ecc5/build/device/gsi17-first-stage-2026-11-11.json) | Android `/init` ran as global PID 1 on 6.18.32 and mounted the USB-backed GSI at `/system`. | The first-stage binary and fstab used in the fixture still need production replacements. |
| [Project vendor trials 01 and 02](https://github.com/xxbo/RMX2072-AOSP-Project/blob/da4385b38212ea8f84307f672a741da77172ecc5/build/device/gsi17-project-vendor-2026-11-11.json) | On two warm boots first-stage init switched root to the verified GSI, mounted the 2 MiB project vendor read-only from RAM and executed the GSI's `/system/bin/init selinux_setup` as PID 1. Trial 01 missed genfs `202604`. Trial 02 selected it and passed a separate strict policy compile with neverallow checks enabled. | The observer stopped before the kernel policy write in both control runs. |
| [Policy installation replay](https://github.com/xxbo/RMX2072-AOSP-Project/blob/19d77ebfd3b5c5eed24c49c4494043a9203a12b7/build/device/gsi17-policy-install-2026-11-12.json) | PID 1 wrote 703220 policy bytes and the kernel accepted all of them. Audit recorded enforcing switching from 0 to 1. | PID 1 died with SIGBUS at 49.191566 s. The USB-only follow-up matched failures in two file pages to block I/O errors. |
| [Enforcing second-stage replay](https://github.com/xxbo/RMX2072-AOSP-Project/blob/19d77ebfd3b5c5eed24c49c4494043a9203a12b7/build/device/gsi17-enforcing-second-stage-2026-11-12.json) | With 4,712 original GSI blocks in read-only RAM and USB fallback under the original dm-verity root, the kernel recorded enforcing at 30.465219 s and PID 1 logged second-stage entry at 30.492625 s. | The first reported property-file error was `/system/build.prop` at 30.535792 s. Subsequent reads of `init.rc` and `cgroups.json` also failed. Android 17 ADB and disconnected UFS boot were both `NOT RUN`. Full VINTF and framework startup remain open. |

The November 10–12 records come from the [bring-up PR stack](https://github.com/xxbo/RMX2072-AOSP-Project/pull/14). The first-stage `/init` used in these trials comes from the Google API 37 emulator ramdisk. M2 requires a source-built ramdisk and first-stage init. The stock-derived G3 DTB and original DTBO remain measured dependencies.

## Milestones and acceptance

| Milestone | Status | Evidence required on RMX2072 |
| --- | --- | --- |
| M1 · Headless Android 17 from UFS | **Passed on the recorded trial 35 artifacts.** Disconnected power-key startup, later authenticated ADB, enforcing/PID 1/UFS identity and same-boot soak/transfer passed. The same new kernel then passed watchdog-triggered EDL capture and fully verified F.20 restoration without keys or host reboot commands. Factory-derived trees, original DTBO, emulator first-stage init and secure firmware remain explicit M2/release dependencies. [Cold start](build/device/m1-disconnected-start-35-2026-11-14.json) · [Recovery](build/device/m1-autonomous-recovery-35-2026-11-14.json) | Cold-boot with the image-serving computer disconnected. After boot, connect ADB and record the 6.18 kernel release, Android API 37, Android init as PID 1, first- and second-stage init logs, and the UFS-backed sources of system and the project-built vendor. Record any factory boot/DT or firmware dependencies still in use. |
| M2 · Project-built board description | Source boot passed on trial 36: source DTB/DTBO and AOSP first-stage init, six read-only UFS LUNs, verified GSI/vendor mounts, enforcing second-stage PID 1, ADB, upstream PON and 193.906-second soak/transfer. Cold-start and watchdog repeats were cancelled by the user to prioritize the desktop; they are not claimed passed. [Handset record](build/device/m2-source-boot-36-2026-11-15.json) | Boot with source-built board DTB/DTBO and ramdisk. Record packaged and selected tree identities. Reproduce cold boot, six UFS LUNs, verified partition reads, USB diagnostics and recovery. Repeat M1 on these exact artifacts. |
| M3 · Interactive Android desktop | Current: trials 89/90 provide Adreno rendering and 90 Hz defaults; the user confirmed improved responsiveness. Trial 90 bounded GPU load/idle return passed on November 25. Setup completion and the six hardware outcomes remain open; see the November 26 record. Historical framework bring-up: trial 69 passes physical display. Source Health/Power/Audio and heap configuration start the framework. Trial 76 adds real TEE HMAC negotiation and key import; LockSettings initializes user 0 and GSI reports sys.boot_completed=1 under enforcing. Trial 77 corrects render-node DAC and displays the real Android welcome page. Trial 78 records physical volume-up/down events and corresponding UI responses. Trial 80 validates firmware PID 9885 and registers the touch device; physical tap opens the language list and scrolling passes. Trial 81 exposes the external gauge and Health reports real 100% capacity, pack voltage and temperature under enforcing; the IDC file now loads. Setup Next on trial 81 reaches a black network page because WifiManager is absent. Trial 82 registers wifi/wifiscanner and physically passes the WLAN/offline setup pages. The installed GSI has a lock-skip callback regression returning to date/time. Trial 83 adds AppWidgetService and independently renders Launcher wallpaper/icons. Physical desktop confirmation is paused; a short power-key press is followed by USB loss, so final ADB retention is not passed. Physical power controls screen off/on without restarting system_server, but USB needs one cable replug. Authenticated ADB returns in the same GSI boot. At trial 83, Launcher interaction, charging control, AES roundtrip/tamper acceptance, real audio and Adreno remained open; later graphics evidence supersedes that historical GPU status. [Input results](docs/M3_INPUT_2026-11-23.md) | Keep the accepted display and source graphics stack. Resume the recorded GSI candidate from the verified F.20 restoration when requested, confirm physical desktop/app interaction, and resolve the GSI setup skip regression separately from provisioning acceptance. Preserve accepted gauge/input/display paths and resolve USB loss across screen off/on. |
| M4 · Daily-use hardware and release | Open. Validate each subsystem independently. | Exercise calls and mobile data, Wi-Fi/Bluetooth, audio, camera, sensors and biometrics. Verify charging, thermal control, suspend/wake and encrypted userdata across reboot. Publish hardware results, remaining firmware dependencies, build inputs, image hashes and a tested update/recovery procedure. |

## Automated handset testing

CI builds the artifacts and checks the project vendor for reproducibility. On the handset the [diagnostic probes](https://github.com/xxbo/RMX2072-AOSP-Project/tree/da4385b38212ea8f84307f672a741da77172ecc5/scripts/device_audit) exercise USB, UFS and verified mounts. The [fault recorder](https://github.com/xxbo/RMX2072-AOSP-Project/blob/19d77ebfd3b5c5eed24c49c4494043a9203a12b7/scripts/device_audit/record_init_fault.py) correlates PID 1 mappings with failed block reads. The [M1 vendor recorder](https://github.com/xxbo/RMX2072-AOSP-Project/blob/da4385b38212ea8f84307f672a741da77172ecc5/scripts/device_audit/record_m1_vendor.py) already produces a JSON entry from each saved trial and its recovery evidence. Cross-build failure comparison and the Android test stages below remain planned.

| When to run | Automated checks | Physical evidence |
| --- | --- | --- |
| M1 bring-up, before ADB | Through ACM, identify the diagnostic trial and kernel, exercise paced USB, enumerate the six UFS LUNs and verify read-only partition mappings. On the USB-backed profile, check verity and GSI toybox separately. Use trial 05 as the regression control for the mounts, policy installation, enforcing and second-stage entry. On UFS, also record the backing devices and reads of system properties, init scripts and cgroup configuration across the transition. | Label USB-backed trials and UFS cold boots separately. |
| M1 with ADB; repeat for M2 | After a disconnected cold start, attach ADB. Check the running kernel, API 37, the identity of PID 1 and the backing devices for system and the project vendor. For M2 also verify the selected DTB/DTBO and repeat the USB, UFS and recovery checks. | Match all observations to the same boot and image set. A boot of the restored F.20 reader gets its own report. |
| M3 interactive desktop | As the relevant HALs come up, run matching VTS modules. Once the framework is ready, run focused CTS modules and use UI Automator for repeatable launcher and Settings flows. Record the seed and event count for Monkey stress runs so a crash or ANR can be replayed. | Verify panel output and record a real Goodix touch opening an app. Injected input covers the Android UI path only. |
| M4 daily use | Expand VTS/CTS and functional checks by enabled subsystem. Exercise suspend/wake, encrypted-data persistence and reconnection after reboot. | Use a fixture or operator for observations such as audible output, a completed call or the captured camera scene. Record the observation alongside the automated result. |

### Failure report and retest

- Emit a short summary and machine-readable results per trial. Record the build and boot identity, test name, expected and observed values, and a timestamp or log reference. Use `PASS` or `FAIL` for executed checks, `BLOCKED` for a missing prerequisite, and `NOT RUN` for checks outside that trial. Identify host, cable or runner errors separately.
- Lead with the first observed failure on each affected path. If the vendor mount fails, attach the mount error and mark dependent HAL tests blocked. Keep independent USB/UFS results visible. Use the early boot transcript before ADB and collect logcat or a bugreport once the required Android services are available.
- After a fix, rerun the failed check, its subsystem tests and the known-good boot/USB/UFS checks. Compare new failures, fixes and remaining failures with the previous comparable build. For a changed build, start a fresh targeted suite run. Within a run on the same build, use the suite retry feature for failed or unexecuted cases.

See [VTS for HALs and kernels](https://source.android.com/docs/core/tests/vts), [CTS execution and retry](https://source.android.com/docs/compatibility/cts/run), [UI Automator](https://developer.android.com/training/testing/other-components/ui-automator) and [Monkey](https://developer.android.com/studio/test/other-testing-tools/monkey).

## Current priority: complete the six requested hardware outcomes

November 30 resumed work: remove the display experiment's host startup
dependency first, implement the actual dual-cell charging path next, then
resume Wi-Fi. The new local staged-start option preserves display ordering
and failed-boot recovery; 28 focused host checks pass. Trial105 reaches
authenticated GSI ADB and boot completion without a host display-release
command, but fails stability after automatic screen sleep and USB disconnects.
F.20 was restored and verified; autonomous startup is observed, suspend/USB
stability remains open. Trial106 binds the read-only MP2650 observer and reads
its inherited charging state without charger-configuration writes. Three gauge
samples show +294 mA charging current and GSI capacity advances from 33% to 34%,
but Android still reports USB power absent. Awake ADB passes 194.906 seconds
with a temporary longer screen timeout; this does not fix suspend or qualify
charging control. F.20 is restored after capture: boot/LP checks pass and the
final battery read reports 35%, USB power and Charging. Next: measured USB input
status, bounded charging policy and
the separate suspend/USB failure. F.20 live topology confirms MP2650/DA9313/VOOC
alongside SMB5 and the gauge; GSI has the gauge and read-only MP2650 observer.
The user explicitly changed the minimum trial capacity to 15%, used consistently
for F.20/GSI entry. Preserve the accepted kernel patches, GSI/vendor/test seeds
and use F.20 for charging until the GSI charger is qualified. No repeated
cold-start tests.
[Startup and charging work](docs/M3_BOOT_CHARGING_2026-11-30.md).

November 30 recovery: live trial104 diagnostics prove the logo stall is the
unreleased host display gate, followed by its 180-second EDL return. The first
Firehose attempt fails before storage writes and replug exposes 900E. After
reported 30-minute wall charging and one hardware reset, software EDL and
Firehose succeed: F.20 is restored, ADB/boot completion and both LP slots pass,
and the user confirms normal display without reboot loops. Keep the phone in
F.20 for charging; three short samples report USB power, Charging and 17%, but
net gain/fast charging and an OEM supply-health discrepancy remain unqualified.
No further automatic trial runs. Address normal startup and depleted-battery
charging before leaving GSI for use away from the host; Wi-Fi is deferred.
[Recovery record](docs/POWER_RECOVERY_2026-11-30.md).

November 26 goals: (1) CPU/GPU frequency, scheduling and thermal control;
(2) real Wi-Fi; (3) speaker, earpiece and vibration; (4) fingerprint, GNSS and
physical sensors; (5) complete setup into the desktop; (6) 4G/5G, dual SIM,
SMS, calls and mobile data. Each has independent acceptance gates in the
[current hardware record](docs/M3_HARDWARE_2026-11-27.md).

Retain working Adreno/90 Hz, DSC, touch and the existing GSI/test seeds.
Trial 98 passes short CPU load/recovery frequency observation in retained GSI;
thermal readings and cooling maps are visible under enforcing. Android Thermal
HAL, scheduling and sustained-performance acceptance remain open. Trial 96
fails WLAN/ADB retention; trial 97 isolates successful startup with the same
kernel and no WLAN DT. November 27 trial 99 with GPIO20 initial-low enumerates
QCA6390 and retains GSI ADB; missing amss.bin blocks MHI/firmware startup.
Trial 100 passes 26 offline checks, is flashed boot-only at 28% live capacity,
and reaches QMI target/firmware response. Missing board data is now the observed
stop; `board_id=0xff` may be the driver's default and is not a qualified board
identity. Trial 101 adds only the original same-handset F.20 board ELF and now
registers native phy0/wlan0. Trial 102 installs the reviewed mainline-supplicant
RRO and retains GSI after 194.328 seconds of same-boot ADB checks. The resource
resolves true, but the GSI supplicant crashes before main/binder registration:
the matching executable uses an SVE INDEX instruction at 0x2cf584, while all
eight live CPU feature lists lack SVE. Scan/connection are blocked. Next build
the pinned source vendor AIDL supplicant for ARMv8-A, review its init/policy
integration and remove the mainline RRO before retesting. A source build recipe
is added; this is not a claim of a built or working replacement. Vendor rebuilds must retain
WLAN firmware/board ELF, accepted display/GPU/input settings and the test seeds.
Stock sensor and modem
inventory is a prerequisite, not a claim of GSI functionality. No repeated
cold-start/watchdog qualification. Keep one recovery set and one candidate;
commit code and same-boot evidence after each phase.
Trial 103 removes that failed RRO and retains Enforcing GSI/ADB for 194.516 s;
no supplicant process/crash remains, native wlan0 stays present. Source vendor
AIDL integration and strict policy compilation are prepared; its GitHub build,
actual ELF acceptance and enable/scan/connection remain pending.
A scan-only trial in the same boot creates STA_SCAN and finds 2.4/5 GHz bands,
but interface UP returns EADDRNOTAVAIL (99) and the scan returns ENETDOWN (100).
Address validity is still unknown: shell read ioctls are denied. The next
vendor candidate includes a fixed read-only probe in the Wi-Fi domain.

November 28 pause after trial 104: the source ARMv8-A supplicant build and
physical vendor integration pass. Its AIDL default instance is registered
under `rmx_wpa` in Enforcing GSI; 194.031 seconds of same-boot ADB checks pass.
The read-only probe confirms wlan0's address is all-zero and UP=0, explaining
the invalid-address gate observed in trial 103. The underlying factory address
provisioning path remains unfinished. The original persist partition is not
mounted in GSI; acquire only its same-handset WLAN address file read-only on
resume and correct initialization before attempting scan/connection. The
source AIDL address method's private-driver-command dependency also needs
review. Host enable/scan and association/DHCP/traffic are NOT RUN in trial 104
because the user ended work. Leave the accepted current GSI boot available;
no new trial starts until requested. [Trial 104](build/device/m3-wifi-104-2026-11-28.json).


The dated entries below preserve earlier decisions and are not the latest
acceptance summary.

November 25 requested continuation: GPU load/idle verification, real Wi-Fi
connectivity, sound and haptics, fingerprint, and the setup protection-skip bug.
The bounded GPU transfer/clock-return check now passes on retained trial 90;
WLAN, audible output, motor output and biometric enrollment remain unaccepted.
Track each separately in [today's hardware record](docs/M3_HARDWARE_2026-11-25.md).
Trials 92/93 bind the WLAN power graph but do not enumerate QCA6390. Trial 94's
DIG vote change does not fix the link and does not retain host ADB; automatic
recovery returns to F.20. Revert that vote, retain the failure record and use
stock PCIe/enable/reset evidence to choose the next WLAN change. The current
phone is F.20; any rebuilt baseline package is unflashed, not a new device pass.
Preserve the working hardware renderer and 90 Hz defaults. The November 24
paragraph below describes the previous stage and is not the current GPU status.

November 24 resumed target: replace CPU software rendering with Adreno 650,
enable native CPU/GPU frequency scaling and thermal feedback, and validate
1080x2400 at 90 Hz with measured frame timing and physical interaction. The stock
reference currently runs 90 Hz and exposes GPU frequencies 305–587 MHz; these
are reference values, not target-system acceptance. Preserve the accepted DSC,
touch, gauge, GSI and test volumes. Keep 60 Hz as a controlled fallback while
qualifying source-derived 90 Hz commands. Do not repeat cold-start tests.
The [hardware audit](docs/M3_HARDWARE_STATUS_2026-11-24.md) records the starting gaps.
The November 23 pause below is historical and has been superseded by this request.

On November 15 the user cancelled further unplug/power-key and watchdog fault-injection repeats. Keep the accepted source-boot GSI running and prioritize graphics userspace, display/panel and framework/launcher startup. Repeat recovery work only when a real failure requires it. The omitted M2 qualification checks remain explicitly unrun.

November 23 priority: enable the board's Goodix Normandy touch and physical power/volume keys so the operator can navigate first-run setup and inspect Launcher directly. The measured firmware PID is 9885; the stock GT9886-family driver name does not identify the physical silicon. Volume keys have passed event/UI checks; trial 80 physical touch and scrolling pass. Power controls screen off/on; USB resume continuity remains open. Trial 81 real gauge-to-Health telemetry passes. Trial 82 physically passes the WLAN/offline setup pages and retains GSI ADB. Trial 83 supplies AppWidgetService and renders Launcher independently; the user pauses before physical confirmation. A power-key event precedes USB loss; reconnecting restores ADB in the same GSI boot. At the user's subsequent request, F.20 is restored and verified through boot completion, ADB and both original LP metadata slots. Work is paused; resume the recorded candidate only when requested. The GSI lock-skip callback regression remains separate and provisioning is not marked complete. [Setup results](docs/M3_SETUP_2026-11-23.md) Preserve the accepted display configuration, GSI and test volumes, and verify physical touch and Android UI response under enforcing. [Input work](docs/M3_INPUT_2026-11-23.md) · [Trial 77 baseline](docs/M3_APP_RENDERING_2026-11-22.md)

## Earlier work sequence after M1 headless acceptance

The [November 13 UFS trial](docs/M1_UFS_FIRST_STAGE.md) reached Android second-stage init on 6.18 with the GSI and project vendor on internal storage. PID 1 verified and mounted both logical partitions and read the complete system build properties and main init script under enforcing.

1. **Complete the source-built TEE Keymaster path.** Trial 25 repaired the post-transaction version regression by moving version/HMAC queries onto the tested whitelist transport and contiguous buffer layout. On the same kernel and boot, the temporary key exercised TIME listener 11 command 770, resumed, was deleted, and the listener was removed; all three version checkpoints returned 0. The project HAL then registered and returned HMAC parameters to GSI keystore2. Keystore2 registered maintenance, and vdc earlyBootEnded exited with status 0. Implement shared-secret computation and HAL key generation, which still return UNIMPLEMENTED and leave boot-level key creation incomplete. Retain the same writable test volumes. The vendor patch date `1970-01-01` is an engineering placeholder and the TIME control uses USB-host UTC. Keep the secure-world firmware provenance explicit. [Trial 25](build/device/m1-ufs-keymaster-transport-2026-11-14.json) · [F.20 callbacks](build/device/m1-f20-keymaster-listeners-2026-11-14.json)
2. **Keep debugging on the accepted GSI baseline.** Trial 35's PDC/PON/PS_HOLD kernel passed disconnected power-key startup, locally retained adbd, enforcing/API 37/second-stage PID 1, verified UFS mounts, the 193.844-second post-reconnect soak and 1 MiB transfer. Its expired-lease fault then independently reset into diagnostics, disabled the recovery watchdog, entered EDL at 176.094 seconds and completed original restoration through the prepared host. No keys or host reboot command were used. The qualified recovery requires a waiting computer; a 45-second unattended EDL hold remains unresolved. Retain GSI for routine work, restoring F.20 for failures or comparisons. [Cold start](build/device/m1-disconnected-start-35-2026-11-14.json) · [Same-kernel recovery](build/device/m1-autonomous-recovery-35-2026-11-14.json)
3. **Replace measured board dependencies in M2.** Build the board DTB/DTBO and ramdisk/first-stage init from pinned source. Replace the temporary legacy PON alias with the source tree's upstream binding. Reproduce M1 on those exact artifacts, including disconnected startup, six UFS LUNs, verified mounts, diagnostics, ADB and watchdog recovery. Retain the explicit boot-firmware/TEE/peripheral firmware dependency inventory. [Power investigation](docs/M1_POWER_CONTROL.md)

After M3, rehearse one Android GSI update with the working kernel, board trees, ramdisk and project vendor held fixed. Compare VINTF, headless boot, desktop and subsystem smoke results against the previous GSI. Record any device-layer changes the new release actually requires.

Each milestone record should identify the source revision, kernel/DT/ramdisk/GSI/vendor hashes, boot conditions, observed output and the route back to a known-good image. Track subsystem results in the [compatibility matrix](docs/COMPATIBILITY_MATRIX.md) and use the [driver dependency map](docs/DRIVER_DEPENDENCY_MAP.md) to sequence ports.
