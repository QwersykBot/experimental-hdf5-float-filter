"""Isolated ordinary-reader check: no codec module, hdf5plugin import, or custom decoder."""
import argparse,hashlib,json,sys,time
import numpy as np
ap=argparse.ArgumentParser();ap.add_argument('--reader',choices=['h5py','netcdf'],required=True)
ap.add_argument('--file',required=True);ap.add_argument('--expected',required=True);ap.add_argument('--out',required=True)
ap.add_argument('--missing-plugin',action='store_true');a=ap.parse_args()
expected=json.load(open(a.expected));record={'reader':a.reader,'file':a.file,'plugin_path':__import__('os').environ.get('HDF5_PLUGIN_PATH','')}
t=time.perf_counter()
if a.reader=='h5py':import h5py
else:import netCDF4
record['reader_import_seconds']=time.perf_counter()-t
def read(window=None):
    if a.reader=='h5py':
        import h5py
        with h5py.File(a.file,'r') as f:
            d=f['field'];return d[:] if window is None else d[window[0]:window[0]+window[2],window[1]:window[1]+window[3]]
    import netCDF4
    with netCDF4.Dataset(a.file,'r') as f:
        d=f.variables['field'];d.set_auto_maskandscale(False)
        return d[:] if window is None else d[window[0]:window[0]+window[2],window[1]:window[1]+window[3]]
try:
    t=time.perf_counter();full=read();elapsed=time.perf_counter()-t
    if a.missing_plugin:raise AssertionError('Read unexpectedly succeeded without plugin')
    digest=hashlib.sha256(np.ascontiguousarray(full).tobytes()).hexdigest()
    if digest!=expected['sha256']:raise AssertionError('Full bit pattern mismatch')
    results=[]
    for item in expected['windows']:
        t=time.perf_counter();part=read(item['window']);seconds=time.perf_counter()-t
        sha=hashlib.sha256(np.ascontiguousarray(part).tobytes()).hexdigest()
        if sha!=item['sha256']:raise AssertionError('Partial bit pattern mismatch')
        results.append({'window':item['window'],'seconds':seconds,'sha256':sha})
    full_repeats=[]
    for _ in range(3):
        t=time.perf_counter();again=read();full_repeats.append(time.perf_counter()-t)
        if hashlib.sha256(np.ascontiguousarray(again).tobytes()).hexdigest()!=expected['sha256']:raise AssertionError('Repeated full read mismatch')
    record.update(status='exact',first_full_seconds=elapsed,full_seconds=sorted(full_repeats)[1],full_seconds_repeats=full_repeats,sha256=digest,partial_reads=results)
except Exception as e:
    if not a.missing_plugin or isinstance(e,AssertionError):raise
    record.update(status='expected_missing_plugin_error',error=type(e).__name__+': '+str(e))
record['custom_decoder_imported']=any(n in sys.modules for n in ['hdf5plugin','io_example','bench','screen'])
if record['custom_decoder_imported']:raise AssertionError('Read path imported custom codec setup')
open(a.out,'w').write(json.dumps(record,indent=2)+'\n');print(json.dumps(record))
