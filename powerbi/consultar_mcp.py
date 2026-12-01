"""Cliente de diagnóstico para el MCP Power BI configurado por el usuario.

Usa su transporte stdio y sus opciones readonly. Sin parámetros lista las
herramientas. --lote archivo.json ejecuta consultas declaradas en ese lote.
"""
import argparse
import json
import queue
import subprocess
import threading
import tomllib
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'calidad/powerbi_predial'


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--lote');args=parser.parse_args()
    config=tomllib.loads((Path.home()/'.codex/config.toml').read_text(encoding='utf-8'))
    server=config['mcp_servers']['powerbi-modeling-mcp']
    assert '--readonly' in server['args'], 'Conservar configuración de solo lectura'
    messages=queue.Queue()
    with (OUT/'MCP_stderr.log').open('w',encoding='utf-8') as errors:
        proc=subprocess.Popen([server['command'],*server['args']],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                              stderr=errors,text=True,encoding='utf-8',bufsize=1)
        def receive():
            for line in proc.stdout:
                try:messages.put(json.loads(line))
                except json.JSONDecodeError:pass
        threading.Thread(target=receive,daemon=True).start()
        counter=0
        def request(method,params):
            nonlocal counter
            counter+=1;ident=counter
            proc.stdin.write(json.dumps({'jsonrpc':'2.0','id':ident,'method':method,'params':params})+'\n');proc.stdin.flush()
            while True:
                response=messages.get(timeout=90)
                if response.get('id')==ident:
                    if 'error' in response:raise RuntimeError(response['error'])
                    return response['result']
        try:
            init=request('initialize',{'protocolVersion':'2024-11-05','capabilities':{},'clientInfo':{'name':'Codex revisión predial','version':'1.0'}})
            proc.stdin.write(json.dumps({'jsonrpc':'2.0','method':'notifications/initialized'})+'\n');proc.stdin.flush()
            inventory=request('tools/list',{})
            (OUT/'MCP_herramientas.json').write_text(json.dumps(inventory,ensure_ascii=False,indent=2),encoding='utf-8')
            print(json.dumps({'servidor':init.get('serverInfo'),'herramientas':[{'name':t['name'],'campos':list(t.get('inputSchema',{}).get('properties',{}))} for t in inventory['tools']]},ensure_ascii=False),flush=True)
            if args.lote:
                results=[]
                for call in json.loads(Path(args.lote).read_text(encoding='utf-8-sig')):
                    result=request('tools/call',call)
                    results.append({'llamada':call,'resultado':result})
                    print(json.dumps(result,ensure_ascii=False)[:9000],flush=True)
                (OUT/'MCP_consultas.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
        finally:
            proc.terminate()


if __name__=='__main__':main()
