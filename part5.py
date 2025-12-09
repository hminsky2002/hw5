from mininet.net import Mininet
from mininet.node import Host, OVSSwitch
from mininet.topo import Topo
from mininet.cli import CLI
import time
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
RIP_SCRIPT = os.path.join(SCRIPT_DIR, 'rip.py')

class MyTopo(Topo):
    def build(self):
        self.addHost('hu', ip=None)
        self.addHost('hv', ip=None)
        self.addHost('hw', ip=None)
        self.addHost('hx', ip=None)
        self.addHost('hy', ip=None)
        self.addHost('hz', ip=None)

        self.addLink('hu', 'hw')  # u-eth0 <-> w-eth0
        self.addLink('hu', 'hx')  # u-eth1 <-> x-eth0
        self.addLink('hu', 'hv')  # u-eth2 <-> v-eth0
        self.addLink('hv', 'hx')  # v-eth1 <-> x-eth1
        self.addLink('hv', 'hw')  # v-eth2 <-> w-eth1
        self.addLink('hx', 'hw')  # x-eth2 <-> w-eth2
        self.addLink('hw', 'hy')  # w-eth3 <-> y-eth0
        self.addLink('hw', 'hz')  # w-eth4 <-> z-eth0
        self.addLink('hz', 'hy')  # z-eth1 <-> y-eth1
        self.addLink('hx', 'hy')  # x-eth3 <-> y-eth2


if __name__ == '__main__':
    topo = MyTopo()
    net = Mininet(topo=topo, switch=OVSSwitch, controller=None)
    net.start()

    hu = net.get('hu')
    hv = net.get('hv')
    hw = net.get('hw')
    hx = net.get('hx')
    hy = net.get('hy')
    hz = net.get('hz')

    routers = {'hu': hu, 'hv': hv, 'hw': hw, 'hx': hx, 'hy': hy, 'hz': hz}

    hu.setIP('172.16.13.1/24', intf='hu-eth0')
    hw.setIP('172.16.13.3/24', intf='hw-eth0')
    hv.setIP('172.16.12.2/24', intf='hv-eth0')
    hx.setIP('172.16.14.4/24', intf='hx-eth0')
    hy.setIP('172.16.35.5/24', intf='hy-eth0')
    hz.setIP('172.16.36.6/24', intf='hz-eth0')

    hu.cmd('ip addr add 172.16.14.1/24 dev hu-eth1')
    hu.cmd('ip addr add 172.16.12.1/24 dev hu-eth2')

    hv.cmd('ip addr add 172.16.24.2/24 dev hv-eth1')
    hv.cmd('ip addr add 172.16.23.2/24 dev hv-eth2')

    hw.cmd('ip addr add 172.16.23.3/24 dev hw-eth1')
    hw.cmd('ip addr add 172.16.34.3/24 dev hw-eth2')
    hw.cmd('ip addr add 172.16.35.3/24 dev hw-eth3')
    hw.cmd('ip addr add 172.16.36.3/24 dev hw-eth4')

    hx.cmd('ip addr add 172.16.24.4/24 dev hx-eth1')
    hx.cmd('ip addr add 172.16.34.4/24 dev hx-eth2')
    hx.cmd('ip addr add 172.16.45.4/24 dev hx-eth3')

    hy.cmd('ip addr add 172.16.45.5/24 dev hy-eth2')
    hy.cmd('ip addr add 172.16.56.5/24 dev hy-eth1')

    hz.cmd('ip addr add 172.16.56.6/24 dev hz-eth1')

    for name, router in routers.items():
        router.cmd('sysctl -w net.ipv4.ip_forward=1')
        print(f'Enabled IP forwarding on {name}')

    for name, router in routers.items():
        router.cmd(f'python3 {RIP_SCRIPT} > /tmp/{name}_rip.log 2>&1 &')
        print(f'Started RIP on {name}')

    time.sleep(30)

    node_subnets = {
        'hu': ['172.16.12.0', '172.16.13.0', '172.16.14.0'],
        'hv': ['172.16.12.0', '172.16.23.0', '172.16.24.0'],
        'hw': ['172.16.13.0', '172.16.23.0', '172.16.34.0', '172.16.35.0', '172.16.36.0'],
        'hx': ['172.16.14.0', '172.16.24.0', '172.16.34.0', '172.16.45.0'],
        'hy': ['172.16.35.0', '172.16.45.0', '172.16.56.0'],
        'hz': ['172.16.36.0', '172.16.56.0'],
    }

    part5_results = []
    part5_results.append('Part 5: RIP with Weighted Links\n')
    part5_results.append('Link costs:\n')
    part5_results.append('  hu <-> hw : 5\n')
    part5_results.append('  hu <-> hx : 1\n')
    part5_results.append('  hu <-> hv : 2\n')
    part5_results.append('  hv <-> hx : 2\n')
    part5_results.append('  hv <-> hw : 3\n')
    part5_results.append('  hx <-> hw : 3\n')
    part5_results.append('  hw <-> hy : 1\n')
    part5_results.append('  hw <-> hz : 5\n')
    part5_results.append('  hy <-> hz : 2\n')
    part5_results.append('  hx <-> hy : 1\n')
    part5_results.append('\n')

    for name, router in routers.items():
        route_output = router.cmd('route -n')
        part5_results.append(f'=== {name} routing table ===\n{route_output}\n')
        print(f'\n=== {name} routing table ===')
        print(route_output)

        unreachable = []
        for target_node, subnets in node_subnets.items():
            if target_node == name:
                continue
            can_reach = any(subnet in route_output for subnet in subnets)
            if not can_reach:
                unreachable.append(target_node)

        if unreachable:
            status = f'FAIL - cannot reach: {", ".join(unreachable)}'
        else:
            status = 'OK - can reach all nodes'

        part5_results.append(f'{name}: {status}\n\n')
        print(f'{name}: {status}')

    with open('part5.txt', 'w') as f:
        f.write(''.join(part5_results))

    print('\nResults written to part5.txt')

    CLI(net)

    print('\n--- Stopping RIP daemons ---')
    for name, router in routers.items():
        router.cmd('pkill -f rip.py')
        print(f'Stopped RIP on {name}')

    net.stop()
