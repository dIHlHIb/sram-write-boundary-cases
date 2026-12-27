// dIHlHIb | AI-generated, no human review. MIT.
// Adapter only. The three external headers are not distributed.
// Included inside namespace cell, after the scalar and terminal definitions.
#pragma once
template<class T,class U> T smoT(T sum,T root,T x,int direction,U delta){
    // Rationalize sqrt(x*x+d) +/- x when the two summands oppose.
    T z=direction==1?x:-x;
    return base(z)<0? T(delta)/(root-z):sum;
}
template<class T> T spA(T a,T){return a;}
#define I(a) T(K_t(a))
#define VALT(a,b) (a)
#define VLN1P(x,plus) log1p(x)
#define CEXP(x) exp(x)
#define CSQRT(x) sqrt(x)
#define CATAN(x) atan(x)
#define CLN(x) log(x)
#define CPOW(x,y) pow(x,y)
#include "b4n.h"
#include "b4p.h"
#undef I
#undef VALT
#undef VLN1P
#undef CEXP
#undef CSQRT
#undef CATAN
#undef CLN
#undef CPOW
struct Choice {
    const va_guard_info* info;
    template<class T> int guard(int i,T a)const{
        return (info[i].strict? base(a)>0:base(a)>=0)?1:2;
    }
    template<class T> int guardeq(int,T a)const{return base(a)==0?1:2;}
    template<class R,class T> int guardrec(int,T a,R num,R bound,T& ratio)const{
        if(base(a)*bound<=num){ratio=T(bound);return 1;}
        ratio=T(num)/a;return 2;
    }
    template<class T> T phi(int,int mask,T a,T b)const{return mask==1?a:b;}
    template<class T> T vmin(int,T a,T b)const{return base(a)<base(b)?a:b;}
    template<class T> T vmax(int,T a,T b)const{return base(a)>base(b)?a:b;}
    template<class T> T vabs(int,T a)const{return base(a)<0?-a:a;}
};

template<class R> struct DeviceModel {
    R n[b4n_NK],p[b4p_NK];
    int ns[b4n_NS]{},ps[b4p_NS]{};
    DeviceModel(){
        if(b4n_init({},n,ns)||b4p_init({},p,ps))throw std::runtime_error("device init");
    }
    template<class T> Terminals<T> device(bool pm,T ds,T gs,T bs)const{
        T u[3]={ds,gs,bs}; Terminals<T> z;
        Choice cx{pm?b4p_guards:b4n_guards};
        if(pm)b4p_eval(p,ps,u,z.i,z.q,cx);
        else b4n_eval(n,ns,u,z.i,z.q,cx);
        return z;
    }
};
