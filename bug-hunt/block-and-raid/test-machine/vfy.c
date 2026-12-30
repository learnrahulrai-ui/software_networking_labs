// vfy: writes tagged sectors to a block device and checks every read against what was written.
// vfy DEV STATE run  secs threads weights(w,r,d,z,f) maxblk seed
// vfy DEV STATE check [crash]
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <fcntl.h>
#include <unistd.h>
#include <pthread.h>
#include <errno.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/ioctl.h>
#include <linux/fs.h>
#include <time.h>
#define BS 4096
typedef struct { uint32_t issued, done, dur, ldisc, lzero; uint8_t busy, known; uint16_t pad; uint64_t stamp; } B;
typedef struct { uint64_t nb, clock, durclk, seed; } H;
typedef struct { uint64_t magic, sec; uint32_t ver, sum; } T;
#define MAG 0x56465956465931ULL
static H *h; static B *b; static int fd; static pthread_mutex_t mu=PTHREAD_MUTEX_INITIALIZER;
static volatile int stop; static int bad, ioerr; static int W[5], maxblk; static uint64_t cnt[5]; static int cutfd=-1;
static uint32_t mix(uint64_t s,uint32_t v){ s=(s^v)*0x9E3779B97F4A7C15ULL; s^=s>>29; return (uint32_t)(s*0xBF58476D1CE4E5B9ULL>>32); }
static void fill(char*p,uint64_t blk,uint32_t v){ for(int i=0;i<8;i++){ T*t=(T*)(p+i*512); uint32_t *q=(uint32_t*)t; uint32_t m=mix(blk*8+i,v); for(int k=6;k<128;k++) q[k]=m+k; t->magic=MAG; t->sec=blk*8+i; t->ver=v; t->sum=m; } }
// returns version, 0 for zeros, -1 garbage, -2 wrong place
static long rd1(char*p,uint64_t sec,uint64_t*got){ T*t=(T*)p; uint32_t*q=(uint32_t*)p; if(t->magic==MAG){ *got=t->sec; if(t->sec!=sec) return -2; uint32_t m=mix(sec,t->ver); if(t->sum!=m) return -1; for(int k=6;k<128;k++) if(q[k]!=m+k) return -1; return t->ver; } for(int k=0;k<128;k++) if(q[k]) return -1; return 0; }
static void rep(const char*w,uint64_t blk,int s,long v,uint64_t got,B x){ if(__sync_fetch_and_add(&bad,1)<12) printf("BAD %s block %llu (sector %llu): found %s%ld%s, wanted version %u (durable %u issued %u lastdiscard %u lastzero %u)\n",w,(unsigned long long)blk,(unsigned long long)(blk*8+s), v==0?"zeros ":v==-1?"garbage ":v==-2?"other sector ":"version ",v==-2?(long)got:v,"",x.done,x.dur,x.issued,x.ldisc,x.lzero); }
static void chk(char*p,uint64_t blk,int crash,const char*w){ B x=b[blk]; if(!x.known) return; uint32_t lo=crash?(x.stamp<=h->durclk?x.done:x.dur):x.done; if(x.ldisc&&x.ldisc>=lo) return; if(crash&&lo==0) return;
 for(int s=0;s<8;s++){ uint64_t g=0; long v=rd1(p+s*512,blk*8+s,&g); int ok; if(!crash){ ok = (x.lzero==x.done&&x.lzero)? v==0 : v==(long)x.done; } else { ok = (v>0&&v>=(long)lo&&v<=(long)x.issued&&v!=(long)x.lzero)||(v==0&&x.lzero>=lo&&x.lzero); } if(!ok){ rep(w,blk,s,v,g,x); break; } } }
static void adopt(char*p,uint64_t blk){ B*x=&b[blk]; uint64_t g; long z=rd1(p,blk*8,&g); int same=1; for(int q=1;q<8;q++) if(rd1(p+q*512,blk*8+q,&g)!=z) same=0; if(x->known){ if(same&&z>0&&z!=(long)x->lzero){ x->done=z; if(x->ldisc>=z) x->ldisc=0; if(x->lzero>=z) x->lzero=0; } else { x->known=0; x->done=0; x->ldisc=0; x->lzero=0; } x->stamp=0; x->dur=x->done; } }
static int grab(uint64_t s,int n){ for(int i=0;i<n;i++) if(b[s+i].busy) return 0; for(int i=0;i<n;i++) b[s+i].busy=1; return 1; }
static void setdone(uint64_t blk,uint32_t v){ B*x=&b[blk]; if(x->stamp<=h->durclk) x->dur=x->done; x->done=v; x->stamp=++h->clock; x->known=1; }
static void* th(void*a){ unsigned r=(unsigned)(uintptr_t)a; char*buf; if(posix_memalign((void**)&buf,4096,(size_t)BS*maxblk)) return 0; int tot=0; for(int i=0;i<5;i++) tot+=W[i];
 while(!stop){ int k=rand_r(&r)%tot, op=0; while(k>=W[op]) k-=W[op++]; if(op==4){ pthread_mutex_lock(&mu); uint64_t c=h->clock; pthread_mutex_unlock(&mu); if(fsync(fd)){ if(!stop) printf("fsync error %d\n",errno); ioerr++; stop=1; break;} if(cutfd>=0){ char q='N'; if(pread(cutfd,&q,1,0)==1&&q=='Y'){ stop=1; break; } } pthread_mutex_lock(&mu); if(c>h->durclk){ for(int z=0;z<1;z++); h->durclk=c; } pthread_mutex_unlock(&mu); cnt[4]++; continue; }
  int n=1; int e=rand_r(&r)%8; n=1<<(rand_r(&r)%8); if(n>maxblk) n=maxblk; uint64_t s=((uint64_t)rand_r(&r)<<15^rand_r(&r))%(h->nb-n+1); if(e<5) s=s/n*n; if(op==2&&n<16&&maxblk>=64){ n=64; s=((uint64_t)rand_r(&r)<<15^rand_r(&r))%(h->nb/n)*n; }
  uint32_t vs[256]; pthread_mutex_lock(&mu); if(!grab(s,n)){ pthread_mutex_unlock(&mu); continue; } if(op!=1) for(int i=0;i<n;i++){ vs[i]=++b[s+i].issued; if(op==2) b[s+i].ldisc=vs[i]; if(op==3) b[s+i].lzero=vs[i]; } pthread_mutex_unlock(&mu);
  int rc=0; errno=0; uint64_t R[2]={s*BS,(uint64_t)n*BS};
  if(op==0){ for(int i=0;i<n;i++) fill(buf+i*BS,s+i,vs[i]); rc=pwrite(fd,buf,n*BS,s*BS)!=n*BS; }
  else if(op==1){ rc=pread(fd,buf,n*BS,s*BS)!=n*BS; if(!rc) for(int i=0;i<n;i++) chk(buf+i*BS,s+i,0,"read"); }
  else if(op==2) rc=ioctl(fd,BLKDISCARD,R)!=0; else rc=ioctl(fd,BLKZEROOUT,R)!=0;
  if(rc){ if(op==2&&errno==EOPNOTSUPP) rc=0; else { if(!stop||errno) { if(__sync_fetch_and_add(&ioerr,1)<3) printf("io error op %d block %llu n %d errno %d\n",op,(unsigned long long)s,n,errno);} stop=1; } }
  pthread_mutex_lock(&mu); for(int i=0;i<n;i++){ if(!rc&&op!=1) setdone(s+i,vs[i]); if(rc&&op!=1) b[s+i].known=0; b[s+i].busy=0; } pthread_mutex_unlock(&mu); cnt[op]++; if(bad>40) stop=1; }
 return 0; }
int main(int c,char**v){ if(c<4) return 2; setvbuf(stdout,0,_IOLBF,0); int run=!strcmp(v[3],"run"); cutfd=open("/sys/module/null_blk/parameters/cut",O_RDONLY); fd=open(v[1],(run?O_RDWR:O_RDONLY)|O_DIRECT); if(fd<0){perror(v[1]);return 2;} uint64_t sz=0; ioctl(fd,BLKGETSIZE64,&sz); uint64_t nb=sz/BS; int sf=open(v[2],O_RDWR|O_CREAT,0600); struct stat st; fstat(sf,&st); int fresh=st.st_size==0; if(!fresh){ H t; if(pread(sf,&t,sizeof t,0)!=sizeof t) return 2; if(t.nb<nb&&run&&getenv("GROW")){ if(ftruncate(sf,sizeof(H)+nb*sizeof(B))) return 2; t.nb=nb; if(pwrite(sf,&t,sizeof t,0)<0) return 2; } nb=t.nb; } else if(ftruncate(sf,sizeof(H)+nb*sizeof(B))) return 2;
 h=mmap(0,sizeof(H)+nb*sizeof(B),PROT_READ|PROT_WRITE,MAP_SHARED,sf,0); b=(B*)(h+1); if(fresh){ h->nb=nb; h->clock=1; }
 if(run){ int secs=atoi(v[4]),t=atoi(v[5]); sscanf(v[6],"%d,%d,%d,%d,%d",W,W+1,W+2,W+3,W+4); maxblk=atoi(v[7]); if(maxblk>256)maxblk=256; unsigned seed=atoi(v[8]); for(uint64_t i=0;i<nb;i++) b[i].busy=0; pthread_t p[64]; for(int i=0;i<t;i++) pthread_create(p+i,0,th,(void*)(uintptr_t)(seed*1000+i)); struct timespec q={0,50000000}; for(int i=0;i<secs*20&&!stop;i++){ nanosleep(&q,0); if(getenv("STOPFILE")&&!access(getenv("STOPFILE"),F_OK)) break; } stop=1; for(int i=0;i<t;i++) pthread_join(p[i],0); printf("run: w%llu r%llu d%llu z%llu f%llu bad=%d ioerr=%d\n",(unsigned long long)cnt[0],(unsigned long long)cnt[1],(unsigned long long)cnt[2],(unsigned long long)cnt[3],(unsigned long long)cnt[4],bad,ioerr); }
 else { int crash=c>4&&!strcmp(v[4],"crash"); char*buf; if(posix_memalign((void**)&buf,4096,BS*256)) return 2; uint64_t kn=0; for(uint64_t s=0;s<nb;s+=256){ int n=nb-s<256?nb-s:256; if(pread(fd,buf,n*BS,s*BS)!=n*BS){ for(int i=0;i<n;i++) if(pread(fd,buf,BS,(s+i)*BS)!=BS){ B*x=&b[s+i]; uint32_t lo=crash?(x->stamp<=h->durclk?x->done:x->dur):x->done; if(x->known&&crash&&lo==0){ x->known=0; x->done=0; x->dur=0; x->stamp=0; continue; } if(b[s+i].known&&ioerr++<5) printf("cannot read block %llu errno %d\n",(unsigned long long)(s+i),errno); } else { chk(buf,s+i,crash,"check"); if(crash&&getenv("ADOPT")) adopt(buf,s+i); } continue; } for(int i=0;i<n;i++){ kn+=b[s+i].known; chk(buf+i*BS,s+i,crash,"check"); if(crash&&getenv("ADOPT")) adopt(buf+i*BS,s+i); } } printf("check: %llu known blocks, bad=%d unreadable=%d\n",(unsigned long long)kn,bad,ioerr); }
 return bad||(!run&&ioerr)?1:0; }
