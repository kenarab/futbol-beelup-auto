"""Observe one authorized render and publish one bounded Nexo result; no GPU."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
import uuid


def main():
    repository = Path(__file__).resolve().parent.parent
    temporary = (Path.home() / 'home.codex/tmp').resolve()
    if any(Path(os.environ.get(k, '')).resolve() != temporary for k in ('TMPDIR','TMP','TEMP')):
        raise ValueError('Use the mandated temporary root.')
    scratch = temporary / 'ten-minute-upscale-20261025'
    data = Path(os.environ['FUTBOL_DATA_DIR'])
    progress = data / 'outputs/ten-minute-upscale-20261025-35379808/progress.json'
    deadline = time.monotonic() + 8*3600 + 600
    terminal = 'unknown'
    report = {}
    while time.monotonic() < deadline:
        if progress.exists():
            report = json.loads(progress.read_text())
            if report.get('status') in ('complete','failed'):
                terminal = report['status']
                break
        state = subprocess.run(['systemctl','--user','show',
            'futbol-upscale-35379808-20261025.service','-p','ActiveState','--value'],
            capture_output=True,text=True,check=False,timeout=10).stdout.strip()
        if state in ('failed','inactive'):
            terminal = 'stopped_without_complete_result'
            break
        time.sleep(30)
    summary = {'worker_status':terminal,'frames':report.get('frames',0),
               'elapsed_seconds':report.get('elapsed_seconds'),
               'output_sha256':report.get('output_sha256'),
               'quality_review':'pending','progress_artifact':str(progress)}
    evidence = repository / '.runtime/nexo-reporting/ten-minute-35379808-result.json'
    evidence.parent.mkdir(parents=True,exist_ok=True)
    evidence.write_text(json.dumps(summary,indent=2)+'\n')
    complete = terminal == 'complete'
    event = {'schema':'nexo.project-update/1','event_id':str(uuid.uuid4()),
        'project_id':'futbol-beelup-auto','producer_id':'codex-render-20261025','sequence':2,
        'occurred_at':datetime.now(timezone.utc).isoformat().replace('+00:00','Z'),
        'work_id':'ten-minute-upscale-35379808','topic_key':'upscaling-comparisons',
        'kind':'result' if complete else 'blocked','state':'review_pending' if complete else 'failed',
        'title':'Terminó la prueba de diez minutos con x2plus' if complete else 'La prueba de x2plus requiere revisión',
        'summary':f"Estado del worker: {terminal}. Fotogramas: {summary['frames']}/15000. Tiempo registrado: {summary['elapsed_seconds']} segundos.",
        'impact':'La ejecución técnica y la aceptación visual son verificaciones separadas.',
        'next_step':'Revisar la calidad del resultado y el reporte de tiempos.' if complete else 'Revisar progreso, servicio y logs antes de reintentar.',
        'evidence':[{'type':'artifact','ref':str(evidence.relative_to(repository)),
                     'sha256':hashlib.sha256(evidence.read_bytes()).hexdigest()}],
        'detail':json.dumps(summary,ensure_ascii=False),'visibility':'telegram_summary_and_detail',
        'supersedes':None,'question':None}
    event_file = scratch / 'nexo-render-terminal-event.json'
    event_file.write_text(json.dumps(event,ensure_ascii=False,indent=2)+'\n')
    nexo = repository.parent / 'metodologia-ia'
    subprocess.run([str(nexo/'.runtime/langgraph-env/bin/python'),'-B','-m','nexo.project_reports',
                    'publish','--project','futbol-beelup-auto','--event-file',str(event_file)],
                   cwd=nexo,check=True,timeout=30)


if __name__ == '__main__':
    main()
