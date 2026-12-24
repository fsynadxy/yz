"""Blender start-up script: loads the MCP add-on shipped with the mcp-for-blender package and starts its socket server.
   blender --python tools/start_mcp_addon.py        (BLENDERMCP_ADDON = path of addon.py, BLENDER_PORT = port, default 9876)"""
import importlib.util, os, sys
import bpy
os.environ["BLENDERMCP_NO_UPDATE_CHECK"] = "1"; PORT = int(os.environ.get("BLENDER_PORT", "9876"))
spec = importlib.util.spec_from_file_location("blender_mcp_addon", os.environ["BLENDERMCP_ADDON"]); m = importlib.util.module_from_spec(spec); sys.modules["blender_mcp_addon"] = m; spec.loader.exec_module(m)
setting = m.addon_setting; m.addon_setting = lambda k, d=None: PORT if k == "port" else setting(k, d)      # loaded as a script the add-on has no preferences
m.register()


def go():
    if not bpy.data.filepath:
        for w in bpy.context.window_manager.windows:
            for a in w.screen.areas:
                if a.type == "VIEW_3D": a.spaces.active.shading.type = "SOLID"                 # a cheap viewport while the scripts work
    if not m._blendermcp_port_has_listener("localhost", PORT): bpy.ops.blendermcp.start_server()


bpy.app.timers.register(go, first_interval=1.5)
