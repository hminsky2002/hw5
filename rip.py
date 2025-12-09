#!/usr/bin/python3
# copyright 2017 Peter Dordal 
# licensed under the Apache 2.0 license
# Modified to support weighted links

import socket
import os
import time
import select
import struct
import fcntl
import subprocess
import sys

MADDR = '224.0.0.9'
MPORT = 520
UPDATE_INTERVAL = 10
SOCK_SIZE = 2048
READ_TIMEOUT = 1.0
RIP_ENTRY_SIZE    = 20
RIP_HEADER_SIZE   = 4

UPDATECMD  = 2
TEXTMSGCMD = 3
VER_RIP2  = 2

MODTABLES = True


# as it turned out this was easier than a custom config lol
LINK_COSTS = {
    # hu <-> hw : 5
    'hu-eth0': 5,
    'hw-eth0': 5,
    # hu <-> hx : 1
    'hu-eth1': 1,
    'hx-eth0': 1,
    # hu <-> hv : 2
    'hu-eth2': 2,
    'hv-eth0': 2,
    # hv <-> hx : 2
    'hv-eth1': 2,
    'hx-eth1': 2,
    # hv <-> hw : 3
    'hv-eth2': 3,
    'hw-eth1': 3,
    # hx <-> hw : 3
    'hx-eth2': 3,
    'hw-eth2': 3,
    # hw <-> hy : 1
    'hw-eth3': 1,
    'hy-eth0': 1,
    # hw <-> hz : 5
    'hw-eth4': 5,
    'hz-eth0': 5,
    # hy <-> hz : 2
    'hy-eth1': 2,
    'hz-eth1': 2,
    # hx <-> hy : 1
    'hx-eth3': 1,
    'hy-eth2': 1,
}

# Global mappings built at startup
INTF_TO_IP = {}
IP_TO_INTF = {}

RTable = {}


def get_link_cost(interface):
    """Get the cost for a given interface. Returns 1 if not found."""
    return LINK_COSTS.get(interface, 1)


def get_interface_for_sender(sender_ip):
    """Find which of our interfaces is on the same subnet as the sender."""
    sender_n = aton(sender_ip)
    for intf, (ip, netmask) in INTF_TO_IP.items():
        ip_n = aton(ip)
        mask_n = aton(netmask)
        if (sender_n & mask_n) == (ip_n & mask_n):
            return intf
    return None


class RipEntry:
    def __init__(self, af, tag, ipaddr, mask, nexthop, metric):
        self.af_ = af
        self.tag_ = tag
        self.ipaddr_ = ipaddr
        self.mask_ = mask
        self.nexthop_ = nexthop
        self.metric_ = metric
    def ipaddr(self): return self.ipaddr_
    def mask(self): return self.mask_
    def metric(self): return self.metric_
    def nexthop(self): return self.nexthop_
    def af(self): return self.af_
    def tag(self): return self.tag_


class TableKey:
    def __init__(self, ipaddrn, netmaskn):
        self.ipaddrn_ = ipaddrn
        self.netmaskn_ = netmaskn
    def ipaddr(self): return self.ipaddrn_
    def netmask(self): return self.netmaskn_
    def __hash__(self):
        return hash(self.ipaddrn_) ^ hash(self.netmaskn_)
    def __eq__(self, other):
        if isinstance(other, self.__class__):
            return self.ipaddrn_ == other.ipaddrn_ and self.netmaskn_ == other.netmaskn_
        return False


class TableValue:
    def __init__(self, interface, nexthop, metric):
        self.interface_ = interface
        self.nexthop_ = nexthop
        self.metric_ = metric
    def interface(self): return self.interface_
    def nexthop(self): return self.nexthop_
    def metric(self): return self.metric_


def main():
    global INTF_TO_IP, IP_TO_INTF

    IFADDRS = getifaddrdict()
    myIPaddrs = [x[0] for x in IFADDRS.values()]

    # Build interface <-> IP mappings
    for intf in IFADDRS:
        ipaddr, netmask = IFADDRS[intf]
        INTF_TO_IP[intf] = (ipaddr, netmask)
        IP_TO_INTF[ipaddr] = intf

    print('interfaces:', list(IFADDRS.keys()))
    print('ipaddrs:', myIPaddrs)
    print('link costs:')
    for intf in sorted(IFADDRS.keys()):
        print(f'  {intf}: {get_link_cost(intf)}')

    socks = createMcastSockets(IFADDRS)
    print_routing_table()

    starttime = time.time()
    next_update_time = starttime
    while True:
        if time.time() >= next_update_time:
            next_update_time += UPDATE_INTERVAL
            send_update(socks)
        ready_sockets, _, _ = select.select(socks, [], [], READ_TIMEOUT)
        if ready_sockets == []:
            continue
        for s in ready_sockets:
            try:
                msg, src = s.recvfrom(SOCK_SIZE)
            except socket.timeout:
                msg = None
            if msg is None:
                continue
            (saddr, sport) = src

            if saddr in myIPaddrs:
                continue

            if not validate_header(msg, saddr):
                continue
            riplist = parse_msg(msg, saddr)
            update_tables(riplist, saddr)


def print_routing_table():
    print('\n--- Routing Table ---')
    for tk in sorted(RTable.keys(), key=lambda x: x.ipaddr()):
        tv = RTable[tk]
        dest = ntoa(tk.ipaddr())
        mask = slash(tk.netmask())
        via = 'direct' if tv.nexthop() is None else tv.nexthop()
        print(f'  {dest}/{mask}  via {via:15s}  cost {tv.metric()}')
    print('---------------------\n')


def getifaddrdict():
    myInterfaces = os.listdir('/sys/class/net/')
    myInterfaces.remove('lo')
    ifaddrs = {}
    for intf in myInterfaces:
        try:
            ifaddrs[intf] = get_ip_info(intf)
        except:
            pass
    return ifaddrs


def get_ip_info(intf):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    SIOCGIFADDR = 0x8915
    SIOCGIFNETMASK = 0x891b
    intfpack = struct.pack('256s', bytes(intf, 'ascii'))
    ifreq = fcntl.ioctl(s.fileno(), SIOCGIFADDR, intfpack)
    ipaddrn = ifreq[20:24]
    ipaddr = socket.inet_ntoa(ipaddrn)
    netmaskn = fcntl.ioctl(s.fileno(), SIOCGIFNETMASK, intfpack)[20:24]
    netmask = socket.inet_ntoa(netmaskn)
    return (ipaddr, netmask)


def createMcastSockets(ifaddrs):
    socks = []
    for intf in ifaddrs:
        (ipaddr, netmask) = ifaddrs[intf]
        ipaddrn = aton(ipaddr)
        netmaskn = aton(netmask)
        subnetn = ipaddrn & netmaskn

        link_cost = get_link_cost(intf)
        RTable[TableKey(subnetn, netmaskn)] = TableValue(intf, None, link_cost)

        print(f'interface: {intf}, ip: {ipaddr}/{slash(netmaskn)}, cost: {link_cost}')

        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        sock.settimeout(READ_TIMEOUT)
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 1)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, bytes(intf, 'ascii'))
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_LOOP, False)
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(ipaddr))
        try:
            addrpair = socket.inet_aton(MADDR) + socket.inet_aton(ipaddr)
            sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, addrpair)
        except OSError as ose:
            print(f'IP_ADD_MEMBERSHIP failed: {ose}')
        sock.bind((MADDR, MPORT))
        socks.append(sock)
    return socks


def update_tables(riplist, update_sender):
    global RTable

    recv_intf = get_interface_for_sender(update_sender)
    link_cost = get_link_cost(recv_intf) if recv_intf else 1

    table_changed = False

    for entry in riplist:
        if entry.af() != socket.AF_INET:
            continue
        if entry.tag() != 0:
            continue
        if entry.nexthop() != 0:
            continue

        ipaddrn = entry.ipaddr()
        netmaskn = entry.mask()
        ipaddr = ntoa(ipaddrn)
        netmask = ntoa(netmaskn)

        advertised_cost = entry.metric()
        newcost = advertised_cost + link_cost

        TK = TableKey(ipaddrn, netmaskn)

        if TK in RTable:
            TVal = RTable[TK]
            currentcost = TVal.metric()
            currentnexthop = TVal.nexthop()

            if newcost < currentcost:
                RTable[TK] = TableValue(None, update_sender, newcost)
                print(f'{ipaddr}: {currentcost} {newcost} via {update_sender}')
                if MODTABLES:
                    # Delete old route, then add new one
                    subprocess.call(['/sbin/route', 'del', '-net', ipaddr, 
                                    'netmask', netmask], 
                                   stderr=subprocess.DEVNULL)
                    subprocess.call(['/sbin/route', 'add', '-net', ipaddr,
                                    'netmask', netmask, 'gw', update_sender])
                table_changed = True

            elif currentnexthop == update_sender and newcost != currentcost:
                RTable[TK] = TableValue(None, update_sender, newcost)
                print(f'{ipaddr}: {currentcost} {newcost} via {update_sender}')
                if MODTABLES:
                    # Delete old route, then add new one
                    subprocess.call(['/sbin/route', 'del', '-net', ipaddr,
                                    'netmask', netmask],
                                   stderr=subprocess.DEVNULL)
                    subprocess.call(['/sbin/route', 'add', '-net', ipaddr,
                                    'netmask', netmask, 'gw', update_sender])
                table_changed = True
        else:
            RTable[TK] = TableValue(None, update_sender, newcost)
            print(f'adding route to {ipaddr}/{slash(netmaskn)}: cost {newcost} via {update_sender}')
            if MODTABLES:
                subprocess.call(['/sbin/route', 'add', '-net', ipaddr,
                                'netmask', netmask, 'gw', update_sender])
            table_changed = True

    if table_changed:
        print_routing_table()


def send_update(socks):
    buf = struct.pack('>BBh', UPDATECMD, VER_RIP2, 0)
    for dest in RTable:
        ipaddrn = dest.ipaddr()
        netmaskn = dest.netmask()
        cost = RTable[dest].metric()
        buf += struct.pack('>HHIIII', socket.AF_INET, 0, ipaddrn, netmaskn, 0, cost)
    for s in socks:
        s.sendto(buf, (MADDR, MPORT))


def parse_msg(msg, src):
    offset = RIP_HEADER_SIZE
    riplist = []
    while len(msg) - offset >= RIP_ENTRY_SIZE:
        (af, tag, ipaddr, mask, nexthop, metric) = struct.unpack_from('>HHIIII', msg, offset)
        offset += RIP_ENTRY_SIZE
        if af != socket.AF_INET:
            continue
        riplist.append(RipEntry(af, tag, ipaddr, mask, nexthop, metric))
    return riplist


def validate_header(msg, src):
    (command, version, zero) = struct.unpack_from('>BBh', msg, 0)
    if command == UPDATECMD and version == VER_RIP2 and zero == 0:
        return True
    elif command == TEXTMSGCMD:
        print(f'text message from {src}: {msg[4:].decode("utf-8")}')
        return False
    else:
        print('received unknown RIPv2 message')
        return False


def slash(maskn):
    i = 0
    while maskn & 0xffffffff != 0:
        maskn = maskn << 1
        i += 1
    return i


def aton(ip):
    return struct.unpack(">I", socket.inet_aton(ip))[0]


def ntoa(ip):
    return socket.inet_ntoa(struct.pack(">I", ip))


main()