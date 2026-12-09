from mininet.topo import Topo
from mininet.net import Mininet
from mininet.node import OVSSwitch, RemoteController
from mininet.link import TCLink
from mininet.log import setLogLevel


class FatTreeTopo(Topo):
    def build(self, k=4):
        pods = k
        core_switches = []
        agg_switches = []
        edge_switches = []
        hosts = []

        # 1. Switches Core: (k/2)^2 switches
        num_core = (k // 2) ** 2
        for i in range(1, num_core + 1):
            c = self.addSwitch(f"c{i}", cls=OVSSwitch, protocols="OpenFlow13")
            core_switches.append(c)

        # 2. Pods: Aggregation, Edge e Hosts
        for p in range(pods):
            pod_agg = []
            pod_edge = []

            # Switches de Agregação por pod: k/2
            for a in range(1, (k // 2) + 1):
                agg = self.addSwitch(f"a{p}_{a}", cls=OVSSwitch, protocols="OpenFlow13")
                pod_agg.append(agg)
                agg_switches.append(agg)

            # Switches de Borda (Edge) por pod: k/2
            for e in range(1, (k // 2) + 1):
                edge = self.addSwitch(f"e{p}_{e}", cls=OVSSwitch, protocols="OpenFlow13")
                pod_edge.append(edge)
                edge_switches.append(edge)

                # Hosts por switch Edge: k/2
                for h in range(1, (k // 2) + 1):
                    host = self.addHost(f"h{p}_{e}_{h}")
                    hosts.append(host)
                    self.addLink(edge, host, cls=TCLink)

            # Enlaces intra-pod entre Edge e Aggregation (malha completa bipartida no pod)
            for edge in pod_edge:
                for agg in pod_agg:
                    self.addLink(edge, agg, cls=TCLink)

        # 3. Enlaces entre Aggregation e Core
        for p in range(pods):
            for a_idx, agg in enumerate(pod_agg := [s for s in agg_switches if s.startswith(f"a{p}_")]):
                for c_idx in range(k // 2):
                    core_idx = a_idx * (k // 2) + c_idx
                    self.addLink(agg, core_switches[core_idx], cls=TCLink)


def run():
    topo = FatTreeTopo(k=4)
    net = Mininet(
        topo=topo,
        controller=lambda name: RemoteController(name, ip="127.0.0.1", port=6653),
        switch=OVSSwitch,
        link=TCLink,
        autoSetMacs=True,
    )
    net.start()
    print("Topologia Fat-Tree iniciada. Use 'net' e 'links' no CLI.")
    net.stop()


if __name__ == "__main__":
    setLogLevel("info")
    run()