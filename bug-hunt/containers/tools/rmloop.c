// rmloop DIR: write 1 to DIR/cgroup.kill, then call rmdir(DIR) until it works, the way container tools do
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <unistd.h>
int main(int c, char **v){ char b[256]; snprintf(b,256,"%s/cgroup.kill",v[1]); int f=open(b,O_WRONLY); if(write(f,"1",1)!=1) perror("kill"); close(f);
 while(rmdir(v[1])<0 && errno==EBUSY) usleep(100); return 0; }
