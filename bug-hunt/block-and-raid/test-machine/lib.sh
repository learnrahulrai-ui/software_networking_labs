nb() { # name sizeMB cacheMB
 local d=/sys/kernel/config/nullb/$1; mkdir $d; echo $2 > $d/size; echo 1 > $d/memory_backed; echo 512 > $d/blocksize; echo ${NBDISC:-0} > $d/discard; echo ${3:-0} > $d/cache_size; echo ${4:-0} > $d/fua 2>/dev/null; echo 2 > $d/queue_mode; echo 0 > $d/irqmode; echo 1 > $d/power; echo "$1 -> /dev/$1 cache $(cat /sys/block/$1/queue/write_cache)" >&2; }
powercut() { echo 0 > /sys/kernel/config/nullb/$1/power; sleep 0.2; echo 1 > /sys/kernel/config/nullb/$1/power; }
LC='activation{udev_sync=0 udev_rules=0 verify_udev_operations=0 monitoring=0} global{use_lvmpolld=0 locking_dir="/run/lock/lvm" etc="/tmp"} devices{types=["nullb",16] use_devicesfile=0 scan=["/dev"] global_filter=["a|/dev/null.*|","a|/dev/nb.*|","a|/dev/loop.*|","a|/dev/md.*|","r|.*|"]} backup{backup=0 archive=0}'
l() { local c=$1; shift; lvm $c --config "$LC" "$@"; }
