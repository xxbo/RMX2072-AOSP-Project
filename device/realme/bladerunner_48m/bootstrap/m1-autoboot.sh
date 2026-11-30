#!/bin/busybox sh
# Autonomous UFS boot, except explicitly host-gated display experiments below.
# Display staging and host permission are separate: normal staged boots start
# locally; the explicit diagnostic variant still waits for a host signal.
set -eu
export PATH=/bin:/sbin
/bin/busybox --install -s /bin
mount -t devtmpfs devtmpfs /dev || mount -t tmpfs tmpfs /dev
mkdir -p /run /dev/pts /sys/kernel/debug /sys/fs/pstore
for pair in null:1:3 kmsg:1:11; do
    name=${pair%%:*}; numbers=${pair#*:}
    [ -c /dev/$name ] || mknod /dev/$name c "${numbers%:*}" "${numbers#*:}"
done
mount -t debugfs debugfs /sys/kernel/debug || true
mount -t pstore pstore /sys/fs/pstore || true
device=$(cat /sys/class/pmsg/pmsg0/dev)
[ -c /dev/pmsg0 ] || mknod /dev/pmsg0 c "${device%:*}" "${device#*:}"
boot=$(cat /proc/sys/kernel/random/boot_id)
mark() { printf 'RMX-M1-AUTO boot=%s state=%s\n' "$boot" "$1" > /dev/pmsg0; }
# Preserve the newest complete guard marker from the previous boot. A pending
# attempt must enter recovery rather than repeatedly start the same Android.
previous=$(/bin/first-stage-witness autoboot-state /sys/fs/pstore/pmsg-ramoops-0) || previous=unreadable
printf 'M1AUTO boot=%s previous=%s\n' "$boot" "$previous" > /dev/kmsg
# A staged display experiment is explicitly started by the host after image
# readback, even if the previous RAM journal is damaged. It never starts
# Android by itself. Preserve the journal decision rather than treating it as
# retained. The outer 180-second supervisor still bounds an absent host.
if [ -f /m3-display-staged ] && [ ! -f /m3-display-autostart ]; then
    printf '%s\n' "$boot" > /run/m3-display-gate-ready
    printf '%s\n' "$previous" > /run/m3-display-previous-guard
    /bin/busybox sh /diag-init.sh < /dev/null > /dev/kmsg 2>&1 &
    while [ ! -f /run/m3-display-start ]; do sleep 1; done
    [ "$(cat /run/m3-display-start)" = "$boot" ]
elif [ "$previous" != none ] && [ "${previous##*state=}" != retained ]; then
    mark recovery
    # Allow the host to retrieve the failed boot's pstore. Without a host the
    # same image enters EDL on its own after this bounded capture window.
    /bin/busybox sh /diag-init.sh < /dev/null > /dev/kmsg 2>&1 &
    sleep 30
    printf 'M1RECOVERY boot=%s uptime=%s\n' "$boot" "$(cat /proc/uptime)" > /run/m1-recovery-watchdog.log
    /bin/first-stage-witness recovery-stop-watchdog >> /run/m1-recovery-watchdog.log 2>&1
    cat /run/m1-recovery-watchdog.log > /dev/kmsg
    mark edl-watchdog-disabled
    # Observe two full 30-second AP-watchdog periods without userspace feeding.
    sleep 60
    exec /bin/reboot-edl edl
fi
# Keep the same pins -> fabric -> core ordering without opening a USB console.
# This comes after the previous-boot guard: autostart must not bypass recovery.
if [ -f /m3-display-autostart ]; then
    [ -f /m3-display-staged ]
    printf '%s\n' "$boot" > /run/m3-display-start
fi
mark attempt
autonomous=1
if [ -f /m3-display-staged ] && [ ! -f /m3-display-autostart ]; then autonomous=0; fi
printf 'M1EVENT autonomous=%s\nM1EVENT boot_id=%s\n' "$autonomous" "$boot" > /run/m1-autoboot.events
[ ! -f /m3-display-staged ] || printf 'M1EVENT display_staged=1\n' >> /run/m1-autoboot.events
[ ! -f /m3-display-autostart ] || printf 'M1EVENT display_autostart=1\n' >> /run/m1-autoboot.events
printf 'M1EVENT previous_guard=%s\n' "$previous" >> /run/m1-autoboot.events
printf 'M1EVENT boot_usb_state=%s\n' "$(cat /sys/class/udc/*/state 2>/dev/null || echo unavailable)" >> /run/m1-autoboot.events
# A real RTC is not yet available. Do not supply invented UTC to the optional
# TIME listener key probe; the Android HAL path still runs normally.
printf 'M1EVENT clock_source=unavailable fixed_time_probe=skipped\n' >> /run/m1-autoboot.events
if [ -f /m2-source-boot ]; then
    {
        printf 'M2BOOT boot_id=%s\n' "$boot"
        printf 'M2BOOT kernel_release=%s\n' "$(uname -r)"
        printf 'M2BOOT root_compatible=%s\n' "$(tr '\000' ' ' < /sys/firmware/devicetree/base/compatible)"
        printf 'M2BOOT board_id_hex=%s\n' "$(od -An -tx1 /sys/firmware/devicetree/base/oplus,dtsi_no | tr -d ' \n')"
        for component in base overlay; do
            marker=$(tr -d '\000' < "/sys/firmware/devicetree/base/realme,m2-$component-source")
            [ "$marker" = 20607-q-24a15224-m2 ]
            printf 'M2BOOT %s_source=%s\n' "$component" "$marker"
        done
        printf 'M2BOOT runtime_fdt_sha256=%s\n' "$(sha256sum /sys/firmware/fdt | cut -d' ' -f1)"
        printf 'M2BOOT first_stage_init_sha256=%s\n' "$(sha256sum /android-first-stage | cut -d' ' -f1)"
    } > /run/m2-boot.txt
fi
for attempt in $(seq 1 30); do
    if /bin/ufs-host-test preflight > /run/m1-preflight.log 2>&1; then break; fi
    sleep 1
done
# Read-only provider evidence for the PDC/SPMI power-control investigation.
{
    printf 'M1POWER boot=%s\n' "$boot"
    echo DEFERRED
    cat /sys/kernel/debug/devices_deferred
    echo SPMI
    ls -l /sys/bus/spmi/devices
    for device in /sys/bus/spmi/devices/*; do
        [ -e "$device" ] || continue
        driver=unbound
        [ ! -L "$device/driver" ] || driver=$(readlink -f "$device/driver")
        printf 'DEVICE=%s DRIVER=%s\n' "${device##*/}" "$driver"
        cat "$device/uevent"
    done
    echo POWER_LOG
    for device in /sys/bus/platform/devices/*power-on* /sys/bus/platform/devices/*pon@* /sys/bus/platform/devices/*restart*; do
        [ -e "$device" ] || continue
        driver=unbound
        [ ! -L "$device/driver" ] || driver=$(readlink -f "$device/driver")
        printf 'PLATFORM=%s DRIVER=%s\n' "${device##*/}" "$driver"
    done
    dmesg | grep -iE 'spmi|pmic|pdc|psci|power.?off|pon@|pwrkey' || true
} > /run/m1-power.txt 2>&1 || true
/bin/busybox sh /bin/first-stage-mount ufs install > /run/gsi17-run.log 2>&1
mark failed
exec /bin/reboot-edl edl
