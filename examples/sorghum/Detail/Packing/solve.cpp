#include "../Overlap/intersect.cpp"
#include <vector>
#include <numeric>
struct Mat {
 V row[3];
 V apply(V p)const{return {row[0].dot(p),row[1].dot(p),row[2].dot(p)};}
};
struct Affine {Mat m;V offset;};
V operator+(V a,V b){return {a.x+b.x,a.y+b.y,a.z+b.z};}
struct Body {
 V v[54],lo,hi;
 void box(){
  lo=hi=v[0];
  for(auto a:v){
   lo={std::min(lo.x,a.x),std::min(lo.y,a.y),std::min(lo.z,a.z)};
   hi={std::max(hi.x,a.x),std::max(hi.y,a.y),std::max(hi.z,a.z)};
  }
 }
 bool collides(const Body& b)const{
  if(lo.x>b.hi.x||lo.y>b.hi.y||lo.z>b.hi.z||
     hi.x<b.lo.x||hi.y<b.lo.y||hi.z<b.lo.z)return false;
  return edges(v,b.v)||edges(b.v,v);
 }
};
struct Link {int j,transform;};
extern "C" void solve(int n,int k,const V* src,const V* knots,const Mat* rotations,
 const Affine* maps,int count,const int* links,int* pose,int* stats){
 std::vector<Body> body(n);
 std::vector<std::vector<Link>> adj(n);
 for(int e=0;e<count;e++,links+=4){
  adj[links[0]].push_back({links[1],links[2]});
  adj[links[1]].push_back({links[0],links[3]});
 }
 auto move=[&](int i,int r){
  pose[i]=r;
  if(r<0)return;
  for(int t=0;t<54;t++)body[i].v[t]=knots[i]+rotations[i*k+r].apply(src[54*i+t]-knots[i]);
  body[i].box();
 };
 auto conflicts=[&](int i,int limit){
  int c=0;
  if(pose[i]<0)return 0;
  for(auto e:adj[i]){
   if(pose[e.j]<0)continue;
   auto& other=body[e.j];
   bool hit;
   if(e.transform<0)hit=body[i].collides(other);
   else{
    Body b;auto& a=maps[e.transform];
    for(int t=0;t<54;t++)b.v[t]=a.offset+a.m.apply(other.v[t]);
    b.box(); hit=body[i].collides(b);
   }
   if(hit && ++c>=limit)break;
  }
  return c;
 };
 std::vector<int> ids(n),degree(n);
 std::iota(ids.begin(),ids.end(),0);
 for(int i:ids)move(i,0);
 auto rank=[&](){
  int sum=0;
  for(int i:ids)sum+=(degree[i]=conflicts(i,1000000));
  std::stable_sort(ids.begin(),ids.end(),[&](int a,int b){return degree[a]>degree[b];});
  return sum/2;
 };
 stats[0]=rank();
 for(int pass=0;pass<4;pass++){
  for(int i:ids){
   int best=pose[i],cost=conflicts(i,1000000);
   for(int r=0;cost && r<k;r++){
    if(r==best)continue;
    move(i,r);int c=conflicts(i,cost);
    if(c<cost){cost=c;best=r;}
   }
   move(i,best);
  }
  stats[1]=rank();
 }
 // Remove a conflicting vertex only if no sampled rotation clears it.
 for(int i:ids){
  if(!conflicts(i,1))continue;
  int r=0;
  for(;r<k;r++){move(i,r);if(!conflicts(i,1))break;}
  if(r==k)move(i,-1);
 }
 // Recover suppressed bodies and prefer smaller bends when neighbours permit.
 std::reverse(ids.begin(),ids.end());
 for(int i:ids){
  int old=pose[i],limit=old<0?k:old;
  for(int r=0;r<limit;r++){
   move(i,r);if(!conflicts(i,1)){old=r;break;}
  }
  move(i,old);
 }
 stats[2]=rank();
}
