// Minimal declarations of the public HDF5 filter ABI used by this experiment.
// Scope: Linux x86-64, HDF5 2.x; this is not a replacement HDF5 SDK.
// Verified against HDFGroup H5Zdevelop.h/H5Ipublic.h and the public API reference.
#pragma once
#include <cstddef>
#include <cstdint>
extern "C" {
using hid_t = int64_t;
using hsize_t = uint64_t;
using htri_t = int;
using herr_t = int;
using H5Z_filter_t = int;
using H5Z_can_apply_func_t = htri_t (*)(hid_t,hid_t,hid_t);
using H5Z_set_local_func_t = herr_t (*)(hid_t,hid_t,hid_t);
using H5Z_func_t = size_t (*)(unsigned,size_t,const unsigned*,size_t,size_t*,void**);
struct H5Z_class2_t {
  int version; H5Z_filter_t id; unsigned encoder_present,decoder_present;
  const char* name; H5Z_can_apply_func_t can_apply;
  H5Z_set_local_func_t set_local; H5Z_func_t filter;
};
extern hid_t H5T_IEEE_F32LE_g;
htri_t H5Tequal(hid_t,hid_t);
int H5Pget_chunk(hid_t,int,hsize_t*);
int H5Sget_simple_extent_ndims(hid_t);
int H5Pget_nfilters(hid_t);
herr_t H5Pmodify_filter(hid_t,H5Z_filter_t,unsigned,size_t,const unsigned*);
int blosc_compress_ctx(int,int,size_t,size_t,const void*,void*,size_t,const char*,size_t,int);
int blosc_decompress_ctx(const void*,void*,size_t,int);
int blosc_cbuffer_validate(const void*,size_t,size_t*);
void blosc_cbuffer_sizes(const void*,size_t*,size_t*,size_t*);
const char* blosc_get_version_string(void);
int frozen_transform(const uint32_t*,uint32_t*,int,int,int,int);
}
