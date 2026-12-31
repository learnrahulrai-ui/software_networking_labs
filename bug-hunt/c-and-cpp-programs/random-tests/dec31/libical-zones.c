#include <libical/ical.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
/* reads "ZONE EPOCH" lines, prints the local time as libical sees it */
int main(int c, char **v) { char z[128]; long long t; icaltimezone_set_builtin_tzdata(c > 1 ? atoi(v[1]) : 0);
  while (scanf("%127s %lld", z, &t) == 2) { icaltimezone *tz = icaltimezone_get_builtin_timezone(z); if (!tz) { printf("%s %lld NOZONE\n", z, t); continue; }
    struct icaltimetype u = icaltime_from_timet_with_zone((time_t)t, 0, tz); struct icaltimetype l = u; l.zone = tz; long long back = icaltime_as_timet_with_zone(l, tz);
    printf("%s %lld %04d-%02d-%02dT%02d:%02d:%02d %lld\n", z, t, u.year, u.month, u.day, u.hour, u.minute, u.second, back - t); } }
