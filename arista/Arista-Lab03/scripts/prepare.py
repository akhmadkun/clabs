#!/usr/bin/env python3
"""Generate full IGP checkpoints from a healthy eBGP underlay, without renumbering."""
import argparse, ipaddress as ip, json, re, pathlib, shutil
NODES=['SP1','SP2','LF1','LF2','LF3','LF4']
PORTS={n:[f'Ethernet{i}' for i in range(1,5 if n.startswith('SP') else 3)] for n in NODES}
LINKS=[(f'SP{s}',f'Ethernet{l}',f'LF{l}',f'Ethernet{s}') for s in (1,2) for l in range(1,5)]
def blocks(s):
    # EOS top-level stanzas with indented children; preserve separators and all non-BGP config.
    result=[]
    for line in s.splitlines():
        if line.startswith((' ','\t')) and result: result[-1].append(line)
        else: result.append([line])
    return result
def address(block):
    a=[re.fullmatch(r'\s+ip address (\d+\.\d+\.\d+\.\d+/\d+)\s*',x) for x in block]
    a=[ip.ip_interface(x[1]) for x in a if x]
    if len(a)!=1: raise ValueError('Expected one primary IPv4 CIDR: '+block[0])
    return a[0]
def prepare(source,out):
    if out.exists(): raise ValueError(f'{out} already exists; choose a new output directory')
    info={}; base={}
    for n in NODES:
        p=source/f'{n}.cfg'; s=p.read_text(); b=blocks(s); base[n]=(s,b)
        d={x[0]:x for x in b if x[0].startswith('interface ')}
        bgp=[x for x in b if re.fullmatch(r'router bgp \d+',x[0])]
        if len(bgp)!=1 or any(re.match(r'router (ospf|isis)\b',x[0]) for x in b): raise ValueError(f'{n}: expected BGP-only baseline')
        if 'ip routing' not in s.splitlines(): raise ValueError(f'{n}: ip routing missing')
        if any(re.match(r'ip route ',x[0]) for x in b): print(f'WARNING {n}: static routes preserved; check they do not mask underlay tests')
        lo=address(d['interface Loopback0']); assert lo.network.prefixlen==32, f'{n}: Loopback0 not /32'
        a={}
        for i in PORTS[n]:
            x=d['interface '+i]; v=address(x)
            if v.network.prefixlen!=31 or '   no switchport' not in x and not any(y.strip()=='no switchport' for y in x) or any(y.strip()=='shutdown' for y in x): raise ValueError(f'{n} {i}: expected active routed /31')
            a[i]=str(v)
        if any(re.match(r'\s+(ip ospf|isis )',line) for line in s.splitlines()): raise ValueError(f'{n}: pre-existing IGP interface commands')
        info[n]={'loopback':str(lo.ip),'asn':int(bgp[0][0].split()[-1]),'interfaces':a,'net':f'49.0001.0000.0000.{NODES.index(n)+1:04d}.00'}
    if len({v['loopback'] for v in info.values()})!=6: raise ValueError('Duplicate loopback')
    used=set()
    for a,i,b,j in LINKS:
        x,y=ip.ip_interface(info[a]['interfaces'][i]),ip.ip_interface(info[b]['interfaces'][j])
        if x.network!=y.network or x.ip==y.ip or x.network in used: raise ValueError(f'Bad link addressing: {a}/{i} {b}/{j}')
        used.add(x.network)
    if any(ip.ip_address(v['loopback']) in net for v in info.values() for net in used): raise ValueError('Loopback overlaps uplink')
    for phase in ('ebgp','ospf','isis'):
        (out/phase).mkdir(parents=True)
        for n,(s,b) in base.items():
            if phase=='ebgp': text=s
            else:
                v=info[n]; rows=[]
                for x in b:
                    h=x[0]
                    if h.startswith('router bgp ') or h=='end': continue
                    rows.extend(x)
                    if h in ['interface '+p for p in PORTS[n]]:
                        rows.extend(['   ip ospf network point-to-point','   ip ospf cost 10'] if phase=='ospf' else ['   isis enable FABRIC','   isis circuit-type level-2','   isis network point-to-point','   isis metric 10'])
                    if h=='interface Loopback0' and phase=='isis': rows.extend(['   isis enable FABRIC','   isis passive'])
                if phase=='ospf':
                    rows.extend(['!','router ospf 100',f'   router-id {v["loopback"]}','   passive-interface default','   maximum-paths 2'])
                    for p in PORTS[n]:
                        rows.extend([f'   no passive-interface {p}',f'   network {ip.ip_interface(v["interfaces"][p]).network} area 0.0.0.0'])
                    rows.append(f'   network {v["loopback"]}/32 area 0.0.0.0')
                else: rows.extend(['!','router isis FABRIC',f'   net {v["net"]}',f'   router-id ipv4 {v["loopback"]}','   is-type level-2','   address-family ipv4 unicast'])
                text='\n'.join(rows)+'\n!\nend\n'
            (out/phase/f'{n}.cfg').write_text(text)
    (out/'addressing.json').write_text(json.dumps(info,indent=2)+'\n')
    (out/'addressing.tsv').write_text('Node\tLoopback0\tASN\tNET\tInterface\tAddress\n'+'\n'.join(f'{n}\t{v["loopback"]}\t{v["asn"]}\t{v["net"]}\t{p}\t{a}' for n,v in info.items() for p,a in v['interfaces'].items())+'\n')
    (out/'targets.env').write_text(f'LF3_LO={info["LF3"]["loopback"]}\nLF4_LO={info["LF4"]["loopback"]}\nSP1_NH={ip.ip_interface(info["SP1"]["interfaces"]["Ethernet3"]).ip}\nSP2_NH={ip.ip_interface(info["SP2"]["interfaces"]["Ethernet3"]).ip}\n')
    print((out/'addressing.tsv').read_text())
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args();prepare(a.source,a.output)
