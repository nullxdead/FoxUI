#include <wayland-client.h>
#include "ime.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <poll.h>
#include <unistd.h>
static struct wl_seat *seat;
static struct zwp_input_method_manager_v2 *manager;
typedef struct zwp_input_method_v2 IM;
static int pending=-1, active=0;
static uint32_t serial;
static void on(void *p,IM*i){pending=1;}
static void off(void *p,IM*i){pending=0;}
static void text(void *p,IM*i,const char*t,uint32_t a,uint32_t b){}
static void cause(void *p,IM*i,uint32_t a){}
static void type(void *p,IM*i,uint32_t a,uint32_t b){}
static void done(void*p,IM*i){
 serial++;
 if(pending!=-1){active=pending;puts(pending?"show":"hide");fflush(stdout);pending=-1;}
}
static void unavailable(void*p,IM*i){exit(2);}
static const struct zwp_input_method_v2_listener listener={on,off,text,cause,type,done,unavailable};
static void add(void*p,struct wl_registry*r,uint32_t id,const char*n,uint32_t v){
 if(!strcmp(n,"wl_seat")&&!seat)seat=wl_registry_bind(r,id,&wl_seat_interface,1);
 if(!strcmp(n,"zwp_input_method_manager_v2"))manager=wl_registry_bind(r,id,&zwp_input_method_manager_v2_interface,1);
}
static void remove_global(void*p,struct wl_registry*r,uint32_t id){}
static const struct wl_registry_listener globals={add,remove_global};
int main(void){
 struct wl_display*d=wl_display_connect(NULL);
 if(!d)return 1;
 wl_registry_add_listener(wl_display_get_registry(d),&globals,NULL);
 if(wl_display_roundtrip(d)<0||!manager||!seat)return 2;
 IM*i=zwp_input_method_manager_v2_get_input_method(manager,seat);
 zwp_input_method_v2_add_listener(i,&listener,NULL);
 struct pollfd fds[2]={{wl_display_get_fd(d),POLLIN,0},{STDIN_FILENO,POLLIN,0}};
 char line[64];
 setvbuf(stdin,NULL,_IONBF,0);
 for(;;){
  if(wl_display_dispatch_pending(d)<0||wl_display_flush(d)<0)break;
  if(poll(fds,2,-1)<0)break;
  if(fds[0].revents && wl_display_dispatch(d)<0)break;
  if(fds[1].revents){
   if(!fgets(line,sizeof line,stdin))break;
   line[strcspn(line,"\n")]=0;
   if(active && line[0]){
    zwp_input_method_v2_commit_string(i,line);
    zwp_input_method_v2_commit(i,serial);
   }
  }
 }
 return 0;
}
