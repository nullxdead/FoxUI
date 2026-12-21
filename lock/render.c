#include <math.h>
#include <stdlib.h>
#include <wayland-client.h>
#include "cairo.h"
#include "background-image.h"
#include "swaylock.h"

#define M_PI 3.14159265358979323846
const float TYPE_INDICATOR_RANGE = M_PI / 3.0f;
const float TYPE_INDICATOR_BORDER_THICKNESS = M_PI / 128.0f;

void render_frame_background(struct swaylock_surface *surface) {
	struct swaylock_state *state = surface->state;

	int buffer_width = surface->width * surface->scale;
	int buffer_height = surface->height * surface->scale;
	if (buffer_width == 0 || buffer_height == 0) {
		return; // not yet configured
	}

	struct pool_buffer *buffer = get_next_buffer(state->shm,
			surface->buffers, buffer_width, buffer_height);
	if (buffer == NULL) {
		return;
	}

	cairo_t *cairo = buffer->cairo;
	cairo_set_antialias(cairo, CAIRO_ANTIALIAS_BEST);

	cairo_save(cairo);
	cairo_set_operator(cairo, CAIRO_OPERATOR_SOURCE);
	cairo_set_source_u32(cairo, state->args.colors.background);
	cairo_paint(cairo);
	if (surface->image && state->args.mode != BACKGROUND_MODE_SOLID_COLOR) {
		cairo_set_operator(cairo, CAIRO_OPERATOR_OVER);
		render_background_image(cairo, surface->image,
			state->args.mode, buffer_width, buffer_height);
	}
	cairo_restore(cairo);
	cairo_identity_matrix(cairo);

	wl_surface_set_buffer_scale(surface->surface, surface->scale);
	wl_surface_attach(surface->surface, buffer->buffer, 0, 0);
	wl_surface_damage_buffer(surface->surface, 0, 0, INT32_MAX, INT32_MAX);
	wl_surface_commit(surface->surface);
}

#include "fox.h"
#include <time.h>
static void text(cairo_t*c,const char *str,double x,double y,double size){
 cairo_select_font_face(c,"DejaVu Sans",CAIRO_FONT_SLANT_NORMAL,CAIRO_FONT_WEIGHT_NORMAL);
 cairo_set_font_size(c,size);
 cairo_text_extents_t e;
 cairo_text_extents(c,str,&e);
 cairo_move_to(c,x-e.width/2-e.x_bearing,y-e.height/2-e.y_bearing);
 cairo_set_source_rgb(c,1,.98,1);
 cairo_show_text(c,str);
}
void render_frame(struct swaylock_surface*s){
 int w=s->width,h=s->height;
 if(w<100||h<100)return;
 struct pool_buffer *buf=get_next_buffer(s->state->shm,s->indicator_buffers,w,h);
 if(!buf)return;
 cairo_t*c=buf->cairo;
 cairo_identity_matrix(c);
 cairo_set_operator(c,CAIRO_OPERATOR_SOURCE);
 cairo_set_source_rgba(c,.055,.024,.14,.4);
 cairo_paint(c);
 cairo_set_operator(c,CAIRO_OPERATOR_OVER);
 time_t now=time(NULL);
 char clock[32],date[32];
 strftime(clock,sizeof(clock),"%H:%M",localtime(&now));
 strftime(date,sizeof(date),"%d.%m.%Y",localtime(&now));
 double u=unit(w,h),step=u*.85;
 text(c,"FoxOS Pad",w*.5,h*.07,19);
 text(c,clock,w*.5,h*.19,h*.105);
 text(c,date,w*.5,h*.276,22);
 struct swaylock_state *st=s->state;
 const char *msg="Введите пароль Ubuntu";
 char dots[97]={0};
 if(st->auth_state==AUTH_STATE_VALIDATING)msg="Проверка…";
 else if(st->auth_state==AUTH_STATE_INVALID)msg="Неверный пароль";
 else if(st->password.len){
  for(size_t i=0;i<st->password.len && i<32;i++)strcat(dots,"•");
  msg=dots;
 }
 text(c,msg,w*.5,h*.38,23);
 for(int r=0;r<5;r++){
  const char *line=r==4?NULL:rows[st->layout][r];
  int n=line?(int)strlen(line):5;
  double k=r==4?2*u:u;
  for(int i=0;i<n;i++){
   double x=w*.5+(i+.5-n*.5)*k,y=h*.454+(r+.5)*step;
   cairo_set_source_rgb(c,.24,.215,.34);
   if(r==4 && (i==4 || i+1==st->layout))cairo_set_source_rgb(c,.49,.25,.95);
   cairo_set_line_width(c,20);
   cairo_set_line_join(c,CAIRO_LINE_JOIN_ROUND);
   cairo_rectangle(c,x-k*.5+13,y-step*.5+13,k-26,step-26);
   cairo_stroke_preserve(c);cairo_fill(c);
   char key[2]={line?line[i]:0,0};
   text(c,line?key:controls[i],x,y,line?27:18);
  }
 }
 wl_subsurface_set_position(s->subsurface,0,0);
 wl_surface_set_buffer_scale(s->child,1);
 wl_surface_attach(s->child,buf->buffer,0,0);
 wl_surface_damage_buffer(s->child,0,0,INT32_MAX,INT32_MAX);
 wl_surface_commit(s->child);
 wl_surface_commit(s->surface);
}
