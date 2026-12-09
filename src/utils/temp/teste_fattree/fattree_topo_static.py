# fattree_topo.py
from functools import partial
import argparse, os
from mininet.topo import Topo
from mininet.net import Mininet
from mininet.node import OVSSwitch, RemoteController
from mininet.cli import CLI
from mininet.log import setLogLevel, info

K = 4  # sobrescrito por --k

def make_dpid(role, a, b):
    return (role << 48) | (a << 32) | (b << 16)

class FatTreeTopo(Topo):
    def build(self):
        # 1. Switches Edge (role = 1)
        e00 = self.addSwitch('e00', dpid='0001000000000000')
        e01 = self.addSwitch('e01', dpid='0001000000010000')
        e10 = self.addSwitch('e10', dpid='0001000100000000')
        e11 = self.addSwitch('e11', dpid='0001000100010000')
        e20 = self.addSwitch('e20', dpid='0001000200000000')
        e21 = self.addSwitch('e21', dpid='0001000200010000')
        e30 = self.addSwitch('e30', dpid='0001000300000000')
        e31 = self.addSwitch('e31', dpid='0001000300010000')

        # 2. Switches Aggregation (role = 2)
        a00 = self.addSwitch('a00', dpid='0002000000000000')
        a01 = self.addSwitch('a01', dpid='0002000000010000')
        a10 = self.addSwitch('a10', dpid='0002000100000000')
        a11 = self.addSwitch('a11', dpid='0002000100010000')
        a20 = self.addSwitch('a20', dpid='0002000200000000')
        a21 = self.addSwitch('a21', dpid='0002000200010000')
        a30 = self.addSwitch('a30', dpid='0002000300000000')
        a31 = self.addSwitch('a31', dpid='0002000300010000')

        # 3. Switches Core (role = 3)
        c00 = self.addSwitch('c00', dpid='0003000000000000')
        c01 = self.addSwitch('c01', dpid='0003000000010000')
        c10 = self.addSwitch('c10', dpid='0003000100000000')
        c11 = self.addSwitch('c11', dpid='0003000100010000')

        # 4. Hosts -> Edge
        # Pod 0
        h001 = self.addHost('h001', ip='10.0.0.1/8', mac='00:00:00:00:00:01', defaultRoute=None)
        self.addLink(h001, e00)
        h002 = self.addHost('h002', ip='10.0.0.2/8', mac='00:00:00:00:00:02', defaultRoute=None)
        self.addLink(h002, e00)

        h011 = self.addHost('h011', ip='10.0.1.1/8', mac='00:00:00:00:01:01', defaultRoute=None)
        self.addLink(h011, e01)
        h012 = self.addHost('h012', ip='10.0.1.2/8', mac='00:00:00:00:01:02', defaultRoute=None)
        self.addLink(h012, e01)

        # Pod 1
        h101 = self.addHost('h101', ip='10.1.0.1/8', mac='00:00:00:01:00:01', defaultRoute=None)
        self.addLink(h101, e10)
        h102 = self.addHost('h102', ip='10.1.0.2/8', mac='00:00:00:01:00:02', defaultRoute=None)
        self.addLink(h102, e10)

        h111 = self.addHost('h111', ip='10.1.1.1/8', mac='00:00:00:01:01:01', defaultRoute=None)
        self.addLink(h111, e11)
        h112 = self.addHost('h112', ip='10.1.1.2/8', mac='00:00:00:01:01:02', defaultRoute=None)
        self.addLink(h112, e11)

        # Pod 2
        h201 = self.addHost('h201', ip='10.2.0.1/8', mac='00:00:00:02:00:01', defaultRoute=None)
        self.addLink(h201, e20)
        h202 = self.addHost('h202', ip='10.2.0.2/8', mac='00:00:00:02:00:02', defaultRoute=None)
        self.addLink(h202, e20)

        h211 = self.addHost('h211', ip='10.2.1.1/8', mac='00:00:00:02:01:01', defaultRoute=None)
        self.addLink(h211, e21)
        h212 = self.addHost('h212', ip='10.2.1.2/8', mac='00:00:00:02:01:02', defaultRoute=None)
        self.addLink(h212, e21)

        # Pod 3
        h301 = self.addHost('h301', ip='10.3.0.1/8', mac='00:00:00:03:00:01', defaultRoute=None)
        self.addLink(h301, e30)
        h302 = self.addHost('h302', ip='10.3.0.2/8', mac='00:00:00:03:00:02', defaultRoute=None)
        self.addLink(h302, e30)

        h311 = self.addHost('h311', ip='10.3.1.1/8', mac='00:00:00:03:01:01', defaultRoute=None)
        self.addLink(h311, e31)
        h312 = self.addHost('h312', ip='10.3.1.2/8', mac='00:00:00:03:01:02', defaultRoute=None)
        self.addLink(h312, e31)

        # 5. Edge -> Aggregation
        # Pod 0
        self.addLink(e00, a00)
        self.addLink(e00, a01)
        self.addLink(e01, a00)
        self.addLink(e01, a01)

        # Pod 1
        self.addLink(e10, a10)
        self.addLink(e10, a11)
        self.addLink(e11, a10)
        self.addLink(e11, a11)

        # Pod 2
        self.addLink(e20, a20)
        self.addLink(e20, a21)
        self.addLink(e21, a20)
        self.addLink(e21, a21)

        # Pod 3
        self.addLink(e30, a30)
        self.addLink(e30, a31)
        self.addLink(e31, a30)
        self.addLink(e31, a31)

        # 6. Aggregation -> Core
        # Pod 0
        self.addLink(a00, c00)
        self.addLink(a00, c01)
        self.addLink(a01, c10)
        self.addLink(a01, c11)

        # Pod 1
        self.addLink(a10, c00)
        self.addLink(a10, c01)
        self.addLink(a11, c10)
        self.addLink(a11, c11)

        # Pod 2
        self.addLink(a20, c00)
        self.addLink(a20, c01)
        self.addLink(a21, c10)
        self.addLink(a21, c11)

        # Pod 3
        self.addLink(a30, c00)
        self.addLink(a30, c01)
        self.addLink(a31, c10)
        self.addLink(a31, c11)


def run(k):
    global K
    K = k
    # REMOTE_CONTROLLER_IP = "192.168.0.196"
    REMOTE_CONTROLLER_IP = "127.0.0.1"
    topo = FatTreeTopo()

    net = Mininet(topo=topo, switch=OVSSwitch, controller=None,
                  autoSetMacs=True)
    net.addController('c0', controller=RemoteController, ip=REMOTE_CONTROLLER_IP, port=6653)
    net.start()
    CLI(net)
    net.stop()


if __name__ == '__main__':
    setLogLevel('info')
    ap = argparse.ArgumentParser()
    ap.add_argument('--k', type=int, default=4)
    args = ap.parse_args()
    if args.k % 2 or args.k < 2:
        ap.error("k deve ser par e >= 2")
    ctrl_k = int(os.getenv('FATTREE_K', args.k))
    if ctrl_k != args.k:
        info("*** AVISO: FATTREE_K do controlador (%d) != k da topologia (%d)\n",
             ctrl_k, args.k)
    run(args.k)