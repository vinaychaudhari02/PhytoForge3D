#include <algorithm>
#include <cmath>
#include <vector>
#include <numeric>
struct V {
 double x,y,z;
 V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
 V cross(V b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
 double dot(V b)const{return x*b.x+y*b.y+z*b.z;}
};
struct Box{
 V l={1e6,1e6,1e6},h={-1e6,-1e6,-1e6};
 void add(V a){
  l={std::min(l.x,a.x),std::min(l.y,a.y),std::min(l.z,a.z)};
  h={std::max(h.x,a.x),std::max(h.y,a.y),std::max(h.z,a.z)};
 }
 bool match(const Box& b)const{
  return l.x<=b.h.x && l.y<=b.h.y && l.z<=b.h.z && h.x>=b.l.x && h.y>=b.l.y && h.z>=b.l.z;
 }
};
bool segment(V p,V q,V a,V b,V c){
 V d=q-p,e=b-a,f=c-a,h=d.cross(f);
 double det=e.dot(h);
 if(std::abs(det)<1e-14)return false;
 V s=p-a;
 double u=s.dot(h)/det;
 if(u<0||u>1)return false;
 V k=s.cross(e);
 double v=d.dot(k)/det;
 if(v<0||u+v>1)return false;
 double t=f.dot(k)/det;
 return t>1e-8 && t<1-1e-8;
}
struct Blade{
 const V* v;int n,w;
 Box box,strip[22];
 Blade(const V* a,int width):v(a),n(width==7?22:12),w(width){
  for(int j=0;j<n;j++){
   for(int k=0;k<2*w;k++)strip[j].add(v[j*w+k]);
   box.add(strip[j].l);box.add(strip[j].h);
  }
 }
 bool hit(const Blade& b)const{
  if(!box.match(b.box))return false;
  for(int i=0;i<n;i++)if(strip[i].match(b.box))
   for(int j=0;j<b.n;j++)if(strip[i].match(b.strip[j]))
    for(int x=0;x<w-1;x++){
     auto p=v+i*w+x;V a[]={p[0],p[1],p[w+1],p[w]};Box aa;
     for(V z:a)aa.add(z);
     if(!aa.match(b.strip[j]))continue;
     for(int y=0;y<b.w-1;y++){
      auto q=b.v+j*b.w+y;V d[]={q[0],q[1],q[b.w+1],q[b.w]};Box dd;
      for(V z:d)dd.add(z);
      if(!aa.match(dd))continue;
      for(int u=0;u<5;u++){
       int first=u==4?0:u,second=u==4?2:(u+1)%4;
       for(int r=1;r<=2;r++)
        if(segment(a[first],a[second],d[0],d[r],d[r+1])||segment(d[first],d[second],a[0],a[r],a[r+1]))return true;
      }
     }
    }
  return false;
 }
};
extern "C" int leaves(const V* v,const int* widths,int n,int* out,int capacity){
 std::vector<Blade> all;all.reserve(n);
 std::vector<int> order(n);std::iota(order.begin(),order.end(),0);
 for(int i=0;i<n;i++){all.emplace_back(v,widths[i]);v+=widths[i]==7?161:65;}
 std::sort(order.begin(),order.end(),[&](int a,int b){return all[a].box.l.x<all[b].box.l.x;});
 int count=0;
 for(int i=0;i<n;i++){
  int a=order[i];
  for(int j=i+1;j<n;j++){
   int b=order[j];
   if(all[a].box.h.x<all[b].box.l.x)break;
   if(all[a].hit(all[b])){
    if(count>=capacity)return -1;
    out[count*2]=std::min(a,b);out[count*2+1]=std::max(a,b);count++;
   }
  }
 }
 return count;
}
