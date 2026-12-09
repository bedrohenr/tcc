"""Gerador de topologia fat-tree (Al-Fares et al., 2008) para NetworkX/Mininet.

Constrói uma fat-tree k-ária em :mod:`networkx` e traduz o grafo resultante
para primitivas do Mininet (switches, hosts e links com QoS).
"""

from functools import partial
import logging
from dataclasses import dataclass
from typing import Optional

import networkx as nx

from mininet.cli import CLI
from mininet.link import TCLink
from mininet.log import info, setLogLevel
from mininet.net import Mininet
from mininet.node import OVSSwitch, RemoteController
from mininet.topo import Topo

logger = logging.getLogger(__name__)

# Parâmetros padrão de QoS aplicados a links sem atributos explícitos.
DEFAULT_BANDWIDTH_MBPS: int = 10
DEFAULT_DELAY: str = "5ms"
DEFAULT_LOSS_PCT: float = 0.0


@dataclass(frozen=True)
class LinkQoS:
    """Atributos de QoS padrão para links."""

    bandwidth: int = DEFAULT_BANDWIDTH_MBPS
    delay: str = DEFAULT_DELAY
    loss: float = DEFAULT_LOSS_PCT


class FatTreeTopology(Topo):
    """Topologia fat-tree k-ária com utilitários de tradução para Mininet.

    Parameters
    ----------
    k:
        Número de portas por switch (e, portanto, número de pods).
        Deve ser um inteiro par maior ou igual a 2 (valor típico: ``4``).
    qos:
        Atributos de QoS usados quando um link não traz os seus próprios.
    """

    ACCESS_SWITCH = "P{pod}_swAc{index}"
    AGGREGATION_SWITCH = "P{pod}_swAg{index}"
    CORE_SWITCH = "swCo{index}"
    HOST = "P{pod}_Host{index}" 

    def __init__(self, k: int = 4, qos: Optional[LinkQoS] = None) -> None:
        super().__init__()
        if k < 2 or k % 2 != 0:
            raise ValueError(f"k deve ser um inteiro par >= 2, recebido: {k}")
        self.k = k
        self.qos = qos or LinkQoS()
        self.graph: nx.Graph = nx.Graph()

    # ------------------------------------------------------------------ #
    # Construção do grafo
    # ------------------------------------------------------------------ #
    def build_graph(self) -> nx.Graph:
        """Popula e retorna o grafo NetworkX que descreve a fat-tree."""
        self._connect_hosts_to_access()
        self._connect_aggregation_to_access()
        self._connect_core_to_aggregation()
        return self.graph

    def _connect_hosts_to_access(self) -> None:
        half = self.k // 2
        for pod in range(1, self.k + 1):
            for access_idx in range(1, half + 1):
                access = self.ACCESS_SWITCH.format(pod=pod, index=access_idx)
                first_host = 1 + half * (access_idx - 1)
                for host_idx in range(first_host, first_host + half):
                    host = self.HOST.format(pod=pod, index=host_idx)
                    self.graph.add_edge(access, host)

    def _connect_aggregation_to_access(self) -> None:
        half = self.k // 2
        for pod in range(1, self.k + 1):
            for agg_idx in range(1, half + 1):
                aggregation = self.AGGREGATION_SWITCH.format(pod=pod, index=agg_idx)
                for access_idx in range(1, half + 1):
                    access = self.ACCESS_SWITCH.format(pod=pod, index=access_idx)
                    self.graph.add_edge(aggregation, access)

    def _connect_core_to_aggregation(self) -> None:
        """Liga switches de agregação aos de core respeitando o limite de grau.

        A ordem dos laços é intencional (agg mais externo, pod, core mais
        interno) e determina a topologia resultante: cada switch de agregação
        ``j`` conecta-se aos cores ``[j*(k/2) ... j*(k/2) + k/2)``.
        """
        k = self.k
        half = k // 2
        core_count = half * half
        for agg_idx in range(1, half + 1):
            for pod in range(1, k + 1):
                aggregation = self.AGGREGATION_SWITCH.format(pod=pod, index=agg_idx)
                for core_idx in range(1, core_count + 1):
                    core = self.CORE_SWITCH.format(index=core_idx)
                    self.graph.add_node(core)  # garante nó mesmo sem aresta
                    if (self.graph.degree(aggregation) < k
                            and self.graph.degree(core) < k):
                        self.graph.add_edge(aggregation, core)

    # ------------------------------------------------------------------ #
    # Classificação de nós
    # ------------------------------------------------------------------ #
    def switches(self) -> list[str]:
        """Retorna a lista ordenada de nomes de switches do grafo."""
        return sorted(n for n in self.graph.nodes if "sw" in n)

    def hosts(self) -> list[str]:
        """Retorna a lista ordenada de nomes de servidores (hosts) do grafo."""
        return sorted(n for n in self.graph.nodes if "Host" in n)

    # ------------------------------------------------------------------ #
    # Tradução para Mininet (injeção de dependências)
    # ------------------------------------------------------------------ #
    def build_topoloy(
        self,
    ) -> None:
        """
        Traduz o grafo para primitivas do Mininet.
        """
        for switch in self.switches():
            logger.info("Adicionando switch: %s", switch)
            self.addSwitch(switch)

        for host in self.hosts():
            logger.info("Adicionando host: %s", host)
            self.addHost(host)

        for u, v, data in self.graph.edges(data=True):
            bw = data.get("bw", self.qos.bandwidth)
            delay = data.get("delay", self.qos.delay)
            loss = data.get("loss", self.qos.loss)
            logger.info(
                "Adicionando link %s <-> %s (bw=%s Mbps, delay=%s, loss=%s%%)",
                u, v, bw, delay, loss,
            )
            self.addLink(u, v, bw=bw, delay=delay, loss=loss)


# ---------------------------------------------------------------------- #
# Exemplo de uso
# ---------------------------------------------------------------------- #
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    topo = FatTreeTopology(k=4)
    graph = topo.build_graph()
    print(f"Grafo gerado: {graph.number_of_nodes()} nós, "
          f"{graph.number_of_edges()} arestas")

    # topo.build_topoloy()

    # controller = partial(
    #         RemoteController,
    #         ip='127.0.0.1',
    #         port=6653
    #     )

    # switchVersion =  partial(
    #         OVSSwitch, 
    #         protocols='OpenFlow13'
    #     )

    # net = Mininet(
    #     topo=topo,
    #     link=TCLink,
    #     controller=controller,
    #     switch=switchVersion,
    # )
    # net.start()
    # # Configura os switches para funcionarem como switches L2 comuns (sem controlador SDN)
    # # for sw in net.switches:
    # #     print(f"Switch: {sw}")
    # #     sw.cmd("ovs-vsctl set-fail-mode", sw.name, "standalone")

    # # info("\n--- 1. Testando conectividade entre todos os hosts (pingAll) ---\n")
    # # net.pingAll()
    
    # info("\n--- 3. Abrindo CLI interativa (digite 'exit' para encerrar) ---\n")
    # CLI(net)

    # # Encerra e limpa as interfaces virtuais da rede
    # net.stop()