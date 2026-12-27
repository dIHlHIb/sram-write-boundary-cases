// dIHlHIb | AI-generated, no human review.
// Circuit equations for the two exported storage nodes. All ports in SI.
// Device values come only from the supplied frozen terminal exports.
#pragma once
#include <cmath>
#include <cstdlib>
#include <cstdio>
#include <array>
#include <algorithm>
#include <cassert>
#include <utility>
#include <stdexcept>
#include <cstring>
namespace cell {
using std::sqrt; using std::exp; using std::log; using std::log1p;
using std::atan; using std::pow;
// Scalar or first-order jet. The three directions are Q, QB and drive time.
template<class R> struct Jet {
    R v, x, y, t;
    Jet(R a=0,R b=0,R c=0,R d=0):v(a),x(b),y(c),t(d){}
    friend Jet operator+(Jet a,Jet b){return {a.v+b.v,a.x+b.x,a.y+b.y,a.t+b.t};}
    friend Jet operator-(Jet a){return {-a.v,-a.x,-a.y,-a.t};}
    friend Jet operator-(Jet a,Jet b){return a+(-b);}
    friend Jet operator*(Jet a,Jet b){
        return {a.v*b.v,a.x*b.v+a.v*b.x,a.y*b.v+a.v*b.y,a.t*b.v+a.v*b.t};
    }
    friend Jet operator/(Jet a,Jet b){
        R c=a.v/b.v;
        return {c,(a.x-c*b.x)/b.v,(a.y-c*b.y)/b.v,(a.t-c*b.t)/b.v};
    }
    friend Jet sqrt(Jet a){R b=sqrt(a.v);return a.chain(b,R(.5)/b);}
    friend Jet log(Jet a){return a.chain(log(a.v),R(1)/a.v);}
    friend Jet log1p(Jet a){return a.chain(log1p(a.v),R(1)/(R(1)+a.v));}
    friend Jet exp(Jet a){R b=exp(a.v);return a.chain(b,b);}
    Jet chain(R z,R m)const{return {z,m*x,m*y,m*t};}
    friend R base(Jet a){return a.v;}
};
inline double base(double x){return x;}

// Terminal ordering is drain, gate and body. The source follows by conservation.
template<class T> struct Terminals {T i[3], q[3];};
template<class T> struct Nodes {
    T i[2],q[2];
};
template<class T> struct Drives {T vdd,wl,bl,blb;};

// To evaluate a different model, supply a header with the DeviceModel<R>
// interface in MODEL.md. Only the default adapter uses the frozen exports.
#ifdef SRAM_DEVICE_HEADER
#include SRAM_DEVICE_HEADER
#else
#include "terminals.hpp"
#endif

template<class R> struct Cell {
    DeviceModel<R> devices;
    R load;
    int access;
    Cell(R cap=2e-16, int m=1) : load(cap), access(m) {}

    // x = Q, y = QB. Biases are relative to each transistor's source.
    template<class T> Nodes<T> balance(T x, T y, Drives<T> d) const {
        const T zero = R(0);
        const T v = d.vdd;
        auto nx = devices.device(false, x, y, zero);
        auto px = devices.device(true, x-v, y-v, zero);
        auto ny = devices.device(false, y, x, zero);
        auto py = devices.device(true, y-v, x-v, zero);
        auto ax = devices.device(false, d.bl-x, d.wl-x, -x);
        auto ay = devices.device(false, d.blb-y, d.wl-y, -y);

        // Sum either currents or charges. Each node drives the opposite
        // gates. Access source current or charge is minus (drain+gate+body).
        auto sum = [&](const T* low, const T* high, const T* opposite_low,
                       const T* opposite_high, const T* pass) {
            T drains = low[0] + high[0];
            T gates = opposite_low[1] + opposite_high[1];
            T source = -(pass[0] + pass[1] + pass[2]);
            return drains + gates + R(access)*source;
        };
        Nodes<T> b;
        b.i[0] = sum(nx.i, px.i, ny.i, py.i, ax.i);
        b.i[1] = sum(ny.i, py.i, nx.i, px.i, ay.i);
        b.q[0] = sum(nx.q, px.q, ny.q, py.q, ax.q) + load*x;
        b.q[1] = sum(ny.q, py.q, nx.q, px.q, ay.q) + load*y;
        return b;
    }

    // Seed two state directions and one independent input-slope direction.
    Nodes<Jet<R>> diff(R x, R y, Drives<R> s, Drives<R> speed={}) const {
        using J = Jet<R>;
        auto lift = [](R val, R dot) { return J(val, 0, 0, dot); };
        return balance(J(x,1), J(y,0,1),
                       {lift(s.vdd,speed.vdd), lift(s.wl,speed.wl),
                        lift(s.bl,speed.bl), lift(s.blb,speed.blb)});
    }

    std::array<R,2> residual(R x, R y, R dx, R dy, Drives<R> s, Drives<R> speed) const {
        auto r = diff(x,y,s,speed);
        auto row = [&](int k) {
            auto c = r.q[k];
            return r.i[k].v + c.x*dx + c.y*dy + c.t;
        };
        return {row(0), row(1)};
    }
};
} // namespace cell
