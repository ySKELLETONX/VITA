"""Proxy TCP com latência, jitter e perda simulados, para ensaiar a ponte em rede ruim.

Uso: python tools/netsim.py --listen 7900 --to 127.0.0.1:7788 --delay 80 --jitter 30 --loss 2
Sobre TCP, um pacote perdido não some: atrasa tudo o que vem depois até a retransmissão. Por isso
a perda é uma parada de --rto ms (padrão 250) na direção afetada. Sentidos independentes.
"""
import argparse
import asyncio
import random
import time


class Link:
    """Fila de uma direção: entrega em ordem, nunca antes do prazo do pedaço anterior."""

    def __init__(self, a, rng):
        self.a, self.rng, self.ready = a, rng, 0.0
        self.bytes = self.chunks = self.stalls = 0

    def due(self, now):
        wait = max(0.0, self.a.delay + self.rng.uniform(-self.a.jitter, self.a.jitter)) / 1000
        if self.rng.random() * 100 < self.a.loss:
            wait += self.a.rto / 1000
            self.stalls += 1
        self.ready = max(self.ready, now + wait)
        return self.ready


async def pump(reader, writer, link):
    q = asyncio.Queue()

    async def deliver():
        while (item := await q.get()) is not None:
            at, data = item
            await asyncio.sleep(max(0.0, at - time.monotonic()))
            writer.write(data)
            await writer.drain()
        if writer.can_write_eof():
            writer.write_eof()

    task = asyncio.create_task(deliver())
    try:
        while data := await reader.read(65536):
            link.bytes += len(data)
            link.chunks += 1
            q.put_nowait((link.due(time.monotonic()), data))
        q.put_nowait(None)
        await task
    except (ConnectionError, OSError):
        task.cancel()


async def serve(a, ready=None):
    host, _, port = a.to.rpartition(":")
    rng = random.Random(a.seed)
    links = []

    async def client(reader, writer):
        try:
            up_reader, up_writer = await asyncio.open_connection(host, int(port))
        except OSError:
            writer.close()
            return
        up, down = Link(a, rng), Link(a, rng)
        links.append((up, down))
        await asyncio.gather(pump(reader, up_writer, up), pump(up_reader, writer, down))
        for w in (writer, up_writer):
            w.close()
        print(f"conexao: subida {up.bytes} B/{up.chunks}, {up.stalls} paradas; descida {down.bytes} B/{down.chunks}, {down.stalls} paradas",
              flush=True)

    server = await asyncio.start_server(client, "127.0.0.1", a.listen)
    if ready:
        ready.set_result(server.sockets[0].getsockname()[1])
    async with server:
        await server.serve_forever()


def arguments(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--listen", type=int, required=True)
    ap.add_argument("--to", required=True)
    ap.add_argument("--delay", type=float, default=0, help="ms em cada sentido")
    ap.add_argument("--jitter", type=float, default=0, help="ms, para mais ou para menos")
    ap.add_argument("--loss", type=float, default=0, help="%% dos pedaços")
    ap.add_argument("--rto", type=float, default=250, help="ms parados por perda")
    ap.add_argument("--seed", type=int)
    return ap.parse_args(argv)


if __name__ == "__main__":
    try:
        asyncio.run(serve(arguments()))
    except KeyboardInterrupt:
        pass
