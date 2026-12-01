"""Minimal new-file writer. Reading requires only an ordinary reader and plugin path."""
import ctypes, importlib.util, os
from pathlib import Path
import numpy as np
FILTER_ID=320
def checked_array(array):
    a=np.asarray(array)
    if a.ndim!=2 or a.dtype!=np.dtype('<f4') or not np.little_endian:
        raise ValueError('FCH5 supports only 2D little-endian IEEE float32 on a little-endian host')
    if min(a.shape)<512:raise ValueError('This example requires both dimensions >=512 for fixed 512x512 chunks')
    return np.ascontiguousarray(a)
def write_hdf5(path,array):
    import h5py
    a=checked_array(array)
    with h5py.File(path,'x') as f:
        dcpl=h5py.h5p.create(h5py.h5p.DATASET_CREATE);dcpl.set_chunk((512,512));dcpl.set_filter(FILTER_ID,0,())
        ds=h5py.h5d.create(f.id,b'field',h5py.h5t.IEEE_F32LE,h5py.h5s.create_simple(a.shape),dcpl=dcpl)
        ds.write(h5py.h5s.ALL,h5py.h5s.ALL,a);ds.close();dcpl.close()
def write_zfp_hdf5(path,array):
    # Reuse the previously evaluated native HDF5 route. Registration occurs only in the writer.
    import h5py,hdf5plugin
    hdf5plugin.register('zfp',force=True)
    a=checked_array(array)
    with h5py.File(path,'x') as f:f.create_dataset('field',data=a,chunks=(512,512),**hdf5plugin.Zfp(reversible=True))
def netcdf_library():
    import netCDF4
    site=Path(netCDF4.__file__).resolve().parent.parent
    libs=list((site/'netcdf4.libs').glob('libnetcdf-*.so.*'))
    if len(libs)!=1:raise RuntimeError('This example requires the recorded Linux netCDF4 wheel layout')
    lib=ctypes.CDLL(str(libs[0]));lib.nc_strerror.argtypes=[ctypes.c_int];lib.nc_strerror.restype=ctypes.c_char_p
    return lib
def write_netcdf(path,array,method='candidate'):
    a=checked_array(array);path=Path(path)
    if path.exists():raise FileExistsError(path)
    lib=netcdf_library();I=ctypes.c_int;U=ctypes.c_uint;S=ctypes.c_size_t;P=ctypes.POINTER
    signatures={
      'nc_create':[ctypes.c_char_p,I,P(I)],'nc_def_dim':[I,ctypes.c_char_p,S,P(I)],
      'nc_def_var':[I,ctypes.c_char_p,I,I,P(I),P(I)],'nc_def_var_chunking':[I,I,I,P(S)],
      'nc_def_var_filter':[I,I,U,S,P(U)],'nc_def_var_deflate':[I,I,I,I,I],
      'nc_def_var_endian':[I,I,I],'nc_enddef':[I],'nc_put_var_float':[I,I,ctypes.c_void_p],'nc_close':[I]}
    for name,args in signatures.items():getattr(lib,name).argtypes=args;getattr(lib,name).restype=I
    def call(name,*args):
        rc=getattr(lib,name)(*args)
        if rc:raise RuntimeError(name+': '+lib.nc_strerror(rc).decode())
    ncid=I();call('nc_create',os.fsencode(path),0x1000|0x4,ctypes.byref(ncid)) # NETCDF4 | NOCLOBBER
    try:
        dims=(I*2)()
        for i,(name,size) in enumerate(zip([b'y',b'x'],a.shape)):
            dim=I();call('nc_def_dim',ncid,name,size,ctypes.byref(dim));dims[i]=dim.value
        var=I();call('nc_def_var',ncid,b'field',5,2,dims,ctypes.byref(var)) # NC_FLOAT
        call('nc_def_var_chunking',ncid,var,0,(S*2)(512,512));call('nc_def_var_endian',ncid,var,1) # LE
        if method=='candidate':call('nc_def_var_filter',ncid,var,FILTER_ID,0,None)
        elif method=='deflate9':call('nc_def_var_deflate',ncid,var,1,1,9)
        elif method in ['shuffle_zstd9','shuffle_zstd19']:
            call('nc_def_var_filter',ncid,var,2,0,None)
            level=19 if method.endswith('19') else 9
            call('nc_def_var_filter',ncid,var,32015,1,(U*1)(level))
        elif method=='zfp_reversible':
            # The installed hdf5plugin wheel requires its C API shim initialized in the writer.
            # Bind it to this process's netCDF4 HDF5 library, following hdf5plugin/_utils.py.
            import netCDF4._netCDF4
            spec=importlib.util.find_spec('hdf5plugin')
            plugin=ctypes.CDLL(str(Path(spec.origin).parent/'plugins/libh5zfp.so'))
            plugin.init_filter.argtypes=[ctypes.c_char_p];plugin.init_filter.restype=I
            if plugin.init_filter(os.fsencode(netCDF4._netCDF4.__file__))<0:raise RuntimeError('ZFP writer shim initialization failed')
            call('nc_def_var_filter',ncid,var,32013,6,(U*6)(5,0,0,0,0,0))
        else:raise ValueError(method)
        call('nc_enddef',ncid);call('nc_put_var_float',ncid,var,a.ctypes.data)
    finally:call('nc_close',ncid)
