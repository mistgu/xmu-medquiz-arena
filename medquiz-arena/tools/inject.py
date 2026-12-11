# -*- coding: utf-8 -*-
"""Inject questions.json into the HTML template, producing the final single-file app."""
import io, os, json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def main():
    tpl_path = os.path.join(ROOT, 'app_template.html')
    data_path = os.path.join(ROOT, 'data', 'questions.json')
    out_path = os.path.join(ROOT, 'index.html')

    tpl = io.open(tpl_path, 'r', encoding='utf-8').read()
    data = io.open(data_path, 'r', encoding='utf-8').read()

    # ensure data is valid JSON
    json.loads(data)

    if '__DATA__' not in tpl:
        raise SystemExit('template has no __DATA__ placeholder')

    out = tpl.replace('__DATA__', data)
    io.open(out_path, 'w', encoding='utf-8').write(out)
    print('written', out_path)
    print('final size:', os.path.getsize(out_path), 'bytes')

if __name__ == '__main__':
    main()
