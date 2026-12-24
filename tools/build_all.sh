#!/bin/bash
# The whole project from nothing: textures -> master -> realtime build -> exports.   about seven minutes on four cores
#   tools/build_all.sh [textures] [master] [realtime]           default: all three
T=$(cd "$(dirname "$0")" && pwd); R=$(dirname "$T"); S=$R/scripts; BP=${BLENDER_PY:-python3}; export YX_WORK=${YX_WORK:-$R/_work}; WHAT="${*:-textures master realtime}"
if [[ $WHAT == *textures* ]]; then
  for k in skin iris white lash; do $BP $S/yx_tex_face.py $R/textures $k & done; $BP $S/yx_tex_cloth.py $R/textures & $BP $S/yx_tex_hair.py $R/textures & $BP $S/yx_tex_matcap.py $R/textures & wait
fi
EMPTY="bmcp code \"
import bpy
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
for c in list(bpy.data.collections): bpy.data.collections.remove(c)
print('empty scene')\""
RIG="bmcp exec $S/yx_rig.py && bmcp exec $S/yx_face.py && bmcp exec $S/yx_motion.py 待机,说话 && bmcp exec $S/yx_motion.py 挥手,行礼,转身"                    # skeleton and weights, expressions, clips
STEPS() { echo "$EMPTY && bmcp exec $S/yx_assemble.py $1 head body dress boots trim hair && bmcp exec $S/yx_assemble.py $1 acc && $S/bake.sh"; }
[[ $WHAT == *master* ]] && { $T/session.sh - - "$(STEPS lod1) && $RIG && bmcp exec $S/yx_finish.py" || exit 1; }
# the realtime build only bakes vertex occlusion: the painted textures stay those of the master
[[ $WHAT == *realtime* ]] && { $T/session.sh - $YX_WORK/realtime.blend "$(STEPS lod2) ao && $RIG && bmcp exec $S/yx_export.py" || exit 1; }
exit 0
