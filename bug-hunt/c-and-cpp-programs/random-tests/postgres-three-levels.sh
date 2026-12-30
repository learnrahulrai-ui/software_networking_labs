P=$1; # usage: three-levels.sh <folder with psql and pg_dump>, server at /tmp
 export PGHOST=/tmp
$P/psql -qX -d postgres -c "drop database if exists x1" -c "drop database if exists x2" -c "create database x1" -c "create database x2" 2>/dev/null
$P/psql -qX -d x1 <<'S'
create table a (id int, price numeric default 10);
create table b () inherits (a);
create table c () inherits (b);
alter table b alter price drop default;
S
$P/pg_dump x1 > /tmp/x.sql; $P/psql -qX -d x2 -f /tmp/x.sql 2>&1 | grep ERR; grep -n "SET DEFAULT\|DROP DEFAULT" /tmp/x.sql
for d in x1 x2; do $P/psql -qX -d $d -c "insert into c (id) values (1)" -c "select tableoid::regclass, * from a" ; done
