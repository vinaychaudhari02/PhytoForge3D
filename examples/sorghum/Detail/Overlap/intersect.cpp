// Convex six-ring kernel solids. Coordinates are in millimetres.
#include <cmath>
#include <algorithm>
struct V {
 double x,y,z;
 V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
 V cross(V b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
 double dot(V b)const{return x*b.x+y*b.y+z*b.z;}
};
struct Plane {
 V n;
 double b;
 Plane(V a,V c,V d,V inside){
  n=(c-a).cross(d-a);
  if(n.dot(inside-a)>0)n=(d-a).cross(c-a);
  b=n.dot(a)-1e-7*std::sqrt(n.dot(n));
 }
};
bool edges(const V *a,const V *b){
 // Clip all 99 line segments of a against 47 half spaces of b.
 double ds[47][54];
 int k=0;
 for(int face=-2;face<45;face++){
  int i=face==-2?0:face==-1?45:face;
  int j=i%9==8?i-8:i+1;
  Plane p(b[i],b[j],b[face<0?i+4:i+9],b[face==-1?0:45+(i+4)%9]);
  double lo=1e30,hi=-1e30;
  for(int t=0;t<54;t++){
   double d=p.n.dot(a[t])-p.b;
   ds[k][t]=d;
   lo=std::min(lo,d);hi=std::max(hi,d);
  }
  if(lo>=0)return false;
  if(hi>0)k++;
 }
 for(int e=0;e<99;e++){
  int i=e<54?e:e-54;
  int j=e<54?(i%9==8?i-8:i+1):i+9;
  double lo=0,hi=1;
  for(int l=0;l<k;l++){
   double u=ds[l][i],v=ds[l][j];
   if(u>=0 && v>=0){hi=-1;break;}
   if(u>=0)lo=std::max(lo,u/(u-v));
   if(v>=0)hi=std::min(hi,u/(u-v));
   if(lo>=hi)break;
  }
  if(lo<hi)return true;
 }
 return false;
}
extern "C" void check(const V *vertices,const long long *pairs,int count,unsigned char *out){
 for(int i=0;i<count;i++){
  auto a=vertices+54*pairs[2*i],b=vertices+54*pairs[2*i+1];
  out[i]=edges(a,b)||edges(b,a);
 }
}
