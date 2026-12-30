import json, sys, urllib.request, websocket

def tabs():
    return json.loads(urllib.request.urlopen("http://127.0.0.1:9222/json/list").read())

def evaluate(tab, expr):
    ws = websocket.create_connection(tab["webSocketDebuggerUrl"], timeout=20)
    ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                        "params": {"expression": expr, "returnByValue": True, "awaitPromise": True}}))
    while True:
        msg = json.loads(ws.recv())
        if msg.get("id") == 1:
            ws.close()
            res = msg.get("result", {}).get("result", {})
            if "exceptionDetails" in msg.get("result", {}):
                return {"error": str(msg["result"]["exceptionDetails"])[:400]}
            return res.get("value")

match = sys.argv[1]
expr = sys.stdin.read()
tab = next((t for t in tabs() if t.get("type") == "page" and match in (t.get("url") or "")), None)
print(json.dumps(evaluate(tab, expr) if tab else {"error": "no tab"}, ensure_ascii=False)[:10000])
