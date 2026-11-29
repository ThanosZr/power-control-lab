"""Loopback T014 assembly demo, sharing T011 atomic commands and cancellation."""
import argparse

from experiments.cad_t011.server import Server as Base, STATIC
from experiments.cad_t014.assembly import Assembly

PREFIX='/experiments/cad_t014/'


class Server(Base):
    static={k:v for k,v in STATIC.items() if k.endswith('/cad_t006/geometry.mjs')}
    static[PREFIX]=('experiments/cad_t014/index.html','text/html; charset=utf-8')
    static.update({PREFIX+name:('experiments/cad_t014/'+name,'text/javascript')
                   for name in ('app.mjs','scene.mjs','renderer.mjs')})

    def __init__(self,address,history=None):
        super().__init__(address,Assembly() if history is None else history)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port',type=int,default=8774)
    args=parser.parse_args()
    with Server(('127.0.0.1',args.port)) as server:
        print(f'http://127.0.0.1:{server.server_port}{PREFIX}',flush=True)
        try: server.serve_forever()
        except KeyboardInterrupt: pass
