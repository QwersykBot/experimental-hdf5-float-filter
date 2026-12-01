// Experimental test filter ID 320. Not registered; do not use for durable archives.
// The transform implementation is the unchanged source frozen in the prior experiment.
#include "hdf5_abi.h"
#include <cstdlib>
#include <cstring>
#include <vector>
#include <limits>
namespace {
constexpr int FILTER_ID=320;
constexpr size_t SIDE=512, RAW=SIDE*SIDE*4, HEADER=32;
constexpr unsigned REVERSE=0x100;
constexpr unsigned char MAGIC[8]={'F','C','H','5','C','0','0','1'};
uint32_t get32(const unsigned char* p) {
  return uint32_t(p[0]) | uint32_t(p[1])<<8 | uint32_t(p[2])<<16 | uint32_t(p[3])<<24;
}
void put32(unsigned char* p,uint32_t v) {
  for(int i=0;i<4;i++)p[i]=static_cast<unsigned char>(v>>(8*i));
}
bool little_endian() { const uint32_t x=1;return *reinterpret_cast<const unsigned char*>(&x)==1; }
int can_apply(hid_t dcpl,hid_t dtype,hid_t space) {
  hsize_t chunks[2]={0,0};
  return little_endian() && H5Tequal(dtype,H5T_IEEE_F32LE_g)>0 &&
    H5Sget_simple_extent_ndims(space)==2 && H5Pget_chunk(dcpl,2,chunks)==2 &&
    chunks[0]==SIDE && chunks[1]==SIDE && H5Pget_nfilters(dcpl)==1;
}
int set_local(hid_t dcpl,hid_t dtype,hid_t space) {
  if(!can_apply(dcpl,dtype,space))return -1;
  // Mandatory filter, fixed ABI/version/shape/type parameters. No user tuning.
  const unsigned values[4]={1,512,512,32};
  return H5Pmodify_filter(dcpl,FILTER_ID,0,4,values);
}
size_t filter(unsigned flags,size_t count,const unsigned* params,size_t nbytes,size_t* capacity,void** buffer) {
  if(!little_endian() || !buffer || !*buffer || !capacity || *capacity<nbytes ||
     std::strcmp(blosc_get_version_string(),"1.21.5")!=0 || !params || count!=4 ||
     params[0]!=1 || params[1]!=512 || params[2]!=512 || params[3]!=32)return 0;
  try {
    if(flags&REVERSE) {
      if(nbytes<HEADER || nbytes>HEADER+RAW)return 0;
      const auto* src=static_cast<const unsigned char*>(*buffer);
      if(std::memcmp(src,MAGIC,8)!=0 || get32(src+8)!=1 || get32(src+16)!=SIDE ||
         get32(src+20)!=SIDE || get32(src+24)!=RAW || get32(src+28)!=nbytes-HEADER)return 0;
      const unsigned mode=get32(src+12);const size_t payload=nbytes-HEADER;
      if(mode!=0 && mode!=5 && mode!=7)return 0;
      std::vector<uint32_t> restored(SIDE*SIDE);
      if(mode==0) {
        if(payload!=RAW)return 0;
        std::memcpy(restored.data(),src+HEADER,RAW);
      } else {
        size_t validated=0,raw_size=0,compressed=0,block=0;
        if(payload<16 || blosc_cbuffer_validate(src+HEADER,payload,&validated)!=0 || validated!=RAW)return 0;
        blosc_cbuffer_sizes(src+HEADER,&raw_size,&compressed,&block);
        if(raw_size!=RAW || compressed!=payload || block==0 || block>RAW)return 0;
        std::vector<uint32_t> transformed(SIDE*SIDE);
        if(blosc_decompress_ctx(src+HEADER,transformed.data(),RAW,1)!=static_cast<int>(RAW))return 0;
        if(frozen_transform(transformed.data(),restored.data(),SIDE,SIDE,mode,1)!=0)return 0;
      }
      void* out=std::malloc(RAW);if(!out)return 0;
      std::memcpy(out,restored.data(),RAW);std::free(*buffer);*buffer=out;*capacity=RAW;return RAW;
    }
    if(nbytes!=RAW)return 0;
    // Exactly the same four C-Blosc clevel3/Zstd trials; block size equals raw chunk bytes.
    std::vector<uint32_t> source(SIDE*SIDE), transformed(SIDE*SIDE);
    std::memcpy(source.data(),*buffer,RAW);
    std::vector<unsigned char> trial(RAW+16), best;
    unsigned best_mode=0;
    for(unsigned mode:{5u,7u}) {
      if(frozen_transform(source.data(),transformed.data(),SIDE,SIDE,mode,0)!=0)return 0;
      for(int shuffle:{1,2}) {
        int n=blosc_compress_ctx(3,shuffle,4,RAW,transformed.data(),trial.data(),trial.size(),"zstd",RAW,1);
        if(n<=0 || static_cast<size_t>(n)>trial.size())return 0;
        if(best.empty() || static_cast<size_t>(n)<best.size()) { best.assign(trial.begin(),trial.begin()+n);best_mode=mode; }
      }
    }
    // Incompressible chunks keep exact original bytes inside the versioned format.
    if(best.size()>=RAW) {best.resize(RAW);std::memcpy(best.data(),source.data(),RAW);best_mode=0;}
    const size_t total=HEADER+best.size();
    auto* out=static_cast<unsigned char*>(std::malloc(total));if(!out)return 0;
    std::memcpy(out,MAGIC,8);put32(out+8,1);put32(out+12,best_mode);
    put32(out+16,SIDE);put32(out+20,SIDE);put32(out+24,RAW);put32(out+28,static_cast<uint32_t>(best.size()));
    std::memcpy(out+HEADER,best.data(),best.size());std::free(*buffer);*buffer=out;*capacity=total;return total;
  } catch(...) {return 0;}
}
const H5Z_class2_t CLASS={1,FILTER_ID,1,1,
 "EXPERIMENTAL FCH5 v1; test ID320; float32LE 2D 512x512 only",can_apply,set_local,filter};
}
extern "C" int H5PLget_plugin_type(void) {return 0;}
extern "C" const void* H5PLget_plugin_info(void) {return &CLASS;}
