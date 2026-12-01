"""Build separately against the HDF5 library shipped by each reader. No registration."""
import argparse,ctypes,ctypes.util,hashlib,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
ap=argparse.ArgumentParser();ap.add_argument('--vendor',type=Path);args=ap.parse_args()
VENDOR=args.vendor or ROOT/'archive_validation/vendor'
if VENDOR.exists():sys.path.insert(0,str(VENDOR))
import importlib.util
sites={name:Path(importlib.util.find_spec(name).origin).resolve().parent.parent for name in ['h5py','netCDF4']}
blosc=ctypes.util.find_library('blosc')
if not blosc:raise SystemExit('Existing C-Blosc library required')
lib=ctypes.CDLL(blosc);lib.blosc_get_version_string.restype=ctypes.c_char_p
if lib.blosc_get_version_string()!=b'1.21.5':raise SystemExit('Frozen C-Blosc 1.21.5 required')
records=[]
for target,dirname in [('h5py','h5py.libs'),('netcdf','netcdf4.libs')]:
    site=sites['h5py' if target=='h5py' else 'netCDF4']
    candidates=list((site/dirname).glob('libhdf5-*.so.*'))
    if len(candidates)!=1:raise SystemExit('Expected one matching reader HDF5 library: '+dirname)
    hdf=candidates[0].resolve();outdir=HERE/'plugins'/target;outdir.mkdir(parents=True,exist_ok=True)
    out=outdir/'libfch5.so'
    cmd=['g++','-std=c++17','-O3','-Wall','-Wextra','-Wconversion','-Werror','-fPIC','-shared',str(HERE/'filter.cpp'),str(HERE/'native_transform.cpp'),
      '-Wl,-z,defs','-Wl,-rpath,'+str(hdf.parent),str(hdf),'-l:'+blosc,'-o',str(out)]
    subprocess.run(cmd,check=True)
    records.append({'target':target,'hdf5_library':str(hdf),'hdf5_sha256':hashlib.sha256(hdf.read_bytes()).hexdigest(),
      'plugin':str(out),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'command':cmd})
(HERE/'build.json').write_text(json.dumps({'blosc':blosc,'blosc_version':'1.21.5','builds':records},indent=2)+'\n')
print(json.dumps(records))
