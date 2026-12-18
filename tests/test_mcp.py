import os
import sys
import unittest
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
BASE=Path(__file__).resolve().parents[1]

class MCPTests(unittest.IsolatedAsyncioTestCase):
    async def test_live_protocol(self):
        params=StdioServerParameters(command=sys.executable,args=[str(BASE/"server.py")],env={**os.environ,"SI_ENABLE_WRITES":"0"})
        async with stdio_client(params) as (r,w):
            async with ClientSession(r,w) as s:
                await s.initialize()
                tools=(await s.list_tools()).tools
                self.assertEqual(len(tools),15)
                result=await s.call_tool("screen_rib_wall",{"wall_mm":2.5,"rib_mm":1.9})
                self.assertFalse(result.isError)
                self.assertEqual(result.structuredContent["finding"],"potential_sink_mark_risk")
                result=await s.call_tool("create_surface_offset",{"distance_mm":2.5,"reverse_orientation":True})
                self.assertTrue(result.isError)
                if sys.platform!="win32":
                    self.assertTrue((await s.call_tool("catia_status",{})).isError)
