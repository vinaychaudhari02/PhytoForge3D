#include "../Wind/leaf.cpp"
#include <array>
#include <map>
#include <set>
using namespace std;
V operator+(V a,V b){return {a.x+b.x,a.y+b.y,a.z+b.z};}
V operator*(V a,double b){return {a.x*b,a.y*b,a.z*b};}
V unit(V a){return a*(1/sqrt(max(1.e-20,a.dot(a))));}
// Apply gradually increasing flexion. Transport each section and its rib
// by an orthogonal rotation, preserving midline steps and cross sections.
void warp(const V* v,V* dest,int width,double pitch,double yaw,const V* rib=nullptr,V* out=nullptr){
 int n=width==7?22:12,h=width/2;
 V lateral=unit(v[width-1]-v[0]),up={0,0,1};
 V axis=lateral*pitch+up*yaw;
 double angle=sqrt(axis.dot(axis));axis=unit(axis);
 V center=v[h];
 for(int j=0;j<=n;j++){
   const V* row=v+j*width;
   double t=double(j)/n,a=angle*(1-exp(-4*t));
   double c=cos(a),s=sin(a);
   auto rot=[&](V q){return q*c+axis.cross(q)*s+axis*((1-c)*axis.dot(q));};
   if(j)center=center+rot(row[h]-row[h-width]);
   for(int k=0;k<width;k++)dest[j*width+k]=j?center+rot(row[k]-row[h]):row[k];
   if(rib)for(int k=3*j;k<3*j+3;k++)out[k]=j?center+rot(rib[k]-row[h]):rib[k];
 }
}
extern "C" void deform(const V* v,V* to,int w,const double* a,const V* rib,V* ro){
 int size=w==7?161:65;
 for(int i=0;i<11;i++)warp(v+i*size,to+i*size,w,a[2*i],a[2*i+1],rib?rib+i*69:nullptr,ro?ro+i*69:nullptr);
}
using Cell=pair<int,int>;
struct Grid{
 map<Cell,set<int>> grid;
 template<class F> void each(const Box& b,F f){
  for(int x=floor(b.l.x*3);x<=floor(b.h.x*3);x++)
   for(int y=floor(b.l.y*3);y<=floor(b.h.y*3);y++)f(grid[{x,y}]);
 }
 void add(int i,const Box& b){each(b,[&](auto& cell){cell.insert(i);});}
 void remove(int i,const Box& b){each(b,[&](auto& cell){cell.erase(i);});}
};
extern "C" int relax(const V* src,const int* widths,int n,double* angles,int gust,int passes){
 vector<V> temp(161);
 vector<array<V,161>> coords(n);
 vector<const V*> original;
 vector<Blade> B;B.reserve(n);
 Grid grid;
 int offset=0;
 for(int i=0;i<n;i++){
   original.push_back(src+offset);offset+=widths[i]==7?161:65;
   warp(original[i],coords[i].data(),widths[i],angles[2*i],angles[2*i+1]);
   B.emplace_back(coords[i].data(),widths[i]);grid.add(i,B[i].box);
 }
 vector<int> seen(n,-1),neighbors;int stamp=0;
 auto cost=[&](int i,const Blade& b,int limit){
   int c=0;stamp++;
   grid.each(b.box,[&](auto& cell){
     if(c>=limit)return;
     for(int j:cell)if(j!=i&&seen[j]!=stamp){
       seen[j]=stamp;
       if(b.hit(B[j])){c++;if(c>=limit)break;}
     }
   });
   return c;
 };
 vector<int> ids(n),d(n);
 iota(ids.begin(),ids.end(),0);
 for(int pass=0;pass<passes;pass++){
   for(int i:ids)d[i]=cost(i,B[i],10000);
   stable_sort(ids.begin(),ids.end(),[&](int i,int j){return d[i]>d[j];});
   for(int i:ids){
    if(!d[i])continue;
    int best=cost(i,B[i],10000);
    if(!best)continue;
    double p=angles[2*i],y=angles[2*i+1],bp=p,by=y;
    int layers=gust?3:5;
    for(int r=1;r<=layers&&best;r++){
     double delta=(gust?1.9:5.)*r*M_PI/180;
     int count=8+2*(r-1);
     for(int k=0;k<count&&best;k++){
       double theta=k*2*M_PI/count+pass*.37;
       double x=p+delta*cos(theta),z=y+delta*sin(theta);
       if(hypot(x,z)>(gust?.102:.445))continue;
       warp(original[i],temp.data(),widths[i],x,z);
       Blade trial(temp.data(),widths[i]);
       int c=cost(i,trial,best);
       if(c<best){best=c;bp=x;by=z;}
     }
    }
    if(bp!=p||by!=y){
     angles[2*i]=bp;angles[2*i+1]=by;
     grid.remove(i,B[i].box);
     warp(original[i],coords[i].data(),widths[i],bp,by);
     B[i]=Blade(coords[i].data(),widths[i]);grid.add(i,B[i].box);
    }
   }
 }
 int total=0;for(int i:ids)total+=cost(i,B[i],10000);
 return total/2;
}
