# fattree_controller.py
import os
from ryu.base import app_manager
from ryu.controller import ofp_event
from ryu.controller.handler import CONFIG_DISPATCHER, MAIN_DISPATCHER, set_ev_cls
from ryu.ofproto import ofproto_v1_3
from ryu.lib.packet import packet, ethernet, arp

K = int(os.getenv('FATTREE_K', '4'))
assert K % 2 == 0 and K >= 2, "K deve ser par e >= 2"

ROLE_EDGE, ROLE_AGG, ROLE_CORE = 1, 2, 3

PRIO_DEFAULT  = 0
PRIO_ECMP     = 10
PRIO_SPECIFIC = 100


def make_dpid(role, a, b):
    return (role << 48) | (a << 32) | (b << 16)


def parse_dpid(dpid):
    return ((dpid >> 48) & 0xFFFF, (dpid >> 32) & 0xFFFF, (dpid >> 16) & 0xFFFF)


def group_id(dpid):
    role, a, b = parse_dpid(dpid)
    return (role << 20) | (a << 10) | b


class FatTreeController(app_manager.RyuApp):
    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.datapaths      = {}
        self.down_ports     = set()      # (dpid, port)
        self.created_groups = {}         # dpid -> set(gid)

        # mapa IP->MAC conhecido (proxy ARP)
        self.ip_to_mac = {}
        for p in range(K):
            for e in range(K // 2):
                for h in range(1, K // 2 + 1):
                    self.ip_to_mac['10.%d.%d.%d' % (p, e, h)] = \
                        '00:00:00:%02x:%02x:%02x' % (p, e, h)

        self.logger.info("FatTreeController: k=%d, %d hosts",
                         K, len(self.ip_to_mac))

    # ---------- helpers de flow / group ----------
    def _add_flow(self, dp, prio, match, actions):
        p = dp.ofproto_parser
        inst = [p.OFPInstructionActions(dp.ofproto.OFPIT_APPLY_ACTIONS, actions)]
        dp.send_msg(p.OFPFlowMod(datapath=dp, priority=prio,
                                 match=match, instructions=inst))

    def _add_drop(self, dp, prio, match):
        self._add_flow(dp, prio, match, [])   # lista vazia = drop

    def _ensure_group(self, dp, gid, buckets):
        p = dp.ofproto_parser
        known = self.created_groups.setdefault(dp.id, set())
        if not buckets:
            if gid in known:
                dp.send_msg(p.OFPGroupMod(
                    datapath=dp, command=dp.ofproto.OFPGC_DELETE,
                    type_=dp.ofproto.OFPGT_SELECT, group_id=gid))
                known.discard(gid)
            return
        cmd = dp.ofproto.OFPGC_MODIFY if gid in known else dp.ofproto.OFPGC_ADD
        dp.send_msg(p.OFPGroupMod(
            datapath=dp, command=cmd,
            type_=dp.ofproto.OFPGT_SELECT,
            group_id=gid, buckets=buckets))
        known.add(gid)

    def _buckets(self, dp, ports):
        p = dp.ofproto_parser
        return [p.OFPBucket(actions=[p.OFPActionOutput(pt)]) for pt in ports]

    def _up_ports(self, dp, ports):
        return [pt for pt in ports if (dp.id, pt) not in self.down_ports]

    # ---------- handshake ----------
    @set_ev_cls(ofp_event.EventOFPSwitchFeatures, CONFIG_DISPATCHER)
    def switch_features_handler(self, ev):
        dp  = ev.msg.datapath
        ofp = dp.ofproto
        p   = dp.ofproto_parser
        self.datapaths[dp.id]     = dp
        self.created_groups[dp.id] = set()          # reset ao conectar

        # table-miss -> controlador (ARP e pacotes não-IPv4)
        self._add_flow(dp, PRIO_DEFAULT, p.OFPMatch(),
                       [p.OFPActionOutput(ofp.OFPP_CONTROLLER,
                                          ofp.OFPCML_NO_BUFFER)])

        role, a, b = parse_dpid(dp.id)
        if role == ROLE_EDGE:   self._install_edge(dp, a, b)
        elif role == ROLE_AGG:  self._install_agg(dp, a, b)
        elif role == ROLE_CORE: self._install_core(dp, a, b)
        else:                   self.logger.warning("DPID desconhecido: %016x", dp.id)

    # ---------- instalação por papel ----------
    def _install_edge(self, dp, pod, edge):
        p = dp.ofproto_parser
        gid = group_id(dp.id)
        uplinks = self._up_ports(dp, range(K // 2 + 1, K + 1))  # aggs
        self._ensure_group(dp, gid, self._buckets(dp, uplinks))

        # /32 dos hosts locais (ou drop se a porta do host está down)
        for h in range(1, K // 2 + 1):
            ip = '10.%d.%d.%d/32' % (pod, edge, h)
            m  = p.OFPMatch(eth_type=0x0800, ipv4_dst=ip)
            if (dp.id, h) in self.down_ports:
                self._add_drop(dp, PRIO_SPECIFIC, m)
            else:
                self._add_flow(dp, PRIO_SPECIFIC, m, [p.OFPActionOutput(h)])

        # default -> ECMP (aggs do pod)
        self._add_flow(dp, PRIO_ECMP,
                       p.OFPMatch(eth_type=0x0800),
                       [p.OFPActionGroup(group_id=gid)])
        self.logger.info("Edge  pod=%d e=%d dpid=%016x gid=%d uplinks=%s",
                         pod, edge, dp.id, gid, uplinks)

    def _install_agg(self, dp, pod, agg):
        p = dp.ofproto_parser
        gid = group_id(dp.id)
        uplinks = self._up_ports(dp, range(K // 2 + 1, K + 1))  # cores do grupo 'agg'
        self._ensure_group(dp, gid, self._buckets(dp, uplinks))

        # /24 das edges locais (ou drop)
        for e in range(K // 2):
            ip   = '10.%d.%d.0/24' % (pod, e)
            port = e + 1
            m    = p.OFPMatch(eth_type=0x0800, ipv4_dst=ip)
            if (dp.id, port) in self.down_ports:
                self._add_drop(dp, PRIO_SPECIFIC, m)
            else:
                self._add_flow(dp, PRIO_SPECIFIC, m, [p.OFPActionOutput(port)])

        self._add_flow(dp, PRIO_ECMP,
                       p.OFPMatch(eth_type=0x0800),
                       [p.OFPActionGroup(group_id=gid)])
        self.logger.info("Agg   pod=%d a=%d dpid=%016x gid=%d uplinks=%s",
                         pod, agg, dp.id, gid, uplinks)

    def _install_core(self, dp, grp, idx):
        p = dp.ofproto_parser
        for P in range(K):
            ip   = '10.%d.0.0/16' % P
            port = P + 1
            m    = p.OFPMatch(eth_type=0x0800, ipv4_dst=ip)
            if (dp.id, port) in self.down_ports:
                self._add_drop(dp, PRIO_SPECIFIC, m)
            else:
                self._add_flow(dp, PRIO_SPECIFIC, m, [p.OFPActionOutput(port)])
        self.logger.info("Core  grp=%d idx=%d dpid=%016x", grp, idx, dp.id)

    # ---------- recuperação de falha ----------
    def _refresh_group(self, dp):
        role, _, _ = parse_dpid(dp.id)
        if role not in (ROLE_EDGE, ROLE_AGG):
            return
        gid   = group_id(dp.id)
        ports = self._up_ports(dp, range(K // 2 + 1, K + 1))
        self._ensure_group(dp, gid, self._buckets(dp, ports))
        self.logger.info("ECMP refresh dpid=%016x gid=%d ports=%s",
                         dp.id, gid, ports)

    @set_ev_cls(ofp_event.EventOFPPortStatus, MAIN_DISPATCHER)
    def port_status_handler(self, ev):
        msg    = ev.msg
        dp     = msg.datapath
        ofp    = dp.ofproto
        port   = msg.desc.port_no
        config = msg.desc.config
        is_down = (msg.reason == ofp.OFPPR_DELETE or
                   (config & ofp.OFPPC_PORT_DOWN) != 0)
        was_down = (dp.id, port) in self.down_ports

        if is_down and not was_down:
            self.down_ports.add((dp.id, port))
            self.logger.info("PORT DOWN dpid=%016x port=%d", dp.id, port)
            self._on_port_change(dp, port)
        elif not is_down and was_down:
            self.down_ports.discard((dp.id, port))
            self.logger.info("PORT UP   dpid=%016x port=%d", dp.id, port)
            self._on_port_change(dp, port)

    def _on_port_change(self, dp, port):
        role, a, b = parse_dpid(dp.id)
        p   = dp.ofproto_parser
        up  = (dp.id, port) not in self.down_ports

        if role == ROLE_EDGE:
            if 1 <= port <= K // 2:                    # porta do host
                h  = port
                ip = '10.%d.%d.%d/32' % (a, b, h)
                m  = p.OFPMatch(eth_type=0x0800, ipv4_dst=ip)
                if up:
                    self._add_flow(dp, PRIO_SPECIFIC, m, [p.OFPActionOutput(h)])
                else:
                    self._add_drop(dp, PRIO_SPECIFIC, m)
            else:                                      # uplink -> agg
                self._refresh_group(dp)

        elif role == ROLE_AGG:
            if 1 <= port <= K // 2:                    # downlink -> edge
                e  = port - 1
                ip = '10.%d.%d.0/24' % (a, e)
                m  = p.OFPMatch(eth_type=0x0800, ipv4_dst=ip)
                if up:
                    self._add_flow(dp, PRIO_SPECIFIC, m, [p.OFPActionOutput(port)])
                else:
                    self._add_drop(dp, PRIO_SPECIFIC, m)
            else:                                      # uplink -> core
                self._refresh_group(dp)

        elif role == ROLE_CORE:
            if 1 <= port <= K:                         # downlink -> pod
                P  = port - 1
                ip = '10.%d.0.0/16' % P
                m  = p.OFPMatch(eth_type=0x0800, ipv4_dst=ip)
                if up:
                    self._add_flow(dp, PRIO_SPECIFIC, m, [p.OFPActionOutput(port)])
                else:
                    self._add_drop(dp, PRIO_SPECIFIC, m)

    # ---------- proxy ARP ----------
    @set_ev_cls(ofp_event.EventOFPPacketIn, MAIN_DISPATCHER)
    def packet_in_handler(self, ev):
        msg     = ev.msg
        dp      = msg.datapath
        ofp     = dp.ofproto
        p       = dp.ofproto_parser
        in_port = msg.match['in_port']
        pkt     = packet.Packet(msg.data)
        eth     = pkt.get_protocol(ethernet.ethernet)

        if eth and eth.ethertype == 0x0806:
            arp_pkt = pkt.get_protocol(arp.arp)
            if arp_pkt and arp_pkt.opcode == arp.ARP_REQUEST:
                tgt_mac = self.ip_to_mac.get(arp_pkt.dst_ip)
                if tgt_mac:
                    self._send_arp_reply(dp, in_port, arp_pkt, tgt_mac)
                    return
        # fallback: flood (IPv6, LLDP, ARP para IP desconhecido etc.)
        dp.send_msg(p.OFPPacketOut(
            datapath=dp, buffer_id=msg.buffer_id, in_port=in_port,
            actions=[p.OFPActionOutput(ofp.OFPP_FLOOD)], data=msg.data))

    def _send_arp_reply(self, dp, in_port, req, target_mac):
        p = dp.ofproto_parser
        reply = packet.Packet()
        reply.add_protocol(ethernet.ethernet(
            dst=req.src_mac, src=target_mac, ethertype=0x0806))
        reply.add_protocol(arp.arp(
            opcode=arp.ARP_REPLY,
            src_mac=target_mac, src_ip=req.dst_ip,
            dst_mac=req.src_mac, dst_ip=req.src_ip))
        reply.serialize()
        dp.send_msg(p.OFPPacketOut(
            datapath=dp, buffer_id=dp.ofproto.OFP_NO_BUFFER,
            in_port=dp.ofproto.OFPP_CONTROLLER,
            actions=[p.OFPActionOutput(in_port)],
            data=reply.data))