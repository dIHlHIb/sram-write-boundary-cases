// dIHlHIb. AI-generated, no human review.
// Unevaluated sum, nearest binary64 with FMA residual. Numerical, no interval claims.
#pragma once
#include <cmath>
#include <cstdio>
#include <string>
namespace wide {
struct Real {
    double a,b;
    Real(double h=0,double l=0):a(h),b(l){}
    static Real sum(double x,double y){
        double t=x+y,u=t-x;
        return {t,(x-(t-u))+(y-u)};
    }
    friend Real operator+(Real x,Real y){
        Real s=sum(x.a,y.a);
        return sum(s.a,s.b+(x.b+y.b));
    }
    friend Real operator-(Real x){return {-x.a,-x.b};}
    friend Real operator-(Real x,Real y){return x+(-y);}
    friend Real operator*(Real x,Real y){
        double z=x.a*y.a;
        return sum(z,std::fma(x.a,y.a,-z)+(x.a*y.b+x.b*y.a));
    }
    friend Real operator/(Real x,Real y){
        double q=x.a/y.a;
        Real r=x-y*q;
        return sum(q,(r.a+r.b)/y.a);
    }
    friend bool operator==(Real x,Real y){return x.a==y.a&&x.b==y.b;}
    friend bool operator<(Real x,Real y){return x.a<y.a||(x.a==y.a&&x.b<y.b);}
    friend bool operator>(Real x,Real y){return y<x;}
    friend bool operator<=(Real x,Real y){return !(y<x);}
    friend bool operator>=(Real x,Real y){return !(x<y);}
    friend Real base(Real x){return x;}
    friend Real sqrt(Real x){
        if(x==0)return x;
        double q=std::sqrt(x.a);
        return sum(q,(std::fma(-q,q,x.a)+x.b)*(.5/q));
    }
    friend Real exp(Real x){
        if(x.a < -740)return 0;
        // ln 2, split into leading and trailing significands.
        Real l(0x1.62e42fefa39efp-1,2.3190468138462995584e-17);
        double n=std::nearbyint(x.a/l.a);
        Real z=(x-l*n)*0x1p-8;
        // Degree 10 for |z| <= 0.001354.
        Real u=1;
        for(int k=10;k>=1;--k)u=1+u*z/k;
        for(int k=0;k<8;k++)u=u*u;
        return {std::ldexp(u.a,int(n)),std::ldexp(u.b,int(n))};
    }
    friend Real log(Real x){
        double l=std::log(x.a);
        Real e=exp(Real(l)),z=(x-e)/e;
        return l+z-z*z*.5;
    }
    friend Real log1p(Real x){
        if(std::abs(x.a)>.001)return log(1+x);
        Real u=0;
        for(int k=11;k>=1;--k)u=x*(Real(1)/k-u);
        return u;
    }
    friend Real pow(Real x,Real y){return exp(y*log(x));}
    friend Real atan(Real x){
        // Only a small constant appears in the two device initializers.
        if(std::abs(x.a)>.25)std::abort();
        Real q=0;
        for(int j=59;j>=1;j-=2)q=Real(1)/j-x*x*q;
        return q*x;
    }
    std::string digits()const{
        Real t=*this;
        if(t==0)return "0";
        if(t<0)return "-"+(-t).digits();
        int power=0;
        while(t>=10){t=t/10;++power;}
        while(t<1){t=t*10;--power;}
        std::string s;
        for(int k=0;k<25;k++){
            int n=int(t.a);if(t<n)--n;
            s+=char('0'+n); if(!k)s+='.';
            t=(t-n)*10;
        }
        return s+"e"+std::to_string(power);
    }
};
}
