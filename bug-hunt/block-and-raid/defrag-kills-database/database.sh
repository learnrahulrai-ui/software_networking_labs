. $LAB/lib.sh
# a real MariaDB server with its default settings, on btrfs with the no-copy-on-write flag, while the folder is defragmented. env: FIX COW PASSES
dmesg -n 1; [ -n "$FIX" ] && echo Y > /sys/module/btrfs/parameters/defrag_dio_fix
d=/sys/kernel/config/nullb/nba; mkdir $d; echo 1400 > $d/size; echo 1 > $d/memory_backed; echo 512 > $d/blocksize; echo 2 > $d/queue_mode; echo 2 > $d/irqmode; echo ${LAT:-100000} > $d/completion_nsec; echo 1 > $d/power
ROWS=${ROWS:-20000}; mkdir -p /mnt/a; mkfs.btrfs -q /dev/nba; mount /dev/nba /mnt/a; mkdir /mnt/a/mysql; [ -z "$COW" ] && chattr +C /mnt/a/mysql
O="--no-defaults --user=root --datadir=/mnt/a/mysql --innodb-buffer-pool-size=${BP:-32M}"; ip link set lo up 2>/dev/null
mariadb-install-db $O --auth-root-authentication-method=normal --skip-test-db > /tmp/i.log 2>&1 || tail -5 /tmp/i.log
mariadbd $O --socket=/tmp/m.sock --skip-networking > /tmp/m.err 2>&1 & M=$!
C="mariadb --no-defaults -uroot -S /tmp/m.sock"; for i in $(seq 100); do $C -e 'select 1' >/dev/null 2>&1 && break; sleep 0.2; done
$C -Ne "select version(); show variables like 'innodb_flush_method'; show variables like 'innodb_use_native_aio'; show variables like 'innodb_log_file_buffering'; create database t; use t; create table a(id int primary key auto_increment, k int, v varchar(3000), key(k)) engine=innodb; insert into a(k,v) select rand()*1e9, repeat('x',2500) from seq_1_to_${ROWS:-60000};"
ls -l /mnt/a/mysql/t/a.ibd /mnt/a/mysql/ib_logfile0 | awk '{print $5,$9}'
( i=0; while [ ! -e /tmp/stop ]; do i=$((i+1)); head -c 20000 /dev/urandom > /mnt/a/x$((i%2000)); sync -f /mnt/a/x$((i%2000)) 2>/dev/null; sleep 0.05; done ) &
$C -Ne "$(for w in 1 2 3 4; do echo "create table t.b$w(id int primary key auto_increment, k int, v varchar(3000), key(k)) engine=innodb;"; done)"
for w in 1 2 3 4; do ( n=0; while [ ! -e /tmp/stop ]; do $C t -e "$(for q in 1 2 3 4 5 6 7 8 9 10; do echo "insert into b$w(k,v) select rand()*1e9, repeat(char(65+rand()*25),2500) from seq_1_to_40; update a set k=floor(rand()*1e9),v=repeat(char(65+rand()*25),2500) where id between $((r=RANDOM%ROWS)) and $((r+30));"; done)" 2>/tmp/e.$w || { echo "client $w: $(head -c 150 /tmp/e.$w)"; break; }; n=$((n+20)); done; echo "client $w commits $n" ) & done
sleep 3; t0=$(date +%s); n=0; for i in $(seq ${PASSES:-20}); do kill -0 $M 2>/dev/null || break; btrfs filesystem defragment -r /mnt/a >/dev/null; n=$i; done; echo "defrag passes $n in $(( $(date +%s)-t0 )) s; server $(kill -0 $M 2>/dev/null && echo alive || echo DEAD)"; touch /tmp/stop; sleep 3
kill -0 $M 2>/dev/null && $C -e 'shutdown'; sleep 1; grep -iE "error|abort|fsync|signal|assert|fatal" /tmp/m.err | head -8 | cut -c1-200; dmesg | grep -A1 "Page cache"
echo "RESULT: the server $(grep -q FATAL /tmp/m.err && echo KILLED ITSELF || echo survived)"
