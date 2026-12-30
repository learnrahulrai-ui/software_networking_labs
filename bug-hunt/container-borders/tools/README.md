# Test machine

`mk.sh` makes a disk image from a Debian or Ubuntu tree in `root/` (made with debootstrap). `vm.py start` boots it in qemu.
`vm.py run 'commands'` runs commands inside and prints the output. No KVM needed, boot takes about 13 seconds.
Paths at the top of both files are from the hunt machine: change them first.
