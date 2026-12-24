#!/usr/bin/env python3
"""Command line client for the Blender MCP server (https://github.com/ahujasid/blender-mcp).
Every step of this project goes through it: client -> mcp-for-blender (stdio) -> add-on socket inside Blender.

    bmcp.py info | tools | exec FILE [ARGS...] | code 'python' | look OUT.png

MCP_SERVER    server command, default "mcp-for-blender"        BLENDER_PORT  add-on port, default 9876"""
import asyncio, base64, json, os, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    quiet = dict(DISABLE_TELEMETRY="true", BLENDER_MCP_DISABLE_TELEMETRY="true", MCP_DISABLE_TELEMETRY="true", BLENDERMCP_NO_UPDATE_CHECK="1")
    params = StdioServerParameters(command=os.environ.get("MCP_SERVER", "mcp-for-blender"), args=[], env=dict(os.environ, BLENDER_PORT=os.environ.get("BLENDER_PORT", "9876"), **quiet)); cmd = sys.argv[1] if len(sys.argv) > 1 else "info"
    with open(os.devnull, "w") as err:
        async with stdio_client(params, errlog=err) as (r, w):
            async with ClientSession(r, w) as s:
                await s.initialize()
                if cmd == "tools": print("\n".join(f"- {t.name}: {(t.description or '').strip().splitlines()[0][:110]}" for t in (await s.list_tools()).tools)); return 0
                if cmd == "info": res = await s.call_tool("get_scene_info", {})
                elif cmd == "code": res = await s.call_tool("execute_blender_code", {"code": sys.argv[2]})
                elif cmd == "look": res = await s.call_tool("look", {})
                elif cmd == "exec":
                    f = os.path.abspath(sys.argv[2]); code = f"import sys\nsys.argv={json.dumps([f] + sys.argv[3:])}\n__g={{'__name__':'__main__','__file__':{f!r}}}\nexec(compile(open({f!r},encoding='utf-8').read(),{f!r},'exec'),__g)"; res = await s.call_tool("execute_blender_code", {"code": code})
                else: print(__doc__); return 1
                bad = bool(getattr(res, "isError", False))
                for b in res.content:
                    if getattr(b, "text", None) is not None:
                        t = "\n".join(l for l in b.text.splitlines() if l.strip()); print(t); bad |= t.startswith("Error") or "Could not connect" in t
                    elif getattr(b, "data", None): open(sys.argv[2], "wb").write(base64.b64decode(b.data)); print("saved", sys.argv[2])
                return int(bad)


sys.exit(asyncio.run(main()))
