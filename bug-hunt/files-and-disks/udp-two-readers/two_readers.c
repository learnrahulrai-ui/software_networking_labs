// two threads block in recv() on ONE udp socket. sender: 1 warm-up packet, random gap, then a pair.
// every receiver that gets a packet of a pair keeps it for HOLD us. If the other packet of the pair
// is not received while the other thread sits in recv(), the packet was stranded.
#define _GNU_SOURCE
#include <arpa/inet.h>
#include <pthread.h>
#include <sched.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <linux/sockios.h>
#include <time.h>
#include <unistd.h>
static int rx, tx, sink, stx; static int fill; static long hold_ns = 3000000;
static long now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1000000000L+t.tv_nsec;}
struct msg{long round; int k; long sent;};
static long hist[17];static _Atomic long got[2]; static _Atomic int who[2]; static _Atomic int in_recv[2]; static _Atomic long cur;
static void pin(int c){cpu_set_t s;CPU_ZERO(&s);CPU_SET(c,&s);pthread_setaffinity_np(pthread_self(),sizeof s,&s);}
static int cpus[3]={0,1,2};
static void *recvr(void*a){int id=(int)(long)a;pin(cpus[id]);struct msg m;
 for(;;){in_recv[id]=1;if(recv(rx,&m,sizeof m,0)!=sizeof m)return 0;long t=now();in_recv[id]=0;
  if(m.k<0){while(now()<m.sent);continue;} if(m.k==9)return 0; who[m.k]=id;got[m.k]=t; while(now()<t+hold_ns&&atomic_load(&cur)==m.round);} }
static void*spin(void*a){pin(cpus[0]);struct sched_param p={0};pthread_setschedparam(pthread_self(),SCHED_IDLE,&p);for(;;)__asm__ volatile("pause");return 0;}
int main(int c,char**v){long rounds=c>1?atol(v[1]):5000;long maxgap=c>2?atol(v[2]):5000;if(c>3)cpus[2]=atoi(v[3]);
 rx=socket(AF_INET,SOCK_DGRAM,0);tx=socket(AF_INET,SOCK_DGRAM,0);struct sockaddr_in s={.sin_family=AF_INET,.sin_addr.s_addr=htonl(INADDR_LOOPBACK)};
 bind(rx,(void*)&s,sizeof s);socklen_t l=sizeof s;getsockname(rx,(void*)&s,&l);connect(tx,(void*)&s,l);
 sink=socket(AF_INET,SOCK_DGRAM,0);stx=socket(AF_INET,SOCK_DGRAM,0);struct sockaddr_in z={.sin_family=AF_INET,.sin_addr.s_addr=htonl(INADDR_LOOPBACK)};bind(sink,(void*)&z,sizeof z);socklen_t zl=sizeof z;getsockname(sink,(void*)&z,&zl);connect(stx,(void*)&z,zl);fill=c>4?atoi(v[4]):0;
 pthread_t idle;pthread_create(&idle,0,spin,0);
 pthread_t t[2];for(long i=0;i<2;i++)pthread_create(&t[i],0,recvr,(void*)i);pin(cpus[2]);usleep(20000);
 long stranded=0,worst=0;unsigned seed=1;
 for(long r=1;r<=rounds;r++){got[0]=got[1]=0;cur=r;struct msg w={r,-1,0},a={r,0,0},b={r,1,0};
  w.sent=now()+30000;send(tx,&w,sizeof w,0);long dl=rand_r(&seed)%maxgap-maxgap*3/4;long e=w.sent+dl;while(now()<e);
  a.sent=now();send(tx,&a,sizeof a,0);send(tx,&b,sizeof b,0);for(int f=0;f<fill;f++)send(stx,&b,sizeof b,0);long t0=now();
  while((!got[0]||!got[1])&&now()<t0+hold_ns*2/3);
  if(!got[0]||!got[1]){int q=0;ioctl(rx,SIOCINQ,&q);stranded++;hist[(dl+maxgap*3/4)*16/maxgap]++;if(stranded<=5)printf("round %ld got %d %d inq=%d in_recv=%d %d\n",r,!!got[0],!!got[1],q,(int)in_recv[0],(int)in_recv[1]);
    atomic_store(&cur,0);while(!got[0]||!got[1]);long d=(got[0]>got[1]?got[0]:got[1])-t0;if(d>worst)worst=d;}
  atomic_store(&cur,0);usleep(50);}
 for(int i=0;i<16;i++)if(hist[i])printf("gap %ld ns: %ld\n",i*maxgap/16-maxgap*3/4,hist[i]);
 printf("rounds=%ld stranded=%ld worst_wait_us=%ld\n",rounds,stranded,worst/1000);return 0;}
