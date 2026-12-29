import asyncio, base64, hashlib, struct
from backend.main import app
HOST, PORT, WS_GUID = "127.0.0.1", 8000, b"258EAFA5-E914-47DA-95CA-C5AB0DC85B11"

async def handle_client(reader, writer):
    try: raw_head = await reader.readuntil(b"\r\n\r\n")
    except Exception: writer.close(); return
    lines = raw_head.decode("latin1").split("\r\n")
    method, target, _ = lines[0].split(" ", 2)
    path, _, query = target.partition("?")
    headers, hdr_dict = [], {}
    for line in lines[1:]:
        if ": " in line:
            k, v = line.split(": ", 1)
            headers.append((k.lower().encode(), v.encode())); hdr_dict[k.lower()] = v
    if hdr_dict.get("upgrade", "").lower() == "websocket":
        accept = base64.b64encode(hashlib.sha1(hdr_dict["sec-websocket-key"].encode() + WS_GUID).digest()).decode()
        writer.write(f"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {accept}\r\n\r\n".encode())
        await writer.drain()
        in_q, out_q = asyncio.Queue(), asyncio.Queue()
        await in_q.put({"type": "websocket.connect"})
        async def ws_r():
            try:
                while True:
                    h = await reader.readexactly(2)
                    op, m, ln = h[0] & 0x0F, (h[1] & 0x80) != 0, h[1] & 0x7F
                    if ln == 126: ln = struct.unpack("!H", await reader.readexactly(2))[0]
                    elif ln == 127: ln = struct.unpack("!Q", await reader.readexactly(8))[0]
                    mask = await reader.readexactly(4) if m else b"\x00\x00\x00\x00"
                    data = bytearray(await reader.readexactly(ln))
                    if m:
                        for i in range(ln): data[i] ^= mask[i % 4]
                    if op == 8: await in_q.put({"type": "websocket.disconnect", "code": 1000}); break
                    elif op == 1: await in_q.put({"type": "websocket.receive", "text": data.decode("utf-8")})
                    elif op == 2: await in_q.put({"type": "websocket.receive", "bytes": bytes(data)})
            except Exception: await in_q.put({"type": "websocket.disconnect", "code": 1006})
        async def ws_w():
            while True:
                msg = await out_q.get()
                if msg["type"] == "websocket.send":
                    is_t = msg.get("text") is not None
                    p = msg["text"].encode("utf-8") if is_t else msg.get("bytes", b"")
                    op, n = (0x81 if is_t else 0x82), len(p)
                    f = (bytes([op, n]) if n < 126 else (struct.pack("!BBH", op, 126, n) if n < 65536 else struct.pack("!BBQ", op, 127, n))) + p
                    writer.write(f); await writer.drain()
                elif msg["type"] == "websocket.close": writer.close(); break
        scope = {"type": "websocket", "asgi": {"version": "3.0"}, "scheme": "ws", "path": path, "query_string": query.encode(), "headers": headers}
        await asyncio.gather(app(scope, in_q.get, out_q.put), ws_r(), ws_w(), return_exceptions=True); return
    clen = int(hdr_dict.get("content-length", "0"))
    body = await reader.readexactly(clen) if clen > 0 else b""
    sent = False
    async def recv():
        nonlocal sent
        if not sent: sent = True; return {"type": "http.request", "body": body, "more_body": False}
        return {"type": "http.disconnect"}
    st, rh, rb = 200, [], bytearray()
    async def send(msg):
        nonlocal st, rh
        if msg["type"] == "http.response.start": st, rh = msg["status"], msg.get("headers", [])
        elif msg["type"] == "http.response.body": rb.extend(msg.get("body", b""))
    scope = {"type": "http", "asgi": {"version": "3.0"}, "method": method, "scheme": "http", "path": path, "query_string": query.encode(), "headers": headers}
    await app(scope, recv, send)
    hs = f"HTTP/1.1 {st} OK\r\n" + "".join(f"{k.decode()}: {v.decode()}\r\n" for k, v in rh if k.lower() != b"content-length") + f"Content-Length: {len(rb)}\r\nConnection: close\r\n\r\n"
    writer.write(hs.encode("latin1") + bytes(rb)); await writer.drain(); writer.close()

async def main():
    srv = await asyncio.start_server(handle_client, HOST, PORT)
    print(f"Backend running on http://{HOST}:{PORT}")
    async with srv: await srv.serve_forever()

asyncio.run(main())
