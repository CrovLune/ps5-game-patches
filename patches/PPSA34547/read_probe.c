/* Read-only diagnostics for PPSA34547 01.300.300. No game-memory writes. */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <sys/types.h>
#include <sys/sysctl.h>
#include <sys/user.h>
#include <ps5/kernel.h>
#ifndef GAME_PID
#error Compile with the freshly confirmed game PID
#endif
#define GAME_BASE 0x400000ULL
static const unsigned ranges[][3]={
 {0,0x4020000,4},{0x4020000,0x52e8000,1},{0x52e8000,0x5484000,1},
 {0x5484000,0x54b0000,3},{0x54b0000,0x562c000,1},
 {0x562c000,0x564c000,3},{0x564c000,0x5a5c000,3}
};
static uint64_t identity(void){
 int mib[4]={CTL_KERN,KERN_PROC,KERN_PROC_PROC,0};size_t n=0;
 if(sysctl(mib,4,0,&n,0,0)||n>16*1024*1024)return 0;n+=n/4;
 unsigned char *b=malloc(n);if(!b||sysctl(mib,4,b,&n,0,0))return 0;uint64_t birth=0;
 for(size_t o=0;o<n;){struct kinfo_proc *p=(void*)(b+o);if(!p->ki_structsize||o+p->ki_structsize>n)break;o+=p->ki_structsize;if(p->ki_pid==GAME_PID&&!strcmp(p->ki_comm,"eboot.bin"))birth=p->ki_start.tv_sec;}
 free(b);return birth;
}
static int maps_match(void){
 int mib[4]={CTL_KERN,KERN_PROC,KERN_PROC_VMMAP,GAME_PID};size_t n=0;
 if(sysctl(mib,4,0,&n,0,0)||n>16*1024*1024)return 0;n+=n/4;
 unsigned char *b=malloc(n);if(!b||sysctl(mib,4,b,&n,0,0))return 0;unsigned found=0;
 for(size_t o=0;o<n;){struct kinfo_vmentry *p=(void*)(b+o);if(!p->kve_structsize||o+p->kve_structsize>n)break;o+=p->kve_structsize;
  for(unsigned i=0;i<sizeof ranges/sizeof ranges[0];i++)if(p->kve_start==GAME_BASE+ranges[i][0]&&p->kve_end==GAME_BASE+ranges[i][1]&&p->kve_protection==ranges[i][2])found++;
 }
 free(b);return found==sizeof ranges/sizeof ranges[0];
}
static int errors;
static void rd(uint64_t a,void *b,size_t n){if(kernel_proc_copyout(GAME_PID,a,b,n)){memset(b,0,n);errors++;}}
static uint64_t q(uint64_t a){uint64_t v=0;rd(a,&v,8);return v;}
static uint32_t d(uint64_t a){uint32_t v=0;rd(a,&v,4);return v;}
static int valid(uint64_t a,size_t size){
 int mib[4]={CTL_KERN,KERN_PROC,KERN_PROC_VMMAP,GAME_PID};size_t n=0;if(!a||sysctl(mib,4,0,&n,0,0)||n>16*1024*1024)return 0;n+=n/4;unsigned char *b=malloc(n);if(!b||sysctl(mib,4,b,&n,0,0))return 0;int found=0;
 for(size_t o=0;o<n;){struct kinfo_vmentry *p=(void*)(b+o);if(!p->kve_structsize||o+p->kve_structsize>n)break;o+=p->kve_structsize;if(p->kve_start<=a&&a+size<=p->kve_end&&(p->kve_protection&1))found=1;}free(b);return found;
}


int snapshot(void){
 uint64_t birth=identity();if(!birth||!maps_match())return 2;
 uint64_t settings=q(GAME_BASE+0x568cf20),timing=q(GAME_BASE+0x56e1d40);if(!valid(settings,0x180)||!valid(timing,0xf60))return 3;
 unsigned char fallback[47];rd(GAME_BASE+0x1dd3779,fallback,sizeof fallback);
 unsigned char modeCode[2],hardware=0;rd(GAME_BASE+0x194b177,modeCode,2);rd(GAME_BASE+0x5a59f90,&hardware,1);
 printf("{\"pid\":%d,\"birth\":%llu,\"settings\":\"0x%llx\",\"timing\":\"0x%llx\",\"enhancedHardwareFlag\":%u,\"vsyncMode\":%u,\"maxFpsBits\":%u,\"appliedTiming\":[%u,%u,%u],\"modeBranch\":\"%02x%02x\",\"settingWords\":[",GAME_PID,(unsigned long long)birth,(unsigned long long)settings,(unsigned long long)timing,hardware,d(settings+0xa4),d(settings+0x124),d(timing+8),d(timing+12),d(timing+16),modeCode[0],modeCode[1]);
 for(unsigned i=0;i<0x180/4;i++)printf("%s%u",i?",":"",d(settings+i*4));
 printf("],\"timingWords\":[");for(unsigned i=0;i<0x38/4;i++)printf("%s%u",i?",":"",d(timing+i*4));
 printf("],\"frameIds\":[");for(unsigned i=0;i<16;i++)printf("%s%llu",i?",":"",(unsigned long long)q(timing+0x28+i*0xa8));printf("],\"fallbackBytes\":\"");for(unsigned i=0;i<sizeof fallback;i++)printf("%02x",fallback[i]);printf("\",\"rtEntryBytes\":\"");unsigned char rtEntry[7],rtHelper[12];rd(GAME_BASE+0x3a59010,rtEntry,sizeof rtEntry);rd(GAME_BASE+0x3a59092,rtHelper,sizeof rtHelper);for(unsigned i=0;i<sizeof rtEntry;i++)printf("%02x",rtEntry[i]);printf("\",\"rtHelperBytes\":\"");for(unsigned i=0;i<sizeof rtHelper;i++)printf("%02x",rtHelper[i]);
 printf("\",\"rtSettings\":[");for(unsigned i=0;i<8;i++)printf("%s%u",i?",":"",d(settings+0xa8+i*4));printf("],\"upscalerMode\":%u,\"nodxr\":%u",d(settings+0xc8),d(GAME_BASE+0x5685e74)>>24);printf(",\"rtInitBytes\":\"");unsigned char rtInit[5],cap=0;rd(GAME_BASE+0x1dd4466,rtInit,sizeof rtInit);for(unsigned i=0;i<sizeof rtInit;i++)printf("%02x",rtInit[i]);uint64_t device=q(GAME_BASE+0x56e1ea8);if(valid(device,0x1c9))rd(device+0x1c8,&cap,1);else errors++;printf("\",\"deviceRTCapability\":%u,\"rtMasterFlag\":%u,\"reflectionEnableCvar\":%u,\"rtFrameFlags\":[",cap,d(GAME_BASE+0x5637bf4)&255,d(GAME_BASE+0x58bbdac)&255);for(unsigned i=0;i<24;i++)printf("%s%u",i?",":"",d(GAME_BASE+0x58bbf88+i)&255);printf("]");uint32_t handle=d(GAME_BASE+0x56e1ea0);if(identity()!=birth||!maps_match())errors++;printf(",\"videoHandle\":%u,\"readErrors\":%d,\"ok\":%s}\n",handle,errors,errors==0?"true":"false");return errors;
}
#include <time.h>
#include <unistd.h>
static double seconds(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+t.tv_nsec/1e9;}
int sample_frames(void){
 uint64_t birth=identity();if(!birth||!maps_match())return 2;
 uint64_t timing=q(GAME_BASE+0x56e1d40);if(!valid(timing,0xf60))return 3;
 printf("{\"pid\":%d,\"birth\":%llu,\"samples\":[",GAME_PID,(unsigned long long)birth);
 for(unsigned sample=0;sample<=24;sample++){
  if(sample)usleep(1000000);
  uint64_t ids[16],max=0,min=~0ULL;int coherent=0;
  for(unsigned attempt=0;attempt<5;attempt++){
   coherent=1;max=0;min=~0ULL;
   for(unsigned i=0;i<16;i++){ids[i]=q(timing+0x28+i*0xa8);if(ids[i]%16!=i)coherent=0;if(ids[i]>max)max=ids[i];if(ids[i]<min)min=ids[i];}
   if(max-min!=15)coherent=0;
   if(coherent)break;
  }
  printf("%s{\"seconds\":%.9f,\"latestFrameId\":%llu,\"coherent\":%s}",sample?",":"",seconds(),(unsigned long long)max,coherent?"true":"false");fflush(stdout);
  if(!coherent||identity()!=birth||q(GAME_BASE+0x56e1d40)!=timing){errors++;break;}
 }
 uint32_t hfr=d(timing+8),divisor=d(timing+12),limit=d(timing+16);if(identity()!=birth||!maps_match())errors++;printf("],\"appliedTiming\":[%u,%u,%u],\"readErrors\":%d,\"ok\":%s}\n",hfr,divisor,limit,errors,errors==0?"true":"false");return errors;
}

int main(void){
#ifdef SAMPLE_FRAMES
 return sample_frames();
#else
 return snapshot();
#endif
}
