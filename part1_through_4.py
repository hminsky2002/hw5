from mininet.net import Mininet
from mininet.node import Host, OVSSwitch
from mininet.topo import Topo
from mininet.cli import CLI
import time

# id scheme
# u = 1
# v = 2
# w = 3
# x = 4
# y = 5
# z = 6

class MyTopo( Topo ):
    def build( self ):
        self.addHost('u')
        self.addHost('v')
        self.addHost('x')
        self.addHost('y')
        self.addHost('w')
        self.addHost('z')
        
        self.addLink('u','w')
        self.addLink('u','x')
        self.addLink('u','v')
        
        self.addLink('v','x')
        self.addLink('v','w')
        
        self.addLink('x','w')
        self.addLink('w','y')
        self.addLink('w','z')
        self.addLink('z','y')
        self.addLink('x','y')



if __name__ == '__main__':
    topo = MyTopo()
    net = Mininet( topo=topo, switch=OVSSwitch, controller=None )
    net.start()

    u = net.get('u')
    v = net.get('v')
    x = net.get('x')
    y = net.get('y')
    w = net.get('w')
    z = net.get('z')
    
    u.cmd('ip addr add 172.16.13.1/24 dev u-eth0')
    w.cmd('ip addr add 172.16.13.3/24 dev w-eth0')

    u.cmd('ip addr add 172.16.14.1/24 dev u-eth1')
    x.cmd('ip addr add 172.16.14.4/24 dev x-eth0')

    u.cmd('ip addr add 172.16.12.1/24 dev u-eth2')
    v.cmd('ip addr add 172.16.12.2/24 dev v-eth0')

    v.cmd('ip addr add 172.16.24.2/24 dev v-eth1')
    x.cmd('ip addr add 172.16.24.4/24 dev x-eth1')

    v.cmd('ip addr add 172.16.23.2/24 dev v-eth2')
    w.cmd('ip addr add 172.16.23.3/24 dev w-eth1')

    x.cmd('ip addr add 172.16.34.4/24 dev x-eth2')
    w.cmd('ip addr add 172.16.34.3/24 dev w-eth2')

    w.cmd('ip addr add 172.16.35.3/24 dev w-eth3')
    y.cmd('ip addr add 172.16.35.5/24 dev y-eth0')

    w.cmd('ip addr add 172.16.36.3/24 dev w-eth4')
    z.cmd('ip addr add 172.16.36.6/24 dev z-eth0')

    z.cmd('ip addr add 172.16.56.6/24 dev z-eth1')
    y.cmd('ip addr add 172.16.56.5/24 dev y-eth1')

    x.cmd('ip addr add 172.16.45.4/24 dev x-eth3')
    y.cmd('ip addr add 172.16.45.5/24 dev y-eth2')

    for router in [u, v, w, x, y, z]:
        router.cmd('echo 1 > /proc/sys/net/ipv4/ip_forward')

    #part 1 test direct links
    links = [
        (u, '172.16.13.3', 'u-w'),
        (u, '172.16.14.4', 'u-x'),
        (u, '172.16.12.2', 'u-v'),
        (v, '172.16.24.4', 'v-x'),
        (v, '172.16.23.3', 'v-w'),
        (x, '172.16.34.3', 'x-w'),
        (w, '172.16.35.5', 'w-y'),
        (w, '172.16.36.6', 'w-z'),
        (z, '172.16.56.5', 'z-y'),
        (x, '172.16.45.5', 'x-y'),
    ]

    results = []
    for router, ip, name in links:
        output = router.cmd(f'ping -c1 {ip}')
        status = 'OK' if '1 received' in output else 'FAIL'
        results.append(f'=== {name}: {status} ===\n{output}\n')
        print(f'{name}: {status}')

    with open('ping_results.txt', 'w') as f:
        f.write('\n'.join(results))

    #part 2 - test all links
    routers = {'u': u, 'v': v, 'w': w, 'x': x, 'y': y, 'z': z}

    direct_links = {
        ('u', 'w'): '172.16.13.3',
        ('u', 'x'): '172.16.14.4',
        ('u', 'v'): '172.16.12.2',
        ('v', 'u'): '172.16.12.1',
        ('v', 'x'): '172.16.24.4',
        ('v', 'w'): '172.16.23.3',
        ('w', 'u'): '172.16.13.1',
        ('w', 'v'): '172.16.23.2',
        ('w', 'x'): '172.16.34.4',
        ('w', 'y'): '172.16.35.5',
        ('w', 'z'): '172.16.36.6',
        ('x', 'u'): '172.16.14.1',
        ('x', 'v'): '172.16.24.2',
        ('x', 'w'): '172.16.34.3',
        ('x', 'y'): '172.16.45.5',
        ('y', 'w'): '172.16.35.3',
        ('y', 'x'): '172.16.45.4',
        ('y', 'z'): '172.16.56.6',
        ('z', 'w'): '172.16.36.3',
        ('z', 'y'): '172.16.56.5',
    }

    part2_results = []
    for src_name, src_router in routers.items():
        for dst_name in routers.keys():
            if src_name != dst_name:
                if (src_name, dst_name) in direct_links:
                    dst_ip = direct_links[(src_name, dst_name)]
                    output = src_router.cmd(f'ping -c1 {dst_ip}')
                    status = 'OK' if '1 received' in output else 'FAIL'
                    part2_results.append(f'=== {src_name} -> {dst_name} ({dst_ip}): {status} ===\n{output}\n')
                    print(f'{src_name} -> {dst_name}: {status}')
                else:
                    part2_results.append(f'=== {src_name} -> {dst_name}: NOT DIRECTLY CONNECTED ===\n')
                    print(f'{src_name} -> {dst_name}: NOT DIRECTLY CONNECTED')

    with open('part2.txt', 'w') as f:
        f.write('\n'.join(part2_results))

    #part 3 run rip on just u v and w
    # part3_routers = {'u': u, 'v': v, 'w': w}

    # for name, router in part3_routers.items():
    #     router.cmd(f'tcpdump -i any -w {name}_rip.pcap &')
    #     print(f'Started tcpdump on {name}')
    #     router.cmd(f'python3 rip.py > /tmp/{name}_rip.log 2>&1 &')
    #     print(f'Started RIP on {name}')


    #part 4 run rip on all
   

    for name, router in routers.items():
        router.cmd(f'python3 rip.py > /tmp/{name}_rip.log 2>&1 &')
        print(f'Started RIP on {name}')

    time.sleep(30)

    node_subnets = {
        'u': ['172.16.12.0', '172.16.13.0', '172.16.14.0'],
        'v': ['172.16.12.0', '172.16.23.0', '172.16.24.0'],
        'w': ['172.16.13.0', '172.16.23.0', '172.16.34.0', '172.16.35.0', '172.16.36.0'],
        'x': ['172.16.14.0', '172.16.24.0', '172.16.34.0', '172.16.45.0'],
        'y': ['172.16.35.0', '172.16.45.0', '172.16.56.0'],
        'z': ['172.16.36.0', '172.16.56.0'],
    }

    part4_results = []
    
    
    for name, router in routers.items():
        route_output = router.cmd('route -n')
        part4_results.append(f'=== {name} routing table ===\n{route_output}\n')
        print(f'\n=== {name} routing table ===')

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

        part4_results.append(f'{name}: {status}\n')
        print(f'{name}: {status}')

    with open('part4.txt', 'w') as f:
        f.write('\n'.join(part4_results))
    

    CLI(net)
    net.stop()
