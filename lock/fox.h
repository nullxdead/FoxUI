#pragma once
#include <string.h>
#include <math.h>
static const char *const rows[][4]={
 {"1234567890","qwertyuiop","asdfghjkl","zxcvbnm"},
 {"!@#$%^&*()","QWERTYUIOP","ASDFGHJKL","ZXCVBNM"},
 {"-_=+[]{}<>","\\|;:'\",./?","`~!@#$%^&","*()_+-="}
};
static const char *const controls[]={"Aa","#+=","Пробел","Стереть","Войти"};
static inline double unit(double w,double h){return fmin(116,fmin((w-24)/10,h/8.5));}
