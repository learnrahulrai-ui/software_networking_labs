// hot FILE MB secs mode : page p of FILE is quiet unless HOT(p). Quiet pages hold a fixed pattern.
// mode fill | run | check
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <fcntl.h>
#include <unistd.h>
#include <pthread.h>
#include <time.h>
#define HOT(p) ((p)%512<128 && (p)%8==5)
static int fd; static long np; static volatile int stop; static unsigned long n;
static void pat(uint64_t*b,long p,uint64_t v){ for(int i=0;i<512;i++) b[i]=(uint64_t)p*1000003+i*7+v*0x9E3779B97F4A7C15ULL; }
static void*wr(void*a){ unsigned s=(long)a; uint64_t b[512]; while(!stop){ long p=((long)rand_r(&s)%(np/512))*512+(rand_r(&s)%16)*8+5; if(p>=np) continue; pat(b,p,rand_r(&s)+1); if(pwrite(fd,b,4096,p*4096)!=4096){perror("write");exit(1);} __sync_fetch_and_add(&n,1); if(rand_r(&s)%64==0) usleep(100);} return 0; }
static void*sy(void*a){ while(!stop){ if(fdatasync(fd)){perror("sync");exit(1);} } return 0; }
int main(int c,char**v){ int o=strcmp(v[4],"check")?O_RDWR|O_CREAT:O_RDONLY; fd=open(v[1],o,0600); if(fd<0){perror(v[1]);return 1;} np=atol(v[2])*256; uint64_t b[512],e[512];
 if(!strcmp(v[4],"fill")){ for(long p=0;p<np;p++){ pat(b,p,0); if(pwrite(fd,b,4096,p*4096)!=4096) return 1; } fsync(fd); return 0; }
 if(!strcmp(v[4],"run")){ pthread_t t[8]; for(long i=0;i<4;i++) pthread_create(t+i,0,wr,(void*)(i+1)); pthread_create(t+4,0,sy,0); sleep(atoi(v[3])); stop=1; for(int i=0;i<5;i++) pthread_join(t[i],0); fsync(fd); printf("%lu page writes\n",n); return 0; }
 posix_fadvise(fd,0,0,POSIX_FADV_DONTNEED); long bad=0,q=0,er=0; for(long p=0;p<np;p++){ if(HOT(p)) continue; q++; if(pread(fd,b,4096,p*4096)!=4096){er++;continue;} pat(e,p,0); if(memcmp(b,e,4096)) bad++; } printf("quiet pages %ld, wrong %ld, unreadable %ld\n",q,bad,er); return bad||er; }
