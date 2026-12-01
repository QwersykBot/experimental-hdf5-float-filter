"""Build and reproduce a small cross-reader example; no network or corpus download."""
import argparse,hashlib,json,os,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--vendor',type=Path)
ap.add_argument('--write-only',action='store_true');args=ap.parse_args()
out=args.out.resolve()
if args.write_only:
    import numpy as np
    from io_example import write_netcdf
    special=np.array([0,0x80000000,1,0x80000001,0x007fffff,0x00800000,0x7f7fffff,0xff7fffff,0x7f800000,0xff800000,0x7fc00000,0x7fc01234,0x7f800001,0xff800001,0xffffffff,0x3f800000,0xbf800000],dtype=np.uint32)
    bits=np.resize(special,(517,1031));write_netcdf(out/'example.nc',bits.view(np.float32))
    windows=[[0,0,64,64],[500,500,17,31],[510,1022,7,9]]
    expected={'shape':bits.shape,'sha256':hashlib.sha256(bits.tobytes()).hexdigest(),'windows':[{'window':w,
      'sha256':hashlib.sha256(np.ascontiguousarray(bits[w[0]:w[0]+w[2],w[1]:w[1]+w[3]]).tobytes()).hexdigest()} for w in windows]}
    (out/'expected.json').write_text(json.dumps(expected,indent=2)+'\n')
else:
    out.mkdir(parents=True,exist_ok=False)
    env=os.environ.copy();build=[sys.executable,str(HERE/'build.py')]
    if args.vendor:
        env['PYTHONPATH']=str(args.vendor.resolve());build+=['--vendor',str(args.vendor.resolve())]
    subprocess.run(build,env=env,check=True)
    env['HDF5_PLUGIN_PATH']=str(HERE/'plugins/netcdf')
    subprocess.run([sys.executable,str(HERE/'demo.py'),'--out',str(out),'--write-only'],env=env,check=True)
    records=[]
    for reader in ['h5py','netcdf']:
        env['HDF5_PLUGIN_PATH']=str(HERE/'plugins'/reader)
        output=out/(reader+'_read.json')
        subprocess.run([sys.executable,str(HERE/'ordinary_reader.py'),'--reader',reader,'--file',str(out/'example.nc'),
          '--expected',str(out/'expected.json'),'--out',str(output)],env=env,check=True)
        records.append(json.loads(output.read_text()))
    (out/'demo_result.json').write_text(json.dumps({'status':'exact_in_both_ordinary_readers','records':records},indent=2)+'\n')
    print('Demo completed:',out)
