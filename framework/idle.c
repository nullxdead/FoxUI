#include <wayland-client.h>
#include "idle.h"
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
static struct wl_seat *seat;
static struct ext_idle_notifier_v1 *notifier;
static void add(void *p,struct wl_registry*r,uint32_t id,const char*n,uint32_t v){
 if(!strcmp(n,"wl_seat")&&!seat)seat=wl_registry_bind(r,id,&wl_seat_interface,1);
 if(!strcmp(n,"ext_idle_notifier_v1"))notifier=wl_registry_bind(r,id,&ext_idle_notifier_v1_interface,1);
}
static void drop(void*p,struct wl_registry*r,uint32_t id){}
static const struct wl_registry_listener globals={add,drop};
static void idle(void*p,struct ext_idle_notification_v1*n){puts("idle");fflush(stdout);}
static void resume(void*p,struct ext_idle_notification_v1*n){}
static const struct ext_idle_notification_v1_listener events={idle,resume};
int main(int argc,char**argv){
 int seconds=argc==2?atoi(argv[1]):0;
 if(seconds<1||seconds>86400)return 1;
 struct wl_display*d=wl_display_connect(NULL);
 if(!d)return 1;
 wl_registry_add_listener(wl_display_get_registry(d),&globals,NULL);
 if(wl_display_roundtrip(d)<0||!seat||!notifier)return 2;
 struct ext_idle_notification_v1*n=ext_idle_notifier_v1_get_idle_notification(notifier,seconds*1000,seat);
 ext_idle_notification_v1_add_listener(n,&events,NULL);
 while(wl_display_dispatch(d)>=0){}
 return 0;
}
