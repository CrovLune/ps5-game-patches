#!/usr/bin/env python3
"""Read-only inventory of host tools, Python packages and optional console state."""
import argparse
import importlib.metadata
import json
import shutil
import subprocess
import sys
import urllib.error
import urllib.request


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--toolchain-image',default='cheatrunner-recovery-toolchain:local')
    p.add_argument('--toolchain',action='store_true',help='Require and check the SDK Docker image')
    p.add_argument('--console-base-url',help='Optionally read an existing CheatRunner service, e.g. http://PS5-IP:9999')
    args=p.parse_args()
    failed=[]
    def report(name,ok,detail,required=True):
        print(('OK      ' if ok else 'MISSING ')+name+': '+detail)
        if required and not ok:failed.append(name)
    report('Python',sys.version_info>=(3,9),sys.version.split()[0])
    for name in ['capstone','unicorn','pytest']:
        try:report(name,True,importlib.metadata.version(name))
        except importlib.metadata.PackageNotFoundError:report(name,False,'install requirements-dev.txt')
    for name in ['git','curl','gh','docker','clang','gitleaks']:
        path=shutil.which(name)
        report(name,bool(path),path or 'not on PATH',required=name=='git')
    if args.toolchain or args.toolchain_image!='cheatrunner-recovery-toolchain:local':
        if not shutil.which('docker'):
            report('SDK image',False,'Docker is unavailable')
        else:
            try:
                cmd=['docker','run','--rm','--entrypoint','sh',args.toolchain_image,'-c',
                     'test -x /opt/ps5-payload-sdk/bin/prospero-clang && /opt/ps5-payload-sdk/bin/prospero-clang --version']
                result=subprocess.run(cmd,capture_output=True,text=True,timeout=30)
                report('SDK image',result.returncode==0,(result.stdout.strip().splitlines() or ['image unavailable or SDK compiler missing'])[0])
            except subprocess.TimeoutExpired:report('SDK image',False,'Docker check timed out')
    if args.console_base_url:
        url=args.console_base_url.rstrip('/')+'/api/state'
        try:
            with urllib.request.urlopen(url,timeout=8) as response:data=json.load(response)
            report('CheatRunner',data.get('ok') is True,'version '+str(data.get('version','unknown')))
            game=data.get('running',{})
            print('GAME    '+json.dumps({k:game.get(k) for k in ['running','titleId','contentVersion','pid','imageBase','startedAt']}))
        except (OSError,ValueError,urllib.error.URLError):report('CheatRunner',False,'state request failed')
    if failed:
        print('Required checks failed: '+', '.join(failed))
        return 1
    print('Requested checks passed. Optional tools marked MISSING are needed only for their documented tasks.')
    return 0

if __name__=='__main__':raise SystemExit(main())
