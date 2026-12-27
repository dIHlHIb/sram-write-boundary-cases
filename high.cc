// dIHlHIb. AI-generated, no human review.
// Two numerical integrations. Inputs use binary64 IR knots promoted before differencing.
#include "wide.hpp"
#include "cell.hpp"
#include "series.hpp"
#include <chrono>
using namespace wide;
using namespace cell;

// V is a pair of numbers in storage-node order. Solve applies the
// inverse 2 by 2 Jacobian to a right side without factoring twice.
using R=Real;
using S=Drives<R>;
using J=Jet<R>;
struct V {
    R x,y;
    V operator+(V b)const{return {x+b.x,y+b.y};}
    V operator-(V b)const{return {x-b.x,y-b.y};}
    V operator*(R k)const{return {k*x,k*y};}
    double norm()const{return std::max(std::abs(x.a),std::abs(y.a));}
};
V solve(J a,J b,V f) {
    R det=a.x*b.y-b.x*a.y;
    return {(b.y*f.x-a.y*f.y)/det,(a.x*f.y-b.x*f.x)/det};
}
static R supply=1;
struct Drive {
    S left,delta;
    S operator()(R u)const{
        return {supply,left.wl+u*delta.wl,left.bl+u*delta.bl,left.blb+u*delta.blb};
    }
};
// A full step returns predicted voltages and endpoint charge. Inside
// the Runge-Kutta stages the same fields represent their increments.
struct Step { V end, stored; };

struct Trace {
    Cell<R> cell;
    int steps=0,bisects=0;
    double tol,peak=0;
    bool use_taylor;

    // Start Newton on the desired DC branch near (ground, supply).
    V dc(){
        V x{0,supply};
        for(int it=0;it<10;++it){
            auto z=cell.diff(x.x,x.y,{supply,supply,0,supply});
            V d=solve(z.i[0],z.i[1],{z.i[0].v,z.i[1].v});
            if(d.norm()<1e-27)return x;
            x=x-d;
        }
        throw std::runtime_error("DC");
    }

    Step taylor(V x,R h,Drive s){
        auto z=cell.diff(x.x,x.y,s.left);
        V stored{z.q[0].v,z.q[1].v};
        Poly a(x.x),b(x.y);
        Drives<Poly> d{supply,s.left.wl,s.left.bl,s.left.blb};
        d.wl.a[1]=s.delta.wl;
        d.bl.a[1]=s.delta.bl;
        d.blb.a[1]=s.delta.blb;
        // Series in fraction of this step. Charge coefficient k is linear
        // in as-yet unknown voltage coefficient k with matrix dQ/dV.
        for(int k=1;k<=Max;++k){
            degree=k;
            auto f=cell.balance(a,b,d);
            V want=V{f.i[0].a[k-1],f.i[1].a[k-1]}*(-h/k);
            // The kth voltage coefficients are still zero in f.
            V missing=want-V{f.q[0].a[k],f.q[1].a[k]};
            V dv=solve(z.q[0],z.q[1],missing);
            a.a[k]=dv.x;b.a[k]=dv.y;
            stored=stored+want;
        }
        return {{a.end(),b.end()},stored};
    }

    Step runge(V x,R h,Drive s){
        // Classical fourth order Runge-Kutta on node voltages,
        // with charge integrated in parallel for a local consistency test.
        V q0;
        auto stage=[&](V y,R u){
            auto z=cell.diff(y.x,y.y,s(u),s.delta);
            if(u==0)q0={z.q[0].v,z.q[1].v};
            V dq{-h*z.i[0].v,-h*z.i[1].v};
            // Subtract the drive contribution to charge before solving.
            V dz=solve(z.q[0],z.q[1],dq-V{z.q[0].t,z.q[1].t});
            return Step{dz,dq};
        };
        auto a=stage(x,0);
        auto b=stage(x+a.end*.5,.5);
        auto c=stage(x+b.end*.5,.5);
        auto d=stage(x+c.end,1);
        auto combine=[](V l,V m,V n,V r){return (l+(m+n)*2+r)*(R(1)/6);};
        return {x+combine(a.end,b.end,c.end,d.end),
                q0+combine(a.stored,b.stored,c.stored,d.stored)};
    }

    V advance(V x,R h,S a,S b,int depth=0){
        Drive s{a,{0,b.wl-a.wl,b.bl-a.bl,b.blb-a.blb}};
        Step y=use_taylor?taylor(x,h,s):runge(x,h,s);
        // At guard changes either expansion can lose accuracy.
        // Compare endpoint charges with integrated currents in voltage units.
        for(int j=0;j<5;j++){
            auto z=cell.diff(y.end.x,y.end.y,b);
            V diff=V{z.q[0].v,z.q[1].v}-y.stored;
            V corr=solve(z.q[0],z.q[1],diff);
            double err=corr.norm();
            if(j==0 && !(err<=tol) && depth<25){
                bisects++;
                auto m=s(.5);
                V v=advance(x,h*.5,a,m,depth+1);
                return advance(v,h*.5,m,b,depth+1);
            }
            if(j==0)peak=std::max(peak,err);
            if(err<1e-26){steps++;return y.end;}
            y.end=y.end-corr;
        }
        throw std::runtime_error("charge correction");
    }

    // Use separate grids on every straight portion of the input.
    void run(double w,int fs,double fall=9e-11,double off=1e-10){
        R t[]={0,2e-11,3e-11,4e-11,5e-11,7e-11,8e-11,fall,off,1.7e-10};
        R wl[]={supply,supply,0,0,0,0,w,w,0,0},bl[]={0,0,0,0,supply,supply,supply,supply,supply,supply};
        V x=dc();
        auto start=std::chrono::steady_clock::now();
        for(int k=0;k<10;k++){
            if(k>0){
                R span=t[k]-t[k-1];
                int n=int(std::ceil(span.a*1e15/fs-1e-10));
                assert(n>0 && span.a/n<=fs*1e-15+1e-22);
                auto drive=[&](int j){
                    auto at=[&](R* values){return values[k-1]+(values[k]-values[k-1])*(R(j)/n);};
                    R bit=at(bl);return S{supply,at(wl),bit,supply-bit};
                };
                for(int j=1;j<=n;j++)x=advance(x,span/n,drive(j-1),drive(j));
            }
            double wall=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
            printf("%.9g,%s,%d,%.4g,%.10g,%s,%s,%d,%d,%.6g,%.6g\n",w,use_taylor?"Taylor6":"RK4",fs,tol,
                   t[k].a*1e12,x.x.digits().c_str(),x.y.digits().c_str(),steps,bisects,peak,wall);
            fflush(stdout);
        }
    }
};
int main(int ac,char**av){
    if ((ac!=5 && ac!=10) || atoi(av[3])<=0 || atof(av[4])<=0 ||
        (strcmp(av[2],"T") && strcmp(av[2],"R"))) {
        fprintf(stderr,"Usage high wl_V T|R max_fs tolerance_V [supply_V load_F count fall_s off_s]\n");
        return 2;
    }
    Trace z;z.use_taylor=av[2][0]=='T';z.tol=atof(av[4]);
    if(ac==10){
        supply=atof(av[5]);z.cell.load=atof(av[6]);z.cell.access=atoi(av[7]);
        z.run(atof(av[1]),atoi(av[3]),atof(av[8]),atof(av[9]));
    }else z.run(atof(av[1]),atoi(av[3]));
}
