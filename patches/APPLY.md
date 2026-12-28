# Applying the patches

Tested on MORK b56284a, PathMap 0c8d10d, MM2-Helper 8d60748
(branch feature/optimized-count-and-variable-fix), rustc 1.97 with
RUSTC_BOOTSTRAP=1. Needs cmake, ripgrep and GNU time.
The repos sit side by side in one folder, with the patch files beside them.

    git -C MORK checkout b56284a
    git -C PathMap checkout 0c8d10d
    git -C MM2-Helper checkout 8d60748
    git -C MM2-Helper apply ../mm2-helper-factor-cache.patch
    git -C Pattern-miner-mm2 apply ../pattern-miner-mm2-installer.patch
    git -C newMiner apply ../newminer-launcher-and-tests.patch
    bash Pattern-miner-mm2/scripts/setup-mork-mm2-deps.sh MORK MM2-Helper mm2-stdlib
    (cd MORK && RUSTC_BOOTSTRAP=1 cargo build --release -p mork)

The launcher enables the cache. Turn it off with MORK_FACTOR_CACHE=0.
The cache assumes FACT data does not change during a run.

## Benchmark

Put benchmark.sh in the same folder as the repos, then run:

    QUICK=1 bash benchmark.sh    # short check
    bash benchmark.sh            # includes the slow 10k depth-6 case


## Results (WSL, median of 3 runs)

soda10k-d6: cache off 286.5 s (206004 KiB), cache on 200.1 s (213268 KiB).
About 30% faster, identical outputs and supports.
Smaller cases showed no reliable change.

