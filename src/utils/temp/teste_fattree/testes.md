# Como executar

## Terminal 1 — controlador (K deve casar com --k do Mininet)
export FATTREE_K=4
ryu-manager fattree_controller.py

## Terminal 2 — topologia
sudo python3 fattree_topo.py --k 4

# Testes sugeridos

## Dentro do CLI do Mininet:

### 1) Conectividade
mininet> h001 ping -c 3 h002          # intra-edge
mininet> h001 ping -c 3 h012          # intra-pod, inter-edge (via agg)
mininet> h001 ping -c 3 h312          # inter-pod (via core)

### 2) Proxy ARP — primeiro ping resolve via controlador; tcpdump no host:
mininet> h001 tcpdump -i h001-eth0 -c 2 arp &
mininet> h001 ping -c 1 h312

### 3) ECMP — observar dois fluxos iperf irem por caminhos diferentes:
mininet> h001 iperf -s & 
mininet> h002 iperf -s &
mininet> h312 iperf -c h001 -t 3 &
mininet> h312 iperf -c h002 -t 3
mininet> dpctl dump-groups dp:0003000000000000   # ver buckets
mininet> dpctl dump-flows

### 4) Recuperação de falha — derrubar um uplink:
mininet> h001 ping -c 5 h312
mininet> link e00 a00 down            # derubar o link entre o sw e00 e o sw a00
mininet> h001 ping -c 5 h312          # deve continuar OK (outro agg)
mininet> link e00 a00 up              # subir o link entre o sw e00 e o sw a00
mininet> h001 ping -c 5 h312

### 5) Isolamento — derrubar a única porta do host:
mininet> h002 ping -c 2 10.0.0.1
mininet> link h001 e00 down           # derubar o link entre o host h001 e o sw e00
mininet> h002 ping -c 2 10.0.0.1      # falha esperada (rota /32 virou drop)
mininet> link h001 e00 up             # derubar o link entre o host h001 e o sw e00