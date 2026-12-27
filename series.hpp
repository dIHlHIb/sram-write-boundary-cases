// dIHlHIb. AI-generated, no human review.
#pragma once
namespace wide {
// Taylor coefficients, truncated at the requested active order.
// Integrate X'(t) = -I(t) in the two components of stored charge.
constexpr int Max=6;
inline int degree=1;
struct Poly {
    Real a[Max+1];
    Poly(Real u=0){a[0]=u;}
    friend Real base(const Poly& z){return z.a[0];}
    friend Poly operator+(const Poly&x,const Poly&y){
        Poly z;for(int k=0;k<=degree;k++)z.a[k]=x.a[k]+y.a[k];return z;
    }
    friend Poly operator-(const Poly&x,const Poly&y){
        Poly z;for(int k=0;k<=degree;k++)z.a[k]=x.a[k]-y.a[k];return z;
    }
    friend Poly operator-(const Poly&x){return Poly()-x;}
    friend Poly operator*(const Poly&x,const Poly&y){
        Poly z;
        for(int k=0;k<=degree;k++)for(int j=0;j<=k;j++)
            z.a[k]=z.a[k]+x.a[j]*y.a[k-j];
        return z;
    }
    friend Poly operator/(const Poly&x,const Poly&y){
        Poly z;
        for(int k=0;k<=degree;k++){
            Real r=x.a[k];
            for(int j=1;j<=k;j++)r=r-y.a[j]*z.a[k-j];
            z.a[k]=r/y.a[0];
        }
        return z;
    }
    friend Poly sqrt(const Poly&x){
        Poly z=sqrt(x.a[0]);
        for(int k=1;k<=degree;k++){
            Real r=x.a[k];
            for(int j=1;j<k;j++)r=r-z.a[j]*z.a[k-j];
            z.a[k]=r/(2*z.a[0]);
        }
        return z;
    }
    friend Poly exp(const Poly&x){
        Poly z=exp(x.a[0]);
        for(int k=1;k<=degree;k++){
            Real r=0;
            for(int j=1;j<=k;j++)r=r+j*x.a[j]*z.a[k-j];
            z.a[k]=r/k;
        }
        return z;
    }
    friend Poly log(const Poly&x){
        Poly z=log(x.a[0]);
        for(int k=1;k<=degree;k++){
            Real r=k*x.a[k];
            for(int j=1;j<k;j++)r=r-j*z.a[j]*x.a[k-j];
            z.a[k]=r/(k*x.a[0]);
        }
        return z;
    }
    friend Poly log1p(const Poly&x){
        return log(Poly(1)+x);
    }
    Real end()const{
        Real s=0;
        for(int k=degree;k>=0;--k)s=s+a[k];
        return s;
    }
};
}
