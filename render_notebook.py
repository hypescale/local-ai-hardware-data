"""Refresh the outputs of the tracked, offline analysis against a validated local release."""
from contextlib import redirect_stdout
from pathlib import Path
import base64
import io
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def render():
    path = Path(__file__).with_name('analysis.ipynb')
    notebook = json.loads(path.read_text())
    namespace = {}
    code = [cell for cell in notebook['cells'] if cell['cell_type'] == 'code']
    for number, cell in enumerate(code, 1):
        output = io.StringIO()
        with redirect_stdout(output):
            exec(compile(''.join(cell['source']), cell['id'], 'exec'), namespace)
        cell['execution_count'] = number
        cell['outputs'] = []
        if output.getvalue():
            print(output.getvalue(), end='')
            cell['outputs'].append(dict(output_type='stream', name='stdout', text=output.getvalue().splitlines(True)))
        for figure in plt.get_fignums():
            buf = io.BytesIO()
            plt.figure(figure).savefig(buf, format='png', dpi=120)
            data = {'image/png': base64.b64encode(buf.getvalue()).decode('ascii')}
            cell['outputs'].append(dict(output_type='display_data', data=data, metadata={}))
        plt.close('all')
    path.write_text(json.dumps(notebook, ensure_ascii=False, indent=1) + '\n')


if __name__ == '__main__':
    render()
