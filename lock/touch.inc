#include "fox.h"
static void down(void *data,struct wl_touch *touch,uint32_t serial,uint32_t time,
 struct wl_surface *target,int32_t id,wl_fixed_t sx,wl_fixed_t sy){
 struct swaylock_state *st=((struct swaylock_seat*)data)->state;
 if(!st->eventloop || !st->locked || st->auth_state==AUTH_STATE_VALIDATING)return;
 struct swaylock_surface *s;
 wl_list_for_each(s,&st->surfaces,link){
  if(target!=s->surface && target!=s->child)continue;
  double u=unit(s->width,s->height),h=u*.85;
  if(u<=0)return;
  int r=floor((wl_fixed_to_double(sy)-s->height*.454)/h);
  if(r<0 || r>4)return;
  const char *line=r==4?NULL:rows[st->layout][r];
  int n=line?(int)strlen(line):5;
  double step=r==4?2*u:u;
  int k=floor((wl_fixed_to_double(sx)-s->width*.5)/step+n*.5);
  if(k<0 || k>=n)return;
  if(line){swaylock_handle_key(st,line[k],line[k]);return;}
  if(k<2){st->layout=st->layout==k+1?0:k+1;damage_state(st);return;}
  if(k==2)swaylock_handle_key(st,XKB_KEY_space,' ');
  if(k==3)swaylock_handle_key(st,XKB_KEY_BackSpace,0);
  if(k==4)swaylock_handle_key(st,XKB_KEY_Return,0);
  return;
 }
}
static void up(void*d,struct wl_touch*t,uint32_t a,uint32_t b,int32_t c){}
static void motion(void*d,struct wl_touch*t,uint32_t a,int32_t b,wl_fixed_t x,wl_fixed_t y){}
static void noop(void*d,struct wl_touch*t){}
static const struct wl_touch_listener touches={.down=down,.up=up,.motion=motion,.frame=noop,.cancel=noop};
