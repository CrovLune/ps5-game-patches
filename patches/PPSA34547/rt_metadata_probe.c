/* Bounded read-only native preset metadata; compile for the current PID. */
#define main unused_probe_main
#include "read_probe.c"
#undef main
static unsigned nodes;
static void words(uint64_t a,unsigned size){printf("[");for(unsigned i=0;i<size/8;i++)printf("%s\"0x%llx\"",i?",":"",(unsigned long long)q(a+i*8));printf("]");}
static void node(uint64_t p,unsigned depth){
 if(depth>8||nodes>=16||!valid(p,0x68)){errors++;return;}unsigned char nil=0;rd(p+0x19,&nil,1);if(nil)return;
 if(nodes++)printf(",");uint32_t key=d(p+0x20);printf("{\"key\":%u,\"nodeWords\":",key);words(p,0x68);printf(",\"properties\":[");
 uint64_t arr=q(p+0x38);unsigned n=d(p+0x40);if(n>64||!valid(arr,n*8)){errors++;n=0;}
 for(unsigned i=0;i<n;i++){uint64_t prop=q(arr+i*8);printf("%s{\"ptr\":\"0x%llx\",\"words\":",i?",":"",(unsigned long long)prop);if(valid(prop,0x20))words(prop,0x20);else{errors++;printf("null");}printf("}");}
 printf("],\"additional\":[");arr=q(p+0x48);n=d(p+0x50);if(n>32||!valid(arr,n*16)){errors++;n=0;}
 for(unsigned i=0;i<n;i++){uint64_t prop=q(arr+i*16);printf("%s{\"words\":",i?",":"");if(valid(prop,0x20))words(prop,0x20);else{errors++;printf("null");}printf("}");}
 printf("]}");node(q(p),depth+1);node(q(p+0x10),depth+1);
}
int main(void){uint64_t birth=identity();if(!birth||!maps_match())return 2;uint64_t storage=q(GAME_BASE+0x56adbc8);if(!valid(storage,0x80))return 3;uint64_t head=q(storage+0x10);if(!valid(head,0x20))return 4;printf("{\"pid\":%d,\"birth\":%llu,\"nodes\":[",GAME_PID,(unsigned long long)birth);node(q(head+8),0);printf("],\"readErrors\":%d,\"ok\":%s}\n",errors,errors==0&&identity()==birth?"true":"false");return errors;}
