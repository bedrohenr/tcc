from src.infraestrutura.mininet.topo.topologia import ArvoreTopo
from src.utils.temp.teste_fattree.fattree_topo_static import FatTreeTopo

from src.infraestrutura import Infraestrutura
from src.monitoramento import Monitoramento

from src.utils.topologiaDict import test_topology_dict

from src.utils.env import env
from src.utils.flags import flags

if __name__ == '__main__':
    topo = ArvoreTopo()
    # topo = FatTreeTopo()
    # test_topology_dict(topo)
    # exit()

    # Monitoramento executara o main em subprocesso com esta flag -c
    if(flags.coleta == True):
        monitoramento = Monitoramento(topo)
        monitoramento.start()
        exit()

    try:
        # Monitoramento    
        monitoramento = Monitoramento(topo)
        monitoramento.startProcess()

        # Infraestrutura
        infraestrutura = Infraestrutura(topo, flags.test)
        infraestrutura.up()
    except KeyboardInterrupt:
        print("\n[!] Simulação interrompida pelo usuário.")
    finally:
        print('fim')
        monitoramento.endProcess()
