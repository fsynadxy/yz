#!/bin/bash
# One bounded Blender MCP session: start Blender with the add-on, run a command line that talks to it, save, quit.
#   tools/session.sh IN.blend|-  OUT.blend|-  'commands'          inside the commands `bmcp` is the client
# BMCP_PY  python with the packages  mcp  and  mcp-for-blender   (default python3)
T=$(cd "$(dirname "$0")" && pwd); R=$(dirname "$T"); IN=$1; OUT=$2; CMD=$3; [ "$IN" = "-" ] || IN=$(realpath "$IN"); [ "$OUT" = "-" ] || OUT=$(realpath -m "$OUT"); PY=${BMCP_PY:-python3}
export YX_WORK=${YX_WORK:-$R/_work} DISABLE_TELEMETRY=true BLENDER_MCP_DISABLE_TELEMETRY=true; mkdir -p "$YX_WORK/bin"
export MCP_SERVER=${MCP_SERVER:-$(dirname "$(command -v $PY)")/mcp-for-blender}; [ -x "$MCP_SERVER" ] || MCP_SERVER=mcp-for-blender
export BLENDERMCP_ADDON=${BLENDERMCP_ADDON:-$($PY -c "import blender_mcp, os; print(os.path.join(os.path.dirname(blender_mcp.__file__), 'bundled', 'addon.py'))")}
printf '#!/bin/bash\nexec %s %s/bmcp.py "$@"\n' "$PY" "$T" > "$YX_WORK/bin/bmcp"; chmod +x "$YX_WORK/bin/bmcp"; export PATH="$YX_WORK/bin:$PATH"
if [ -z "$DISPLAY" ]; then                                   # headless machine: private virtual display, software OpenGL
  export DISPLAY=:77 LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe; xdpyinfo -display :77 >/dev/null 2>&1 || { Xvfb :77 -screen 0 1280x800x24 +extension GLX -nolisten tcp >/dev/null 2>&1 & sleep 1.5; }
fi
[ "$IN" = "-" ] && IN=""; cd "$R"
P=${BLENDER_PORT:-9876}; (exec 3<>/dev/tcp/127.0.0.1/$P) 2>/dev/null && { echo "port $P is already used by another Blender: close it or set BLENDER_PORT"; exit 1; }
setsid blender --gpu-backend opengl --factory-startup --window-geometry 0 0 900 600 --python-expr "import bpy; bpy.context.preferences.filepaths.use_load_ui = False" $IN --python "$T/start_mcp_addon.py" > "$YX_WORK/blender_$P.log" 2>&1 & BP=$!
trap 'kill -- -$BP 2>/dev/null; sleep .5; kill -9 -- -$BP 2>/dev/null' EXIT INT TERM
for i in $(seq 1 60); do bmcp code "print('ready')" 2>/dev/null | grep -q successfully && break; sleep 1; done
bmcp code "print('ready')" 2>/dev/null | grep -q successfully || { echo "Blender did not answer, see $YX_WORK/blender_$P.log"; exit 1; }
bash -c "$CMD"; RC=$?
[ "$OUT" != "-" ] && bmcp code "import bpy; bpy.ops.wm.save_as_mainfile(filepath='$OUT', compress=True); print('saved $OUT')"
echo "session closed after ${SECONDS}s"; exit $RC
