import asyncio
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

BASE = Path(__file__).resolve().parent
MODEL = os.getenv("SI_MODEL", "qwen2.5:1.5b")
SCHEMA = {"type":"object","properties":{"tool":{"type":"string"},"arguments":{"type":"object"},"message":{"type":"string"}},
          "required":["tool","arguments","message"],"additionalProperties":False}

def route(text, tools):
    # Keep descriptions compact for constrained local hardware.
    lines=[]
    for t in tools:
        schema=t.inputSchema
        props=schema.get("properties",{})
        required=set(schema.get("required",[]))
        sig=", ".join(f"{k}{'' if k in required else '?'}:{v.get('type','object')}" for k,v in props.items())
        lines.append(f"{t.name}({sig}): {t.description}")
    prompt=("You route engineering requests to exactly one tool. Respond ONLY JSON: "
            '{"tool":"tool_name or empty","arguments":{},"message":"clarifying question if missing input"}. '
            "Do not invent measurements, material, pull direction or orientation. "
            "Do not treat a requested analysis as a known result. If missing data, set tool to empty and ask. "
            "Use Portuguese or English matching user.\nTOOLS:\n"+"\n".join(lines))
    body={"model":MODEL,"stream":False,"format":SCHEMA,
          "options":{"temperature":0.0,"num_ctx":4096,"num_predict":500},
          "keep_alive":"0",
          "messages":[{"role":"system","content":prompt},{"role":"user","content":text}]}
    req=Request("http://127.0.0.1:11434/api/chat",data=json.dumps(body).encode(),headers={"Content-Type":"application/json"})
    with urlopen(req,timeout=180) as response:
        data=json.load(response)
    result=json.loads(data["message"]["content"])
    if not isinstance(result,dict) or not isinstance(result.get("arguments"),dict):
        raise ValueError("Invalid response from local model.")
    return result

async def main():
    params=StdioServerParameters(command=sys.executable,args=[str(BASE/"server.py")],env={**os.environ})
    async with stdio_client(params) as (reader,writer):
        async with ClientSession(reader,writer) as session:
            await session.initialize()
            tools=(await session.list_tools()).tools
            names={t.name for t in tools}
            history=[]
            print("Surface Intelligence MCP |",MODEL,"| /tools, /call TOOL {JSON}, /report, /exit")
            while True:
                try:
                    query=(await asyncio.to_thread(input,"Você > ")).strip()
                except (EOFError,KeyboardInterrupt):
                    break
                if query in ("/exit","/quit"): break
                if not query: continue
                if query=="/report":
                    if not history:
                        print("Nenhum resultado nesta sessão."); continue
                    folder=BASE/"reports"; folder.mkdir(exist_ok=True)
                    stamp=datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                    path=folder/f"engineering_report_{stamp}.json"
                    path.write_text(json.dumps({"project":"Surface Intelligence", "generated_at":datetime.now().isoformat(), "disclaimer":"Preliminary results; not CAD/CAE/DFM certification.", "results":history},ensure_ascii=False,indent=2),encoding="utf-8")
                    print("Relatório:",path); continue
                if query=="/tools":
                    for t in tools: print(t.name, json.dumps(t.inputSchema,ensure_ascii=False))
                    continue
                try:
                    if query.startswith("/call "):
                        pieces=query.split(" ",2)
                        plan={"tool":pieces[1],"arguments":json.loads(pieces[2]) if len(pieces)==3 else {}}
                    else:
                        plan=await asyncio.to_thread(route,query,tools)
                    name=plan.get("tool")
                    args=plan.get("arguments",{})
                    if not name:
                        print(plan.get("message") or "Informe os dados necessários."); continue
                    if name not in names or not isinstance(args,dict):
                        print("Comando inválido; confira /tools."); continue
                    print("Proposta:",json.dumps({"tool":name,"arguments":args},ensure_ascii=False))
                    approval=(await asyncio.to_thread(input,"Executar? [s/N] ")).strip().lower()
                    if approval!="s": continue
                    result=await session.call_tool(name,args)
                    history.append({"tool":name,"arguments":args,"is_error":result.isError,
                                    "result":result.structuredContent if result.structuredContent is not None else [getattr(c,"text",str(c)) for c in result.content]})
                    print("ERRO:" if result.isError else "Resultado:")
                    if result.structuredContent is not None:
                        print(json.dumps(result.structuredContent,ensure_ascii=False,indent=2))
                    else:
                        for c in result.content:
                            print(getattr(c,"text",str(c)))
                except Exception as e:
                    print("Falha:",str(e),"| Use /call para testar sem LLM; verifique o Ollama.")
if __name__=="__main__":
    asyncio.run(main())
