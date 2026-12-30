// cgfuzz SEED ROUNDS [flags]: random group/freeze/stop/trace/kill/move operations, checked against a small model.
// Model: a thread must make progress unless its process is stopped, traced-stopped or in a frozen group.
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <sched.h>
#include <signal.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/ptrace.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#include <linux/sched.h>
#define NP 7
#define NT 3
#define NG 9
#define ROOT "/sys/fs/cgroup/fz"
struct sh { volatile unsigned long hb[NP][NT]; volatile int gen[NP]; volatile int mode[NP]; volatile int tid[NP][NT]; volatile int mainexit[NP]; } *sh;
static unsigned rs; static unsigned rnd(unsigned n){ rs = rs*1103515245u+12345u; return (rs>>12)%n; }
static __thread unsigned ts; static unsigned trnd(unsigned n){ ts = ts*1103515245u+12345u; return (ts>>12)%n; }
static int FL_NOTRACE, FL_NOEXEC, FL_NOMAINEXIT, FL_NOCPU;
static char hist[400][120]; static int nh; static double now(){ struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t); return t.tv_sec+t.tv_nsec/1e9; }
static void lg(const char *f,...){ va_list a; va_start(a,f); vsnprintf(hist[nh++%400],120,f,a); va_end(a); }
/* ---------------- worker process ---------------- */
static int slot; static char **gargv; static char selfexe[]="/proc/self/exe";
static void nap(long us){ struct timespec t={us/1000000,(us%1000000)*1000}; nanosleep(&t,0); }
static void *shortthr(void *a){ nap(300); return 0; }
static void onusr(int s){}
static void *worker(void *a){ long id=(long)a; ts = 77*id+sh->gen[slot]*131+slot*7+1; int gen=sh->gen[slot]; sh->tid[slot][id]=syscall(SYS_gettid);
  for(;;){ if(sh->gen[slot]!=gen) {} sh->hb[slot][id]++; 
   switch(trnd(12)){
    case 0: { pid_t c=vfork(); if(!c){ syscall(SYS_sched_yield); struct timespec t={0,500000}; syscall(SYS_nanosleep,&t,0); _exit(0);} int st; if(c>0) while(waitpid(c,&st,0)<0&&errno==EINTR); break; }
    case 1: { pid_t c=fork(); if(!c){ struct timespec t={0,300000}; syscall(SYS_nanosleep,&t,0); _exit(0);} int st; if(c>0) while(waitpid(c,&st,0)<0&&errno==EINTR); break; }
    case 2: { pthread_t t; if(!pthread_create(&t,0,shortthr,0)) pthread_join(t,0); break; }
    case 3: if(id==1 && !FL_NOEXEC && trnd(40)==0){ char b[16]; sprintf(b,"%d",slot); char *av[]={gargv[0],"-w",b,gargv[3],0}; extern char **environ; execve(selfexe,av,environ);} break;
    case 4: if(id==0 && !FL_NOMAINEXIT && sh->mainexit[slot]==1 && trnd(10)==0){ sh->mainexit[slot]=2; sh->hb[slot][0]=~0ul; pthread_exit(0);} break;
    case 5: for(volatile int i=0;i<20000;i++); break;
    default: nap(trnd(2000)+50); } } }
static void worker_main(int s){ slot=s; signal(SIGURG,onusr); sh->mainexit[s]= sh->mainexit[s]==2?0:sh->mainexit[s]; pthread_t t; for(long i=1;i<NT;i++) pthread_create(&t,0,worker,(void*)i); worker(0); }
/* ---------------- controller ---------------- */
struct grp { int used, parent, frz; char path[200]; } g[NG];
struct prc { int alive, pid, grp, stopped, traced, tstop; } p[NP];   /* traced: seized main thread or other; tstop: held in ptrace stop */
static int wr(const char *path,const char *f,const char *v){ char b[256]; snprintf(b,256,"%s/%s",path,f); int fd=open(b,O_WRONLY); if(fd<0) return -errno; int r=write(fd,v,strlen(v)); int e=errno; close(fd); return r<0?-e:0; }
static int rdev(const char *path,const char *f,const char *key){ char b[256],d[4096]; snprintf(b,256,"%s/%s",path,f); int fd=open(b,O_RDONLY); if(fd<0) return -1; int r=read(fd,d,4095); close(fd); if(r<0) return -1; d[r]=0; char *q=strstr(d,key); return q?atoi(q+strlen(key)):-1; }
static int efrz(int i){ for(;i>=0;i=g[i].parent) if(g[i].frz) return 1; return 0; }
static int under(int i,int a){ for(;i>=0;i=g[i].parent) if(i==a) return 1; return 0; }
static int bugs;
static void show(int pid){ char b[300]; snprintf(b,300,"for t in /proc/%d/task/*; do echo \"   $(cat $t/comm) $(grep -E '^(State|Pid|TracerPid|SigPnd|ShdPnd)' $t/status|tr '\\n\\t' '  ') wchan=$(cat $t/wchan)\"; grep -v ' ? ' $t/stack | head -6; done 2>/dev/null",pid); fflush(stdout); if(system(b)){} }
static void bug(const char *f,...){ va_list a; va_start(a,f); printf("\n!!! VIOLATION: "); vprintf(f,a); va_end(a); printf("\n history:\n"); int s=nh>45?nh-45:0; for(int i=s;i<nh;i++) printf("   %s\n",hist[i%400]); fflush(stdout); bugs++; }
static void dump(){ for(int i=0;i<NG;i++) if(g[i].used) printf("  g%d %s frz=%d efrz=%d events.frozen=%d populated=%d\n",i,g[i].path,g[i].frz,efrz(i),rdev(g[i].path,"cgroup.events","frozen "),rdev(g[i].path,"cgroup.events","populated ")); for(int i=0;i<NP;i++) if(p[i].alive){ printf("  p%d pid %d g%d stopped=%d traced=%d tstop=%d mainexit=%d\n",i,p[i].pid,p[i].grp,p[i].stopped,p[i].traced,p[i].tstop,sh->mainexit[i]); show(p[i].pid);} fflush(stdout); }
static int pickg(){ for(int k=0;k<50;k++){ int i=rnd(NG); if(g[i].used) return i; } return 0; }
static int pickp(){ for(int k=0;k<50;k++){ int i=rnd(NP); if(p[i].alive) return i; } return -1; }
static char *seedarg;
static void spawn(){ int s=-1; for(int i=0;i<NP;i++) if(!p[i].alive){ s=i; break; } if(s<0) return; int gi=pickg(); memset((void*)sh->hb[s],0,sizeof sh->hb[s]); sh->gen[s]++; sh->mainexit[s]=rnd(4)==0;
  int fd=open(g[gi].path,O_RDONLY|O_DIRECTORY); struct clone_args ca={0}; int into=rnd(2); ca.exit_signal=SIGCHLD; if(into){ ca.flags=CLONE_INTO_CGROUP; ca.cgroup=fd; }
  pid_t c=syscall(SYS_clone3,&ca,sizeof ca); if(!c){ char b[16]; sprintf(b,"%d",s); char *av[]={gargv[0],"-w",b,seedarg,0}; extern char **environ; execve(selfexe,av,environ); _exit(9);} close(fd); if(c<0){ lg("clone3 fail %d",errno); return; }
  if(!into){ char b[16]; sprintf(b,"%d",c); int r=wr(g[gi].path,"cgroup.procs",b); if(r) { bug("move of new process failed %d",r);} }
  p[s]=(struct prc){1,c,gi,0,0,0}; lg("spawn p%d pid %d in g%d into=%d mainexit=%d",s,c,gi,into,sh->mainexit[s]); }
static int reap(int i,double lim){ double t=now(); int st; for(;;){ int r=waitpid(p[i].pid,&st,WNOHANG|__WALL); if(r==p[i].pid && (WIFEXITED(st)||WIFSIGNALED(st))) return 0; if(r<0&&errno==ECHILD) return 0; if(now()-t>lim) return -1; usleep(2000);} }
static void killp(int i,const char *why){ if(reap(i,8)){ bug("p%d pid %d did not die after %s",i,p[i].pid,why); dump(); ptrace(PTRACE_DETACH,p[i].pid,0,0); } p[i].alive=0; }
static int waits_for_frozen_child(int pid,int tid);
static int tracer_of(int pid){ char b[100]; snprintf(b,100,"/proc/%d",pid); return rdev(b,"status","TracerPid:\t"); }
static void tstep(int i){ /* tracing by the controller, main thread only */
  int st; int pid=p[i].pid; if(sh->mainexit[i]||FL_NOTRACE) return;
  if(!p[i].traced){ if(ptrace(PTRACE_SEIZE,pid,0,0)==0){ p[i].traced=1; lg("seize p%d",i);} return; }
  if(tracer_of(pid)!=getpid()){ lg("p%d lost its tracer (exec by another thread)",i); p[i].traced=p[i].tstop=0; return; }
  if(!p[i].tstop){ if(rnd(3)==0||1){ ptrace(PTRACE_INTERRUPT,pid,0,0); double t=now(); int r; while((r=waitpid(pid,&st,WNOHANG|__WALL|WSTOPPED))==0 && now()-t<8) usleep(500); if(r==0&&waits_for_frozen_child(pid,pid)){ lg("interrupt p%d pending, waits for a frozen child",i); p[i].traced=2; return; } if(r==0){ bug("p%d no stop after PTRACE_INTERRUPT",i); dump(); return;} if(r==pid&&WIFSTOPPED(st)){ p[i].tstop=1; lg("interrupt p%d -> stop %x",i,st);} else { lg("interrupt p%d -> r=%d st=%x",i,r,st); if(r==pid) p[i].alive=0; } } return; }
  if(rnd(2)){ int r=ptrace(PTRACE_CONT,pid,0,0); lg("cont p%d r=%d",i,r); p[i].tstop=0; if(r) p[i].traced=0; } else { int r=ptrace(PTRACE_DETACH,pid,0,0); lg("detach p%d r=%d",i,r); p[i].tstop=0; p[i].traced=0; } }
static void drain(){ /* a running tracee may report stops of its own (signals, group stop): let it go on */
  for(int i=0;i<NP;i++) if(p[i].alive&&p[i].traced&&tracer_of(p[i].pid)==0){ lg("p%d lost its tracer",i); p[i].traced=p[i].tstop=0; }
  for(int i=0;i<NP;i++) if(p[i].alive&&p[i].traced&&!p[i].tstop){ int st,r; while((r=waitpid(p[i].pid,&st,WNOHANG|__WALL))>0){ if(WIFSTOPPED(st)){ int sig=WSTOPSIG(st), ev=st>>16; if(ev==PTRACE_EVENT_STOP){ if(sig==SIGTRAP||sig==0) ptrace(PTRACE_CONT,p[i].pid,0,0); else ptrace(PTRACE_LISTEN,p[i].pid,0,0);} else ptrace(PTRACE_CONT,p[i].pid,0,(ev||sig==SIGTRAP)?0:sig); lg("tracee p%d reported %x",i,st);} else { p[i].alive=0; lg("tracee p%d died %x",i,st); bug("p%d died by itself (%x)",i,st); break; } } } }
/* a thread may wait for a helper child which stayed behind in a frozen group */
static int waits_for_frozen_child(int pid,int tid){ char b[300],d[2000]; snprintf(b,300,"/proc/%d/task/%d/children",pid,tid); FILE *f=fopen(b,"r"); if(!f) return 0; int c,res=0; while(fscanf(f,"%d",&c)==1){ snprintf(b,300,"/proc/%d/cgroup",c); FILE *h=fopen(b,"r"); if(!h) continue; d[0]=0; if(fgets(d,2000,h)){ d[strcspn(d,"\n")]=0; char *q=strstr(d,"::"); if(q){ char e[2100]; snprintf(e,2100,"/sys/fs/cgroup%s",q+2); if(rdev(e,"cgroup.events","frozen ")==1||strstr(q,"(deleted)")) res=1; } } fclose(h);} fclose(f); return res; }
/* is any task listed in the subtree of group i? */
static int listed(int i){ for(int k=0;k<NG;k++) if(g[k].used&&under(k,i)){ char b[256]; snprintf(b,256,"%s/cgroup.threads",g[k].path); FILE *f=fopen(b,"r"); int x; int n=f?fscanf(f,"%d",&x):0; if(f) fclose(f); if(n==1) return 1; } return 0; }
static void check(){ static unsigned long a[NP][NT]; double t0=now(); int bad=1; char why[200]="";
  while(bad && now()-t0<10){ bad=0; drain(); memcpy(a,(void*)sh->hb,sizeof a); int fz[NP]; for(int i=0;i<NP;i++) fz[i]=p[i].alive&&rdev(g[p[i].grp].path,"cgroup.events","frozen ")==1; double t1=now(); usleep(60000); drain();
   for(int i=0;i<NG&&!bad;i++) if(g[i].used){ int f=rdev(g[i].path,"cgroup.events","frozen "); if(f!=efrz(i)){ bad=1; snprintf(why,200,"g%d events.frozen=%d, model says %d",i,f,efrz(i)); } int pop=0; for(int j=0;j<NP;j++) if(p[j].alive&&under(p[j].grp,i)) pop=1; int q=rdev(g[i].path,"cgroup.events","populated "); if(q!=pop && !(q==1&&listed(i))){ bad=2; snprintf(why,200,"g%d populated=%d, model says %d",i,!pop,pop);} }
   if(bad) continue;
   for(int i=0;i<NP&&!bad;i++) if(p[i].alive) for(int j=0;j<NT;j++){ if(j==0&&sh->mainexit[i]==2) continue; int hold=p[i].stopped||efrz(p[i].grp)||(j==0&&p[i].tstop); unsigned long d=sh->hb[i][j]-a[i][j]; if(hold&&d){ bad=3; snprintf(why,200,"p%d thread %d RUNS (+%lu) but should be held (stopped=%d efrz=%d tstop=%d)",i,j,d,p[i].stopped,efrz(p[i].grp),p[i].tstop);} if(!hold&&!d){ /* a thread may wait for a held sibling (exec, join, vfork): only when tstop */ if(p[i].tstop||waits_for_frozen_child(p[i].pid,sh->tid[i][j])) continue; bad=4; snprintf(why,200,"p%d thread %d STUCK (stopped=%d efrz=%d traced=%d)",i,j,p[i].stopped,efrz(p[i].grp),p[i].traced);} } }
  if(bad){ bug("%s",why); dump(); } }
int main(int c,char **v){ gargv=v; int fd=open("/dev/shm/fz",O_RDWR|O_CREAT,0600); if(ftruncate(fd,65536)){} sh=mmap(0,65536,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0); close(fd);
  char *fl=c>3?v[3]:""; FL_NOTRACE=!!strchr(fl,'t'); FL_NOEXEC=!!strchr(fl,'e'); FL_NOMAINEXIT=!!strchr(fl,'m'); seedarg=fl;
  if(!strcmp(v[1],"-w")){ worker_main(atoi(v[2])); }
  rs=atoi(v[1])*2654435761u+1; int rounds=atoi(v[2]); signal(SIGCHLD,SIG_DFL);
  mkdir(ROOT,0755); g[0]=(struct grp){1,-1,0,ROOT}; int ops=0; double T=now();
  for(int r=0;r<rounds&&bugs<2;r++){ int n=3+rnd(14);
   while(n--){ ops++; drain(); int i,k; switch(rnd(16)){
     case 0: case 1: spawn(); break;
     case 2: { int f=-1; for(k=1;k<NG;k++) if(!g[k].used) { f=k; break; } if(f<0) break; int pa=pickg(); int d=0; for(k=pa;k>0;k=g[k].parent) d++; if(d>2) break; g[f].parent=pa; g[f].frz=0; snprintf(g[f].path,200,"%s/c%d",g[pa].path,f); if(mkdir(g[f].path,0755)==0){ g[f].used=1; lg("mkdir g%d in g%d",f,pa);} break; }
     case 3: { i=pickg(); if(!i) break; if(rmdir(g[i].path)==0){ g[i].used=0; lg("rmdir g%d",i);} break; }
     case 4: case 5: case 6: { i=pickg(); g[i].frz=!g[i].frz; int e=wr(g[i].path,"cgroup.freeze",g[i].frz?"1":"0"); lg("freeze g%d = %d (%d)",i,g[i].frz,e); break; }
     case 7: case 8: case 9: { i=pickp(); if(i<0) break; k=pickg(); char b[16]; sprintf(b,"%d",p[i].pid); int e=wr(g[k].path,"cgroup.procs",b); lg("move p%d g%d -> g%d (%d)",i,p[i].grp,k,e); if(!e) p[i].grp=k; break; }
     case 10: { i=pickp(); if(i<0) break; if(p[i].traced) break; p[i].stopped=!p[i].stopped; kill(p[i].pid,p[i].stopped?SIGSTOP:SIGCONT); lg("%s p%d",p[i].stopped?"STOP":"CONT",i); break; }
     case 11: case 12: { i=pickp(); if(i>=0&&!p[i].stopped) tstep(i); break; }
     case 13: { i=pickp(); if(i>=0){ kill(p[i].pid,SIGURG); lg("URG p%d",i);} break; }
     case 14: { i=pickp(); if(i<0||rnd(2)) break; lg("KILL p%d",i); kill(p[i].pid,SIGKILL); killp(i,"SIGKILL"); break; }
     case 15: { if(rnd(3)) break; i=pickg(); lg("cgroup.kill g%d",i); wr(g[i].path,"cgroup.kill","1"); for(k=0;k<NP;k++) if(p[k].alive&&under(p[k].grp,i)) killp(k,"cgroup.kill"); break; }
     } if(rnd(3)==0) usleep(rnd(3000)); }
   lg("-- check"); check(); if(r%50==49){ printf("round %d ops %d t=%.0f\n",r+1,ops,now()-T); fflush(stdout);} }
  printf("END seed %s rounds %d ops %d violations %d t=%.0f\n",v[1],rounds,ops,bugs,now()-T); fflush(stdout); return 0; }
