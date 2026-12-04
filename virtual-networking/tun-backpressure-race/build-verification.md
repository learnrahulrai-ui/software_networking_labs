# Build verification

Date: 2026-12-04

The starter module was built from tun_race_lab.c without loading it.

Command:

    make KDIR=/usr/src/linux-headers-6.12.107+deb13-amd64

Result: successful external-module build (CC, MODPOST, LD). modinfo identified:

- module: tun_race_lab
- license: GPL
- description: Private TUN stop/wake worksheet model; no network operations
- vermagic: 6.12.107+deb13-amd64 SMP preempt mod_unload modversions

The default KDIR=/lib/modules/$(uname -r)/build was unavailable in the build container because its running kernel was 6.18.64 and /lib/modules/6.18.64/build did not exist. The explicit Debian 6.12.107 header tree was used instead.

No module was loaded. No test schedule was executed in kernel space. No real TUN/TAP device, route, packet, or CPU race was tested. The five TODO functions still return -EOPNOTSUPP until completed. The target Ubuntu 6.14 headers were not available in this build environment, so that exact kernel build remains unverified.
