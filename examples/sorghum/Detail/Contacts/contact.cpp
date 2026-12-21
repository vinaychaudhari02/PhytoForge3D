#include "../Overlap/intersect.cpp"
// Clip each support triangle by all kernel half-spaces. All lengths in mm.
bool triangle(const V *v, const Plane* planes){
 V a[52],b[52];
 std::copy(v,v+3,a);
 int n=3;
 for(int k=0;k<47;k++){
  const Plane& p=planes[k];
  int m=0;
  V x=a[n-1];double dx=p.n.dot(x)-p.b;
  for(int j=0;j<n;j++){
   V y=a[j];double dy=p.n.dot(y)-p.b;
   if((dx<0)!=(dy<0)){
    V d=x-y;double t=dx/(dx-dy);
    b[m++]=x-V{d.x*t,d.y*t,d.z*t};
   }
   if(dy<0)b[m++]=y;
   x=y;dx=dy;
  }
  if(!m)return false;
  n=m;std::copy(b,b+n,a);
 }
 return true;
}
#include <vector>
extern "C" void touch(const V *grains,const V *surface,const long long* pairs,int count,int ntri,unsigned char *out){
 std::vector<Plane> planes;planes.reserve(47);
 int last=-1;
 for(int t=0;t<count;t++){
  int i=pairs[t*2],j=pairs[t*2+1];
  if(i!=last){
   planes.clear();const V* b=grains+i*54;
   for(int f=-2;f<45;f++){
    int q=f==-2?0:f==-1?45:f;
    planes.emplace_back(b[q],b[q%9==8?q-8:q+1],b[f<0?q+4:q+9],b[f==-1?0:45+(q+4)%9]);
   }
   last=i;
  }
  out[t]=0;
  for(int k=0;k<ntri;k++){
   if(triangle(surface+3*(j*ntri+k),planes.data())){out[t]=1;break;}
  }
 }
}
