// AWG-BC7 v2 research prototype: source-preserving budgeted block refinement.
// Third-party bc7enc/decomp: Richard Geldreich (MIT), pinned upstream by CI.
// Targets a quality/time Pareto frontier, not a smaller 8-bpp BC7 payload.
#include "bc7enc.h"
#include "bc7decomp.h"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <limits>
#include <numeric>
#include <stdexcept>
#include <string>
#include <vector>
using Clock=std::chrono::steady_clock;

struct Config {
  bool baseline=false, fast=false;
  std::string policy;
  unsigned pct=0;
};
struct Counters {
  uint64_t blocks=0,candidate_calls=0,probed=0,replaced=0;
  double score_ms=0, refine_ms=0, fast_pass_ms=0;
};
struct Ranked {double value;uint32_t index;};
static std::vector<uint8_t> read_binary(const std::string& path,size_t expected){
  std::ifstream in(path,std::ios::binary|std::ios::ate);
  if(!in || size_t(in.tellg())!=expected)throw std::runtime_error("Wrong original RGB bytes");
  std::vector<uint8_t> result(expected);in.seekg(0);
  if(!in.read(reinterpret_cast<char*>(result.data()),std::streamsize(expected)))
    throw std::runtime_error("RGB read failed");
  return result;
}
static void write_binary(const std::string& path,const std::vector<uint8_t>& data){
  std::ofstream out(path,std::ios::binary);
  if(!out || !out.write(reinterpret_cast<const char*>(data.data()),std::streamsize(data.size())))
    throw std::runtime_error("Output write failed");
}
static bc7enc_compress_block_params codec(bool fastest){
  bc7enc_compress_block_params p;
  bc7enc_compress_block_params_init(&p);
  bc7enc_compress_block_params_init_linear_weights(&p);
  p.m_uber_level=0;
  if(fastest){
    p.m_mode_mask=1u<<6;
    p.m_max_partitions=0;
    p.m_try_least_squares=false;
  } else {
    p.m_max_partitions=64;
    p.m_try_least_squares=true;
  }
  return p;
}
static void gather(const std::vector<uint8_t>& rgb,int w,int bx,int by,color_rgba* pixels){
  for(int y=0;y<4;y++)for(int x=0;x<4;x++){
    size_t i=(size_t(by*4+y)*w+bx*4+x)*3;
    for(int c=0;c<3;c++)pixels[y*4+x].m_c[c]=rgb[i+c];
    pixels[y*4+x].m_c[3]=255;
  }
}
static uint64_t block_sse(const color_rgba*original,const uint8_t*code){
  bc7decomp::color_rgba decoded[16];
  if(!bc7decomp::unpack_bc7(code,decoded))throw std::runtime_error("Invalid BC7 block");
  uint64_t sse=0;
  for(int i=0;i<16;i++)for(int c=0;c<3;c++){
    int d=int(original[i].m_c[c])-int(decoded[i].m_comps[c]);
    sse+=uint64_t(d*d);
  }
  return sse;
}
struct Feature {double variance=0,haar_detail=0,haar_fraction=0;};
static Feature features(const color_rgba* p){
  Feature f;
  double mean[3]={};
  for(int i=0;i<16;i++)for(int c=0;c<3;c++)mean[c]+=p[i].m_c[c]/16.0;
  for(int i=0;i<16;i++)for(int c=0;c<3;c++){
    double d=p[i].m_c[c]-mean[c];f.variance+=d*d;
  }
  // Orthonormal 2x2 Haar detail energies within 4x4. DC variation
  // is deliberately excluded from the high-frequency score.
  for(int y=0;y<2;y++)for(int x=0;x<2;x++)for(int c=0;c<3;c++){
    int i=y*8+x*2;
    double a=p[i].m_c[c],b=p[i+1].m_c[c];
    double v=p[i+4].m_c[c],d=p[i+5].m_c[c];
    double h=(a+b-v-d)*0.5, vertical=(a-b+v-d)*0.5;
    double diagonal=(a-b-v+d)*0.5;
    f.haar_detail+=h*h+vertical*vertical+diagonal*diagonal;
  }
  f.haar_fraction=f.haar_detail/(f.variance+1e-9);
  return f;
}
static uint64_t shuffle_key(uint64_t i){
  i+=0x9E3779B97F4A7C15ULL;
  i=(i^(i>>30))*0xBF58476D1CE4E5B9ULL;
  i=(i^(i>>27))*0x94D049BB133111EBULL;
  return i^(i>>31);
}
static double priority(const std::string& policy,const color_rgba*original,
                       uint64_t cheap_sse,uint32_t index) {
  if(policy=="random")return double(shuffle_key(index+0x20261205ULL)>>11);
  if(policy=="error")return double(cheap_sse);
  Feature f=features(original);
  if(policy=="variance")return f.variance;
  if(policy=="wavelet")return f.haar_detail;
  if(policy=="fused")return double(cheap_sse)*(0.5+2.0*f.haar_fraction);
  throw std::runtime_error("Unknown score: "+policy);
}
static Config parse(const std::string& mode){
  if(mode=="baseline")return {true,false,"",0};
  if(mode=="fast_plain")return {false,true,"",0};
  const std::string prefix="upgrade_";
  if(mode.rfind(prefix,0)!=0)throw std::runtime_error("Unknown mode");
  const auto pos=mode.find_last_of('_');
  if(pos==std::string::npos||pos<=prefix.size())throw std::runtime_error("Missing budget");
  Config c;c.policy=mode.substr(prefix.size(),pos-prefix.size());
  const std::string b=mode.substr(pos+1);
  if(b!="10"&&b!="25"&&b!="50")throw std::runtime_error("Use budget 10,25,50");
  c.pct=unsigned(std::stoul(b));
  if(c.policy!="random"&&c.policy!="error"&&c.policy!="variance"&&
     c.policy!="wavelet"&&c.policy!="fused")throw std::runtime_error("Unknown feature policy");
  return c;
}
static void encode_image(const std::vector<uint8_t>&rgb,int w,int h,
                         const Config& cfg,std::vector<uint8_t>&result,Counters&count){
  auto fast=codec(true),full=codec(false);
  count={};
  color_rgba original[16];
  const uint32_t nx=uint32_t(w/4),N=uint32_t((w/4)*(h/4));
  count.blocks=N;
  const auto start=Clock::now();
  std::vector<uint64_t> cheap_errors;
  std::vector<Ranked> ranks;
  if(!cfg.baseline&&!cfg.fast){
    cheap_errors.resize(N);ranks.reserve(N);
  }
  for(uint32_t idx=0;idx<N;idx++){
    const int bx=int(idx%nx),by=int(idx/nx);
    gather(rgb,w,bx,by,original);
    uint8_t* dst=result.data()+size_t(idx)*16;
    bc7enc_compress_block(dst,original,cfg.baseline?&full:&fast);
    count.candidate_calls++;
    if(cfg.baseline||cfg.fast)continue;
    auto e=block_sse(original,dst);
    cheap_errors[idx]=e;
    ranks.push_back({priority(cfg.policy,original,e,idx),idx});
  }
  const auto fastend=Clock::now();
  count.fast_pass_ms=std::chrono::duration<double,std::milli>(fastend-start).count();
  if(cfg.baseline||cfg.fast)return;
  // Exactly K additional full-profile encoder calls, not stochastic
  // thresholds whose rate drifts with the texture distribution.
  const uint32_t K=uint32_t((uint64_t(N)*cfg.pct)/100);
  if(!K||K>N)throw std::runtime_error("Invalid refinement count");
  auto compare=[](const Ranked&a,const Ranked&b){
    return (a.value>b.value)||((a.value==b.value)&&(a.index<b.index));
  };
  std::nth_element(ranks.begin(),ranks.begin()+K,ranks.end(),compare);
  count.probed=K;
  const auto scoreend=Clock::now();
  count.score_ms=std::chrono::duration<double,std::milli>(scoreend-fastend).count();
  uint8_t candidate[16];
  const auto refinestart=Clock::now();
  for(uint32_t j=0;j<K;j++){
    const uint32_t idx=ranks[j].index;
    gather(rgb,w,int(idx%nx),int(idx/nx),original);
    bc7enc_compress_block(candidate,original,&full);
    count.candidate_calls++;
    uint8_t* dst=result.data()+size_t(idx)*16;
    const auto new_err=block_sse(original,candidate);
    if(new_err<cheap_errors[idx]){
      std::copy(candidate,candidate+16,dst);
      count.replaced++;
    }
  }
  const auto end=Clock::now();
  count.refine_ms=std::chrono::duration<double,std::milli>(end-refinestart).count();
}
static uint64_t decode_image(const std::vector<uint8_t>& bc7,
                             const std::vector<uint8_t>&orig,int w,int h,
                             std::vector<uint8_t>&decoded){
  uint64_t sse=0;
  const int nx=w/4;
  for(int by=0;by<h/4;by++)for(int bx=0;bx<nx;bx++){
    bc7decomp::color_rgba p[16];
    if(!bc7decomp::unpack_bc7(bc7.data()+(size_t(by)*nx+bx)*16,p))
      throw std::runtime_error("Invalid bitstream");
    for(int y=0;y<4;y++)for(int x=0;x<4;x++)for(int c=0;c<3;c++){
      size_t j=(size_t(by*4+y)*w+bx*4+x)*3+c;
      uint8_t z=p[y*4+x].m_comps[c];
      decoded[j]=z;
      int d=int(orig[j])-int(z);sse+=uint64_t(d*d);
    }
  }
  return sse;
}
int main(int argc,char**argv){
  try{
    if(argc!=10)throw std::runtime_error("Usage: awg_v2 image.rgb width height mode out.blocks decoded.rgb stat.json warmup repeats");
    int w=std::stoi(argv[2]),h=std::stoi(argv[3]),warmup=std::stoi(argv[8]),repeats=std::stoi(argv[9]);
    if(w<8||h<8||w>16384||h>16384||w%4||h%4||warmup<0||warmup>3||repeats<1||repeats>8)
      throw std::runtime_error("Invalid input shape/repeats");
    Config cfg=parse(argv[4]);
    const auto orig=read_binary(argv[1],size_t(w)*h*3);
    std::vector<uint8_t>encoded(size_t(w/4)*(h/4)*16),decoded(orig.size());
    std::vector<double>times;Counters counts;bc7enc_compress_block_init();
    for(int j=-warmup;j<repeats;j++){
      auto t0=Clock::now();
      encode_image(orig,w,h,cfg,encoded,counts);
      auto t1=Clock::now();
      if(j>=0)times.push_back(std::chrono::duration<double,std::milli>(t1-t0).count());
    }
    auto sse=decode_image(encoded,orig,w,h,decoded);
    write_binary(argv[5],encoded);write_binary(argv[6],decoded);
    std::sort(times.begin(),times.end());
    double median=times.size()%2?times[times.size()/2]
      :(times[times.size()/2-1]+times[times.size()/2])*.5;
    double mean=std::accumulate(times.begin(),times.end(),0.0)/times.size();
    std::ofstream f(argv[7]);
    if(!f)throw std::runtime_error("Stat file open failed");
    f<<"{\"mode\":\""<<argv[4]<<"\",\"sse\":"<<sse<<",\"width\":"<<w
     <<",\"height\":"<<h<<",\"num_blocks\":"<<counts.blocks
     <<",\"candidate_calls\":"<<counts.candidate_calls
     <<",\"selected_nonbaseline_blocks\":"<<counts.replaced
     <<",\"refined_blocks\":"<<counts.probed
     <<",\"median_encode_ms\":"<<median<<",\"mean_encode_ms\":"<<mean
     <<",\"min_encode_ms\":"<<times.front()<<",\"max_encode_ms\":"<<times.back()
     <<",\"fast_pass_ms\":"<<counts.fast_pass_ms<<",\"ranking_ms\":"<<counts.score_ms
     <<",\"refine_ms\":"<<counts.refine_ms
     <<",\"warmup\":"<<warmup<<",\"repeats\":"<<repeats<<"}\n";
    std::cout<<argv[4]<<" SSE="<<sse<<" encoding_median_ms="<<median
             <<" extra_encode_calls="<<counts.probed<<" replaced="<<counts.replaced<<"\n";
    return 0;
  }catch(const std::exception&e){std::cerr<<"AWGv2 error: "<<e.what()<<"\n";return 1;}
}
