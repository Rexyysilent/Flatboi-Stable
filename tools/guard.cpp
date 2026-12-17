#include "uv_coverage.hpp"
#include <iostream>
#include <stdexcept>
#include <utility>
template<typename T,int N> struct Table {
    std::vector<std::array<T,N>> data;
    int rows() const { return static_cast<int>(data.size()); }
    int cols() const { return N; }
    T operator()(int i,int j) const { return data.at(i).at(j); }
};
using UV = Table<double,2>;
using Faces = Table<int,3>;
void probe(const char* label, bool expected, const Faces& f, const UV& uv) {
    auto r=uv_coverage::check(f,uv);
    if (r.passed!=expected) throw std::runtime_error(std::string(label)+" "+r.reason);
    std::cout << "PASS  " << label << "  |  " << (expected?"accepted":"rejected") << "  " << r.reason << '\n';
}
int main() {
    UV square{{{0,0},{4,0},{4,4},{0,4}}};
    Faces mesh{{{0,1,2},{0,2,3}}};
    probe("square",true,mesh,square);
    Faces pair{{{0,1,2},{3,4,5}}};
    probe("disjoint",true,pair,UV{{{0,0},{4,0},{0,4},{5,0},{9,0},{5,4}}});
    probe("nested positive triangles",false,pair,UV{{{0,0},{4,0},{0,4},{1,1},{2,1},{1,2}}});
    probe("crossing positive triangles",false,pair,UV{{{0,0},{4,0},{0,4},{2,1},{6,1},{2,5}}});
    probe("reversed",false,Faces{{{0,2,1}}},square);
    probe("collapsed",false,Faces{{{0,1,1}}},square);
    probe("index out of bounds",false,Faces{{{0,1,4}}},square);
    square.data[3][0]=std::numeric_limits<double>::quiet_NaN();
    probe("nonfinite",false,mesh,square);
}
