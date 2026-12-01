#include <cstdint>
#include <cstring>

// Implementation of the already-frozen integer transforms only. No new modes.
extern "C" int frozen_transform(const uint32_t* src, uint32_t* dst,
                                 int h, int w, int mode, int inverse) {
  if (h <= 0 || w <= 0 || mode < 0 || mode > 15) return -1;
  const int n = h * w;
  std::memcpy(dst, src, n * sizeof(uint32_t));
  if (mode == 0) return 0;
  if (mode == 1) {
    if (inverse) {
      for (int i = 1; i < n; ++i) dst[i] ^= dst[i-1];
    } else {
      for (int i = n-1; i > 0; --i) dst[i] ^= dst[i-1];
    }
    return 0;
  }
  constexpr int orders[7][2] = {{0,1},{1,0},{1,1},{0,2},{2,0},{1,2},{2,1}};
  const bool flip = mode < 9;
  const int* order = orders[(mode-2)%7];
  if (!inverse) {
    for (int i=0; i<n; ++i) {
      const uint32_t u=dst[i];
      dst[i]=flip ? u ^ ((u>>31) ? UINT32_MAX : 0x80000000u) : (u<<1)|(u>>31);
    }
    for (int axis=0; axis<2; ++axis) for (int k=0; k<order[axis]; ++k) {
      if (axis==0) {
        for (int y=h-1; y>0; --y) for (int x=0; x<w; ++x) dst[y*w+x]-=dst[(y-1)*w+x];
      } else {
        for (int y=0; y<h; ++y) for (int x=w-1; x>0; --x) dst[y*w+x]-=dst[y*w+x-1];
      }
    }
    for (int i=0; i<n; ++i) dst[i]=(dst[i]<<1) ^ (0u-(dst[i]>>31));
  } else {
    for (int i=0; i<n; ++i) dst[i]=(dst[i]>>1) ^ (0u-(dst[i]&1u));
    for (int axis=1; axis>=0; --axis) for (int k=0; k<order[axis]; ++k) {
      if (axis==0) {
        for (int y=1; y<h; ++y) for (int x=0; x<w; ++x) dst[y*w+x]+=dst[(y-1)*w+x];
      } else {
        for (int y=0; y<h; ++y) for (int x=1; x<w; ++x) dst[y*w+x]+=dst[y*w+x-1];
      }
    }
    for (int i=0; i<n; ++i) {
      const uint32_t u=dst[i];
      dst[i]=flip ? u ^ ((u>>31) ? 0x80000000u : UINT32_MAX) : (u>>1)|(u<<31);
    }
  }
  return 0;
}
