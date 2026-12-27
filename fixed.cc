// dIHlHIb. AI-generated, no human review.
// Ordinary fixed-step integration directly in charge. SI except time inputs.
#include "cell.hpp"
#include <chrono>
using namespace cell;
using J=Jet<double>;
using B=Nodes<J>;
struct Pair {double x,y;};
Pair solve(J f,J g) {
    double det=f.x*g.y-g.x*f.y;
    return {(f.y*g.v-f.v*g.y)/det,(g.x*f.v-f.x*g.v)/det};
}
struct Result {Pair start,end;int steps;double maxlast;};
Result fixed(Cell<double>&c,double v,double w,double width,int fs,bool gear){
    Pair u{0,v};B z,old,older;
    int count=0;double last=0;
    // Newton iteration for DC or an implicit charge step. Each row
    // contains its own derivatives with respect to the two voltages.
    auto at=[&](Drives<double> s,double h,bool multi){
        for(int j=0;j<15;j++){
            z=c.diff(u.x,u.y,s);
            auto row=[&](int k)->J{
                if(h==0)return z.i[k];
                // BDF2 uses two earlier charges. Otherwise the current
                // integral is the trapezoidal average times h.
                if(multi)return z.q[k]*1.5-2*old.q[k].v+.5*older.q[k].v+h*z.i[k];
                return z.q[k]-old.q[k].v+(.5*h)*(z.i[k]+old.i[k].v);
            };
            Pair d=solve(row(0),row(1));
            double norm=std::max(fabs(d.x),fabs(d.y));
            if(norm<2e-14){last=std::max(last,norm);return;}
            u.x+=d.x;u.y+=d.y;
        }
        throw std::runtime_error("unconverged");
    };
    at({v,v,0,v},0,false);Pair start=u;
    double t[]={0,20,30,40,50,70,80,80+width,90+width,170};
    double wl[]={v,v,0,0,0,0,w,w,0,0},bl[]={0,0,0,0,v,v,v,v,v,v};
    for(int k=1;k<10;k++){
        double span=t[k]-t[k-1];
        int n=std::ceil(span*1000/fs-1e-10);
        double h=span*1e-12/n;
        for(int j=1;j<=n;j++){
            auto mix=[&](double*a){return (j==n)?a[k]:a[k-1]+(a[k]-a[k-1])*(double(j)/n);};
            double b=mix(bl);
            if(j>1)older=old;
            old=z;
            at({v,mix(wl),b,v-b},h,gear&&j>1);
            ++count;
        }
    }
    return {start,u,count,last};
}
int main(int argc,char**argv){
    if (argc!=7 || atoi(argv[6])==0) {
        fprintf(stderr,"Usage fixed supply_V plateau_ps load_F count wl_V signed_fs\n");
        return 2;
    }
    Cell<double> c(atof(argv[3]),atoi(argv[4]));
    int fs=atoi(argv[6]);
    auto z=fixed(c,atof(argv[1]),atof(argv[5]),atof(argv[2]),abs(fs),fs<0);
    printf("%.17g %.17g %.17g %.17g %d %.6g\n",z.start.x,z.start.y,z.end.x,z.end.y,z.steps,z.maxlast);
}
