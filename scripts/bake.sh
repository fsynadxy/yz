#!/bin/bash
# Export from Blender (through the MCP bridge) -> Embree bake outside Blender -> import again.
#   scripts/bake.sh ["ao face body"]
# BMCP        command that talks to the Blender MCP server (default: bmcp, see tools/)
# BLENDER_PY  python with numpy, scipy and OpenCV (Blender's own interpreter works)
# YX_PYLIB    folder that contains the embreex package, if it is not installed for BLENDER_PY
S=$(cd "$(dirname "$0")" && pwd); R=$(dirname "$S"); export YX_WORK=${YX_WORK:-$R/_work}; BMCP=${BMCP:-bmcp}; BP=${BLENDER_PY:-python3}
$BMCP exec $S/yx_assemble.py export | tail -1
for m in ${1:-ao face body}; do $BP $S/yx_bake.py $YX_WORK/scene.npz $YX_WORK/ao.npz $R/textures $m & done; wait
$BMCP exec $S/yx_assemble.py ao | tail -1
