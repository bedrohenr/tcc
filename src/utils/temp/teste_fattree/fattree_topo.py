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
        k = K
        edge, agg, core = {}, {}, {}

        for p in range(k):
            for e in range(k // 2):
                edge[(p, e)] = self.addSwitch(
                    'e%d%d' % (p, e), dpid='%016x' % make_dpid(1, p, e))
            for a in range(k // 2):
                agg[(p, a)] = self.addSwitch(
                    'a%d%d' % (p, a), dpid='%016x' % make_dpid(2, p, a))
        for i in range(k // 2):
            for j in range(k // 2):
                core[(i, j)] = self.addSwitch(
                    'c%d%d' % (i, j), dpid='%016x' % make_dpid(3, i, j))

        # hosts -> edge  (sub-rede /8: tudo on-link, ARP proxy responde)
        for p in range(k):
            for e in range(k // 2):
                for h in range(1, k // 2 + 1):
                    ip  = '10.%d.%d.%d/8' % (p, e, h)
                    mac = '00:00:00:%02x:%02x:%02x' % (p, e, h)
                    self.addHost('h%d%d%d' % (p, e, h), ip=ip, mac=mac,
                                 defaultRoute=None)
                    self.addLink('h%d%d%d' % (p, e, h), edge[(p, e)])

        # edge -> agg  (portas 1..k/2 = hosts, k/2+1..k = aggs)
        for p in range(k):
            for e in range(k // 2):
                for a in range(k // 2):
                    self.addLink(edge[(p, e)], agg[(p, a)])

        # agg -> core  (portas 1..k/2 = edges, k/2+1..k = cores)
        for p in range(k):
            for a in range(k // 2):
                for j in range(k // 2):
                    self.addLink(agg[(p, a)], core[(a, j)])


def run(k):
    global K
    K = k
    # REMOTE_CONTROLLER_IP = "192.168.0.196"
    REMOTE_CONTROLLER_IP = "127.0.0.1"
    topo = FatTreeTopo()

    ovs13switch = partial(
            OVSSwitch, 
            protocols="OpenFlow13"
        )
    net = Mininet(topo=topo, switch=ovs13switch, controller=None,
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