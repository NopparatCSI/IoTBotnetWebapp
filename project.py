"""Run project commands from the organized source, script, and document tree."""
from pathlib import Path
import os
import subprocess
import sys
from tools.document_compat import legacy_documents,resolve_entries
from tools.layout_compat import legacy_layout,load_layout,translate_arguments

ROOT=Path(__file__).resolve().parent


def main(argv=None):
    args=list(sys.argv[1:] if argv is None else argv)
    if not args or args==['--help']:
        print('Usage: python project.py <script.py> [arguments]')
        print('       python project.py -m <module> [arguments]')
        print('       python project.py --check-docs')
        print('       python project.py --check-layout')
        print('Examples: python project.py scripts/training/run_multidevice.py --help')
        print('          python project.py -m src.diagnostics.coverage_diagnostics_v14.main --help')
        print('Old script and module names are also supported. Runtime copies are temporary.')
        return 0
    if args==['--check-docs']:
        entries=resolve_entries(ROOT)
        print('Canonical documents and frozen hashes verified: '+str(len(entries)))
        return 0
    layout=load_layout(ROOT)
    if args==['--check-layout']:
        print('Organized source files verified: '+str(len(layout['files'])))
        print('Source/test groups: '+str(len(layout['directories'])))
        return 0
    args=translate_arguments(ROOT,args,layout)
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',ML1_PROJECT_ROOT=str(ROOT))
    with legacy_layout(ROOT,layout):
        with legacy_documents(ROOT):
            result=subprocess.run([sys.executable,*args],cwd=ROOT,env=env)
    return result.returncode


if __name__=='__main__':
    try:raise SystemExit(main())
    except (OSError,ValueError,RuntimeError) as exc:
        print('Project command could not continue: '+str(exc),file=sys.stderr)
        raise SystemExit(2)
