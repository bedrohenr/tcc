from src.infraestrutura.mininet.topo.topologia import ArvoreTopo
from src.infraestrutura.mininet import MininetExt
from src.infraestrutura.ryu import Ryu

class Infraestrutura():
    def __init__(self, topo, test_mode):
        self.topo = topo
        self.test_mode = test_mode

    def up(self):
        ryu = Ryu()
        mininet = MininetExt(self.topo, self.test_mode)

        mininet.clean()

        try:
            ryu.start()
            mininet.start()

        finally:
            ryu.end()