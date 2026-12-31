#!/bin/bash
# The fingerprints kept from earlier runs, into prev/emb-all.npz. Stops the run if they cannot be had: going on without them would
# fetch 268,000 pictures again and publish an index of only the new ones.
mkdir -p prev
for name in emb-all.npz emb-all-prev.npz; do
  for t in 1 2 3; do
    if gh release download fp -p "$name" -O prev/emb-all.npz --clobber && python -c "import numpy as np; print(len(np.load('prev/emb-all.npz')['ids']), 'kept from $name')"; then exit 0; fi
    rm -f prev/emb-all.npz; sleep $((t * ${WAIT:-20}))
  done
done
echo '::error::the kept fingerprints could not be downloaded, nothing was changed'; exit 1
