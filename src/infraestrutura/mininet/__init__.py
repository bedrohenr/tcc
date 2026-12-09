#!/usr/bin/env python3
from time import sleep
from functools import partial
from random import uniform, randint, sample, choice 

from mininet.util import custom
from mininet.node import CPULimitedHost
from mininet.link import TCLink
from mininet.net import Mininet
from mininet.clean import Cleanup
from mininet.node import RemoteController, OVSSwitch
from mininet.cli import CLI
from mininet.log import info

from src.utils.env import env

class MininetExt():
    BANDWIDTH = int(env["MN_BANDWIDTH"])

    RYU_IP = env["RYU_IP"]
    RYU_PORT = int(env["RYU_PORT"])

    # Configs Ryu
    # RYU_IP='127.0.0.1'
    # RYU_PORT=6653

    # Config Switch
    OVS13_PROTOCOL='OpenFlow13'

    def __init__(self, topo, test_mode):
        self.topology = topo
        self.test_mode = test_mode

    def getRyu(self):
        # Configuração do controlador Ryu
        return partial(
            RemoteController,
            ip=self.RYU_IP,
            port=self.RYU_PORT
        )
    
    def getSwitchConfig(self):
        # Configura o switch para usar sempre o OpenFlow 1.3
        return partial(
            OVSSwitch, 
            protocols=self.OVS13_PROTOCOL
        )

    def start(self):
        # Configuração do controlador Ryu na porta 6653
        ryuController = self.getRyu()
        
        # Configura o switch para usar sempre o OpenFlow 1.3
        ovs13Switch = self.getSwitchConfig()

        link = custom(TCLink, bw=self.BANDWIDTH, max_queue_size=50)
        # host = custom(CPULimitedHost, cpu=4)

        net = Mininet(
            topo = self.topology,
            controller = ryuController,
            switch = ovs13Switch,
            # host = host,
            link = link
        )

        info('[*] Iniciando o Mininet \n\n')
        net.start()

        if(self.test_mode == True):
            CLI(net)
            net.pingAll()
        else:
            self.simularTrafego(net)

        info('[*] Finalizando o Mininet \n')
        net.stop()

    def simularTrafego(self, net):
        info('[*] Iniciando geração de tráfego')
        hosts = net.hosts

        # Constantes para comunicacao de todos para todos (hosts)
        PORT = int(env["MN_IPERF_PORT"])
        MIN_DATA_SIZE = int(env["MN_IPERF_MIN_DATA_SIZE"])
        MAX_DATA_SIZE = int(env["MN_IPERF_MAX_DATA_SIZE"])
        PAUSA_MIN = float(env["MN_IPERF_PAUSA_MIN"])
        PAUSA_MAX = float(env["MN_IPERF_PAUSA_MAX"])
        MIN_BW = int(env["MN_IPERF_BANDWIDTH_MIN"])               
        MAX_BW = int(env["MN_IPERF_BANDWIDTH_MAX"])
        # BANDWIDTHS = [
        #     '100k', '200k', '300k', '400k', '500k', '600k', '700k', '800k', '900k',
        #     '1M',   '2M',   '3M',   '4M',   '5M'
        # ]

        print("[*] Subindo servidores iperf em background em todos os hosts...")
        for h in hosts:
            h.cmd(f"iperf -s -p {PORT} -u > /dev/null &")

        print("[*] Servidores iperf prontos")
        sleep(1)
            
        try:
            while True:
                # Randomiza os hosts a serem escolhidos (Origem != Destino)
                origem, destino = sample(hosts, 2)

                # Randomiza o tamanho dos dados (bytes)
                data_size = randint(MIN_DATA_SIZE, MAX_DATA_SIZE)
                
                # Randomiza o intervalo de pausa
                pausa = uniform(PAUSA_MIN, PAUSA_MAX)

                bandwidth = randint(MIN_BW, MAX_BW)

                # Dispara o cliente iperf em background (&)
                cmd = f"iperf -c {destino.IP()} -p {PORT} -n {data_size} -u -b {bandwidth} -y c > /dev/null 2>&1 &"
                origem.cmd(cmd)

                print(f"[++] {origem.name} ({origem.IP()}) -> {destino.name} ({destino.IP()}) | {data_size / 1e6:.2f} MB @ {self.formatBw(bandwidth)}")

                # Aguardando o tempo aleatorio
                sleep(pausa)

        except KeyboardInterrupt:
            print("\n[!] Geração de tráfego interrompida pelo usuário.")
            print("\n[-] Fim da geração de tráfego.")
        finally:
            print("[*] Encerrando processos iperf nos hosts...")
            for h in hosts:
                h.cmd('killall -9 iperf > /dev/null 2>&1')

    def formatBw(self, bps):
        """Converte um valor em bps para uma string legível em kbps ou Mbps."""
        if bps >= 1_000_000:
            # Formata em Mbps se for maior ou igual a 1 milhão
            val = bps / 1_000_000
            return f"{val:.2f} Mbps".rstrip('0').rstrip('.')
        elif bps >= 1_000:
            # Formata em kbps se for maior ou igual a mil
            val = bps / 1_000
            return f"{val:.1f} kbps".rstrip('0').rstrip('.')
        return f"{int(bps)} bps"

    def clean(self):
        info('[*] Limpando residuos de execuções anteriores')
        Cleanup.cleanup()
        