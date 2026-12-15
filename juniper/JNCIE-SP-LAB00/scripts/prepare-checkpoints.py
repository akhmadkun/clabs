#!/usr/bin/env python3
"""Build complete hierarchical checkpoints using the real Junos candidate database. No commit."""
import argparse, getpass, pathlib, os, sys
from jnpr.junos import Device
from jnpr.junos.utils.config import Config
ROOT=pathlib.Path(__file__).resolve().parents[1]

def config_text(dev, database):
    node=dev.rpc.get_config(options={'database':database,'format':'text'})
    if node.tag.split('}')[-1]!='configuration-text':
        node=next((n for n in node.iter() if n.tag.split('}')[-1]=='configuration-text'),None)
    if node is None or not node.text or not node.text.strip():
        raise RuntimeError('No configuration-text in RPC reply')
    return node.text.strip()+'\n'

def write(path, data):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(data); tmp.chmod(0o600); tmp.replace(path)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--nodes',nargs='+',choices=[f'r{i}' for i in range(1,7)],default=[f'r{i}' for i in range(1,7)])
    ap.add_argument('--user',default='admin'); ap.add_argument('--with-broken',action='store_true',help='also build blind scenario; do not read its contents')
    ap.add_argument('--profiles',nargs='+',choices=['smoke','ospf','broken'],help='select profiles explicitly; overrides --with-broken')
    args=ap.parse_args(); pw=getpass.getpass('Lab NETCONF password: ')
    os.umask(0o077)
    for n in args.nodes:
        dest=ROOT/'configs_compact'/n; dest.mkdir(exist_ok=True)
        host=f'172.29.90.{10+int(n[1:])}'
        with Device(host=host,user=args.user,passwd=pw,port=830,gather_facts=False) as dev:
            dev.timeout=120
            cu=Config(dev); cu.lock(); touched=False
            try:
                if cu.diff(): raise RuntimeError(f'{n}: candidate contains edits; resolve them before running')
                path=dest/'lab00-base.cfg'
                if not path.exists():
                    base=config_text(dev,'committed'); write(path,base)
                else: base=path.read_text()
                # Build each scenario from the saved base, never from previous scenario.
                for mode in (args.profiles or (['smoke','ospf']+(['broken'] if args.with_broken else []))):
                    touched=True
                    cu.load(base,format='text',overwrite=True)
                    seed='smoke' if mode=='broken' else mode
                    cu.load(path=str(ROOT/'seeds'/n/(seed+'.set')),format='set',merge=True)
                    if mode=='broken':
                        fault=(ROOT/'solution'/'fault-seeds'/(n+'.set')).read_text().strip()
                        if fault: cu.load(fault,format='set',merge=True)
                    if not cu.commit_check(): raise RuntimeError(f'{n}: {mode} commit check failed')
                    write(dest/f'lab00-{mode}.cfg',config_text(dev,'candidate'))
                    print(f'{n}: lab00-{mode}.cfg generated; commit check OK (not committed)')
                    cu.rollback(0)
                touched=False
            finally:
                try:
                    if touched: cu.rollback(0)
                finally: cu.unlock()
    print('Complete. Apply checkpoints manually from Junos CLI over HTTP.')
if __name__=='__main__': main()
