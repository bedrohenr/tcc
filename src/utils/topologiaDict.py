def get_topology_dictionary(topo):
    """
    Instancia a ArvoreTopo e mapeia automaticamente as portas dos switches 
    para as tags source e target exigidas pelo Mapgl.
    """
    # topo = ArvoreTopo()
    topo.build()
    
    topology_map = {}
    port_counters = {} # Controla o incremento de portas por switch no Mininet

    # print(topo.links(withKeys=True, withInfo=True))

    # links_sem_duplicados = list(dict.fromkeys(topo.links(withKeys=False)))
    # print(links_sem_duplicados)

    # Itera sobre todos os links criados na sua árvore
    for node1, node2, key in topo.links(withKeys=True):
        # pula tuplas duplicadas
        # O mininet faz links bidirecionais, portanto o topo.links() vem com enlaces duplicados com key = 1 ou 2
        if key == 2:
            continue

        # Descobre os metadados dos nós (se é switch ou host)
        n1_info = topo.nodeInfo(node1)
        n2_info = topo.nodeInfo(node2)
        
        # print(n1_info)
        # print(n2_info)
        is_n1_switch = n1_info.get('isSwitch')
        is_n2_switch = n2_info.get('isSwitch')

        # Se node1 é switch, incrementa a porta dele e mapeia o destino
        if is_n1_switch:
            # converte o DPID do switch no Mininet para decimal ('0000000000000001' -> 1)
            dpid1 = int(n1_info.get('dpid'))
            port_counters.setdefault(dpid1, 0)
            port_counters[dpid1] += 1
            p1 = port_counters[dpid1]

            topology_map.setdefault(dpid1, {})[p1] = {
                "source": node1,
                "target": node2
            }

        # Se node2 é switch, faz o mesmo inverso (pois o link é bidirecional no Mininet)
        if is_n2_switch:
            dpid2 = int(n2_info.get('dpid'))
            port_counters.setdefault(dpid2, 0)
            port_counters[dpid2] += 1
            p2 = port_counters[dpid2]

            topology_map.setdefault(dpid2, {})[p2] = {
                "source": node2,
                "target": node1
            }

    return topology_map

def show_topology_dictionary(topology_dict):
    import pprint
    print("Dicionário Gerado Automaticamente da Topologia:")
    pprint.pprint(topology_dict)

def test_topology_dict(topo):
    topology_dict = get_topology_dictionary(topo)
    show_topology_dictionary(topology_dict)