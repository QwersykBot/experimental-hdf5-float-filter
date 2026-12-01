# Experimental HDF5 float filter

**Experimental source and a reproducibility record, for Linux x86-64.** The
filter supports only little-endian IEEE float32 data in two dimensions,
512 × 512 chunks, and a pipeline containing this filter alone. It requires
**C-Blosc exactly 1.21.5** and a build linked to the reader's HDF5 library.
The examples use the pinned h5py/netCDF4 Linux wheel layout and require both
logical dimensions to be at least 512. Partial edge chunks are supported.

**Testing filter ID 320 is unregistered.** There is no archival-stability or
production-readiness promise. Keep original data. Examples create new files
and never convert the source in place. Missing-plugin reads fail; every reader
needs the matching plugin and its dependencies. Other platforms/library layouts,
concurrent use of both HDF5 runtimes in one process, and multithreaded access
were not established by this experiment.

## What was observed

On six previously evaluated SDRBench CESM float32 fields, the complete netCDF4
candidate files used **58,692,196 bytes**. Both ordinary h5py and netCDF4 readers
reconstructed every source bit on full and partial reads, without importing a
custom Python decoder or registering this filter in Python on the read path.

| Comparator | Bytes | Saving with candidate |
| --- | ---: | ---: |
| Earlier, stronger mixed-format envelope, including indexed FPZIP and Blosc2 | 64,865,157 | **9.5166%** |
| Selected native netCDF/HDF5 filters in this compatibility check | 76,059,369 | **22.8337%** |

The second row is a **selected subset**, not the strongest possible native
codec claim. In particular, FPZIP has a [registered native HDF5 filter
(32014)](https://github.com/HDFGroup/hdf5_plugins/blob/master/docs/RegisteredFilterPlugins.md)
that was not tested in this compatibility pass. Its stronger indexed result is
retained in the first comparison. The mixed-format comparison is diagnostic:
padding and container semantics differ.

The prior precommitted **10% heldout capacity screen failed**, achieving
9.8084847% with the indexed prototype. This separate native check does not turn
that into a pass. These are consumed integration fixtures from one historical
data family, not a new blind corpus. There is no observed independent adoption,
production deployment, or measured economic outcome, and no claim of novelty,
state-of-the-art compression, or universal superiority.

Native files added 189,328 bytes (**0.3236%**) over the previous candidate's
indexed streams. Selected native baselines used the same netCDF dimensions,
chunks and default fill behavior: shuffled DEFLATE9, shuffle+Zstd9/19, and
genuine reversible H5Z-ZFP. All fields and all outcomes are retained.

| Pooled operation across six fields | Candidate | Shuffle + Zstd19 |
| --- | ---: | ---: |
| Buffered file create/write/close | 3.5959 s | 15.5201 s |
| h5py full read | 0.2948 s | 0.2123 s |
| netCDF4 full read | 0.3798 s | 0.1840 s |

**Zstd reads faster.** Writes were single measurements; reads sum per-field
three-sample medians. These include native open/read/write/close costs, exclude
imports/input hashing, and use uncontrolled local OS caches without fsync.
They are not cold-storage, network, tape or production guarantees. See
[per-field results](results/per_field.csv) and [summary](results/summary.json).

## Build and small example

Provide g++ with C++17 support, C-Blosc 1.21.5 with its Zstd backend, and the
pinned Python dependencies. The tested host used Python 3.12.14 and g++ 14.2.0.

```bash
python -m pip install -r requirements.txt
python demo.py --out /tmp/fch5_example
```

Use a new output directory. `--vendor /path/to/installed/dependencies` supports
dependencies installed separately. The demo itself downloads nothing. It
builds the same source twice, against the HDF5 libraries in h5py (tested 2.0.0)
and netCDF4 (tested 2.2.0), writes a small new netCDF file, then verifies both
ordinary reader processes. `hdf5_abi.h` is a minimal public ABI declaration
subset, not a full SDK; the binaries are specific to those installed libraries.

For an ordinary netCDF4 read after the build:

```bash
HDF5_PLUGIN_PATH="$PWD/plugins/netcdf" python -c \
  "import netCDF4; f=netCDF4.Dataset('/tmp/fch5_example/example.nc'); v=f['field']; v.set_auto_maskandscale(False); print(v[:].shape); f.close()"
```

For h5py, use `HDF5_PLUGIN_PATH="$PWD/plugins/h5py"`. No custom decoder import is
needed. See [the HDF5 plugin model](https://support.hdfgroup.org/documentation/hdf5/latest/_h5_p_l__u_g.html).

## Method and checks

Each chunk tries four fixed combinations: reversible integer modes 5 and 7
(horizontal second differences, optionally vertical first differences), each
with byte or bit shuffle and C-Blosc clevel 3/Zstd. A versioned 32-byte header
identifies each chunk; incompressible chunks retain raw original bytes.
Framing and allocation sizes are bounded. This is not a production security
audit or an integrity-checksum design.

Checks covered NaN payloads, signed zero, infinities, padded edges, raw fallback,
missing plugins, native rejection of unsupported types/ranks/chunks, and invalid
headers in this new format. One interior payload from both writers matched the
original independent NumPy/C-Blosc encoder byte for byte. All 120 application
jobs exited successfully; mandatory candidate filter masks were zero. A fresh
directory also built and ran the standalone demo. The full application replay
wrapper in the evidence package was syntax-checked, not itself rerun end to end.

## Immutable evidence

[Complete compatibility candidate and raw result record](evidence/float_compression_hdf5_candidate_2026-12-01.zip)
(352,850 bytes), unchanged SHA-256:

```text
8a124c27d441c30aafbfdb648cd5c2d6d7fcb423b3784c8ec65df6a9a1310370
```

The archive includes frozen protocols, all field results, source, resource
ledgers, setup failures, reader controls and the earlier stronger comparison
record. Raw CESM fields, their compressed copies and dependency binaries are
omitted. Its README explains application replay with existing data; a replay
does not become a new blind test. `MANIFEST.sha256` identifies this repository's
source/evidence files. Source data attribution and revision are in `NOTICE`.

## License and attribution

Project-authored code and documentation are MIT licensed. Upstream HDF5 ABI
declarations retain the full HDF5 license/notices in `THIRD_PARTY`; dependencies
and data are not relicensed. See [LICENSE](LICENSE), [NOTICE](NOTICE), and the
verbatim upstream license files. Keep these notices with the frozen source
inside the evidence archive as well. No upstream endorsement is implied.
