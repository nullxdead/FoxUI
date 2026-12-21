#define _GNU_SOURCE
#include <wayland-client.h>
#include <sys/mman.h>
#include <xkbcommon/xkbcommon.h>
#include <unistd.h>
#include <string.h>
#include <locale.h>
#include <wchar.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include "vk.h"
static struct wl_seat *seat;
static struct zwp_virtual_keyboard_manager_v1 *manager;
static void add(void *p,struct wl_registry*r,uint32_t id,const char*n,uint32_t v){
 if(!strcmp(n,"wl_seat")&&!seat)seat=wl_registry_bind(r,id,&wl_seat_interface,1);
 if(!strcmp(n,"zwp_virtual_keyboard_manager_v1"))manager=wl_registry_bind(r,id,&zwp_virtual_keyboard_manager_v1_interface,1);
}
static void removed(void*p,struct wl_registry*r,uint32_t id){}
static const struct wl_registry_listener globals={add,removed};
int main(void){
 setlocale(LC_ALL,"C.UTF-8");
 struct wl_display*d=wl_display_connect(NULL);
 if(!d)return 1;
 wl_registry_add_listener(wl_display_get_registry(d),&globals,NULL);
 if(wl_display_roundtrip(d)<0||!manager||!seat)return 2;
 struct zwp_virtual_keyboard_v1*k=zwp_virtual_keyboard_manager_v1_create_virtual_keyboard(manager,seat);
 struct xkb_context*c=xkb_context_new(0);
 struct xkb_rule_names rules={.layout="us,ru,ua"};
 struct xkb_keymap*m=xkb_keymap_new_from_names(c,&rules,0);
 if(!m)return 3;
 char*map=xkb_keymap_get_as_string(m,1);
 int fd=memfd_create("fox-layout",MFD_CLOEXEC);
 size_t size=strlen(map)+1;
 if(fd<0||write(fd,map,size)!=size)return 4;
 zwp_virtual_keyboard_v1_keymap(k,1,fd,size);
 close(fd);free(map);
 zwp_virtual_keyboard_v1_modifiers(k,0,0,0,0);
 if(wl_display_roundtrip(d)<0)return 5;
 char line[64];
 while(fgets(line,sizeof line,stdin)){
  line[strcspn(line,"\n")]=0;
  int paste=!strcmp(line,"Paste");
  if(paste)strcpy(line,"v");
  wchar_t ch=0;
  int len=mbtowc(&ch,line,sizeof line);
  xkb_keysym_t target=len>0&&line[len]==0?xkb_utf32_to_keysym(ch):xkb_keysym_from_name(line,0);
  if(!target)continue;
  for(int g=0;g<3;g++)for(int level=0;level<2;level++)for(int code=9;code<256;code++){
   const xkb_keysym_t*syms;
   if(xkb_keymap_key_get_syms_by_level(m,code,g,level,&syms)!=1||syms[0]!=target)continue;
   struct timespec now;clock_gettime(CLOCK_MONOTONIC,&now);
   uint32_t t=now.tv_sec*1000+now.tv_nsec/1000000;
   zwp_virtual_keyboard_v1_modifiers(k,paste?4:level,0,0,g);
   zwp_virtual_keyboard_v1_key(k,t,code-8,1);
   zwp_virtual_keyboard_v1_key(k,t,code-8,0);
   zwp_virtual_keyboard_v1_modifiers(k,0,0,0,0);
   if(wl_display_roundtrip(d)<0)return 6;
   goto sent;
  }
 sent:;
 }
 return 0;
}
