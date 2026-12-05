// AWG-BC7 v1 experimental CPU block encoder. Third-party bc7enc/decomp:
// Copyright Richard Geldreich Jr, MIT. Not a patented novel codec.
#include "bc7enc.h"
#include "bc7decomp.h"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <numeric>
#include <stdexcept>
#include <string>
#include <vector>
using Clock=std::chrono::steady_clock;
struct Wave {float c[4][3][4]={};float fraction=0;};
struct Counts {uint64_t blocks=0,calls=0,changed=0;};
static uint8_t u8(float x){return uint8_t(std::max(0,std::min(255,int(std::lround(x)))));}
static float soft(float x,float t){return std::copysign(std::max(std::fabs(x)-t,0.0f),x);}
static std::vector<uint8_t> read_binary(const std::string&f,size_t n){
  std::ifstream in(f,std::ios::binary|std::ios::ate);
  if(!in||size_t(in.tellg())!=n)throw std::runtime_error("RGB byte count mismatch");
  std::vector<uint8_t> b(n);in.seekg(0);
  if(!in.read(reinterpret_cast<char*>(b.data()),std::streamsize(n)))throw std::runtime_error("RGB read error");
  return b;
}
static void write_binary(const std::string&f,const std::vector<uint8_t>&b){
  std::ofstream out(f,std::ios::binary);
  if(!out||!out.write(reinterpret_cast<const char*>(b.data()),std::streamsize(b.size())))
     throw std::runtime_error("Cannot write "+f);
}
static void original_block(const std::vector<uint8_t>&rgb,int w,int bx,int by,color_rgba*out){
  for(int y=0;y<4;y++)for(int x=0;x<4;x++){
    size_t i=(size_t(by*4+y)*w+bx*4+x)*3;
    for(int c=0;c<3;c++)out[y*4+x].m_c[c]=rgb[i+c];
    out[y*4+x].m_c[3]=255;
  }
}
static Wave wavelet(const color_rgba*o){
  Wave w;double fine=0,mid=0,dc=0;
  for(int y=0;y<2;y++)for(int x=0;x<2;x++)for(int c=0;c<3;c++){
    int j=2*y+x,p=8*y+2*x;
    float a=o[p].m_c[c],b=o[p+1].m_c[c],v=o[p+4].m_c[c],d=o[p+5].m_c[c];
    w.c[j][c][0]=(a+b+v+d)*.5f;
    w.c[j][c][1]=(a+b-v-d)*.5f;
    w.c[j][c][2]=(a-b+v-d)*.5f;
    w.c[j][c][3]=(a-b-v+d)*.5f;
    for(int k=1;k<4;k++)fine+=double(w.c[j][c][k])*w.c[j][c][k];
  }
  for(int c=0;c<3;c++){
    float a=w.c[0][c][0],b=w.c[1][c][0],v=w.c[2][c][0],d=w.c[3][c][0];
    float q[4]={(a+b+v+d)*.5f,(a+b-v-d)*.5f,(a-b+v-d)*.5f,(a-b-v+d)*.5f};
    dc+=double(q[0])*q[0];
    for(int k=1;k<4;k++)mid+=double(q[k])*q[k];
  }
  w.fraction=float((fine+mid)/(fine+mid+dc+1e-12));
  return w;
}
static void prepared(const color_rgba*o,const Wave&w,int kind,color_rgba*out){
  if(!kind){std::copy(o,o+16,out);return;}
  float t=kind==1?2.0f:kind==2?8.0f:8.0f*(1-.85f*w.fraction);
  for(int y=0;y<2;y++)for(int x=0;x<2;x++)for(int c=0;c<3;c++){
    int j=y*2+x,p=y*8+x*2;
    float l=w.c[j][c][0],h=soft(w.c[j][c][1],t),
          v=soft(w.c[j][c][2],t),d=soft(w.c[j][c][3],t);
    out[p].m_c[c]=u8((l+h+v+d)*.5f);
    out[p+1].m_c[c]=u8((l+h-v-d)*.5f);
    out[p+4].m_c[c]=u8((l-h+v-d)*.5f);
    out[p+5].m_c[c]=u8((l-h-v+d)*.5f);
  }
  for(int j=0;j<16;j++)out[j].m_c[3]=255;
}
static bc7enc_compress_block_params codec_params(bool fast){
  bc7enc_compress_block_params p;
  bc7enc_compress_block_params_init(&p);
  bc7enc_compress_block_params_init_linear_weights(&p);
  p.m_uber_level=0;
  if(fast){p.m_mode_mask=1u<<6;p.m_max_partitions=0;p.m_try_least_squares=false;}
  else{p.m_max_partitions=64;p.m_try_least_squares=true;}
  return p;
}
static uint64_t error_block(const color_rgba*o,const uint8_t*code){
  bc7decomp::color_rgba v[16];
  if(!bc7decomp::unpack_bc7(code,v))throw std::runtime_error("Bad BC7 from encoder");
  uint64_t s=0;
  for(int i=0;i<16;i++)for(int c=0;c<3;c++){
    int d=int(o[i].m_c[c])-int(v[i].m_comps[c]);s+=uint64_t(d*d);
  }
  return s;
}
static void compress_image(const std::vector<uint8_t>&rgb,int w,int h,
                           const std::string&mode,std::vector<uint8_t>&out,Counts&counts){
  const auto full=codec_params(false),fast=codec_params(true);
  color_rgba o[16],trial[16];uint8_t baseline[16],candidate[16];counts={};
  for(int by=0;by<h/4;by++)for(int bx=0;bx<w/4;bx++){
    auto*dest=out.data()+(size_t(by)*(w/4)+bx)*16;
    original_block(rgb,w,bx,by,o);counts.blocks++;
    if(mode=="baseline"){bc7enc_compress_block(dest,o,&full);counts.calls++;continue;}
    if(mode=="fast_plain"){bc7enc_compress_block(dest,o,&fast);counts.calls++;continue;}
    const Wave a=wavelet(o);
    int which=a.fraction<.02f?2:a.fraction<.15f?1:3;
    if(mode=="wavelet_routing_plain"){
      // Same fast/full codec profile selection as wavelet_fast, but NO pixel modification.
      // This separates Wavelet preprocessing from Wavelet-guided mode routing.
      bc7enc_compress_block(dest,o,a.fraction<.15f?&fast:&full);
      counts.calls++;continue;
    }
    if(mode=="wavelet_fast"){
      int k=a.fraction<.15f?which:0;
      prepared(o,a,k,trial);
      bc7enc_compress_block(dest,trial,k?&fast:&full);
      counts.calls++;counts.changed+=k?1:0;continue;
    }
    if(mode!="routed_exact"&&mode!="exhaustive_exact")throw std::runtime_error("Bad method");
    bc7enc_compress_block(baseline,o,&full);counts.calls++;
    std::copy(baseline,baseline+16,dest);
    uint64_t best=error_block(o,baseline);bool altered=false;
    for(int k=1;k<=3;k++){
      if(mode=="routed_exact"&&k!=which)continue;
      prepared(o,a,k,trial);
      bc7enc_compress_block(candidate,trial,&full);counts.calls++;
      uint64_t v=error_block(o,candidate);
      if(v<best){best=v;std::copy(candidate,candidate+16,dest);altered=true;}
    }
    counts.changed+=altered?1:0;
  }
}
static uint64_t decode_image(const std::vector<uint8_t>&bc7,const std::vector<uint8_t>&source,
                             int w,int h,std::vector<uint8_t>&decoded){
  uint64_t sse=0;
  for(int by=0;by<h/4;by++)for(int bx=0;bx<w/4;bx++){
    bc7decomp::color_rgba v[16];
    if(!bc7decomp::unpack_bc7(bc7.data()+(size_t(by)*(w/4)+bx)*16,v))
      throw std::runtime_error("Decode failed");
    for(int y=0;y<4;y++)for(int x=0;x<4;x++)for(int c=0;c<3;c++){
      size_t j=(size_t(by*4+y)*w+bx*4+x)*3+c;
      uint8_t z=v[y*4+x].m_comps[c];decoded[j]=z;
      int delta=int(source[j])-int(z);sse+=uint64_t(delta*delta);
    }
  }
  return sse;
}
int main(int argc,char**argv){
  try{
    if(argc!=10)throw std::runtime_error("Usage: exe input.rgb W H mode output.blocks decoded.rgb stats.json warmup repeat");
    int w=std::stoi(argv[2]),h=std::stoi(argv[3]),warmup=std::stoi(argv[8]),repeats=std::stoi(argv[9]);
    if(w<8||h<8||w%4||h%4||w>16384||h>16384||warmup<0||warmup>3||repeats<1||repeats>8)
      throw std::runtime_error("Invalid geometry/repetitions");
    auto original=read_binary(argv[1],size_t(w)*h*3);
    std::vector<uint8_t>bc7(size_t(w/4)*(h/4)*16),decoded(original.size());
    std::vector<double>times;Counts counts;bc7enc_compress_block_init();
    for(int k=-warmup;k<repeats;k++){
      auto start=Clock::now();
      compress_image(original,w,h,argv[4],bc7,counts);
      auto end=Clock::now();
      if(k>=0)times.push_back(std::chrono::duration<double,std::milli>(end-start).count());
    }
    auto sse=decode_image(bc7,original,w,h,decoded);
    write_binary(argv[5],bc7);write_binary(argv[6],decoded);
    std::sort(times.begin(),times.end());
    double median=times.size()%2?times[times.size()/2]
      :(times[times.size()/2-1]+times[times.size()/2])*.5;
    double mean=std::accumulate(times.begin(),times.end(),0.0)/times.size();
    std::ofstream f(argv[7]);
    if(!f)throw std::runtime_error("Stats open failed");
    f<<"{\"mode\":\""<<argv[4]<<"\",\"sse\":"<<sse<<",\"width\":"<<w
     <<",\"height\":"<<h<<",\"num_blocks\":"<<counts.blocks
     <<",\"candidate_calls\":"<<counts.calls
     <<",\"selected_nonbaseline_blocks\":"<<counts.changed
     <<",\"median_encode_ms\":"<<median<<",\"mean_encode_ms\":"<<mean
     <<",\"min_encode_ms\":"<<times.front()<<",\"max_encode_ms\":"<<times.back()
     <<",\"warmup\":"<<warmup<<",\"repeats\":"<<repeats<<"}\n";
    std::cout<<argv[4]<<" SSE="<<sse<<" encoding_median_ms="<<median<<"\n";
  }catch(const std::exception&e){std::cerr<<"ERROR: "<<e.what()<<"\n";return 1;}
}
