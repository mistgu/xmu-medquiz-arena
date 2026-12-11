# -*- coding: utf-8 -*-
"""Parse the 7 question-bank txt files into a clean JSON structure."""
import json, re, os, io

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'raw')

def read(name):
    with io.open(os.path.join(RAW, name), 'r', encoding='utf-8') as f:
        return f.read()

def ws(s):
    return re.sub(r'\s+', ' ', s).strip()

# ---------------------------------------------------------------- helpers

def strip_false(l):
    return re.sub(r'^false', '', l, flags=re.IGNORECASE)

def is_section_header(l):
    l2 = ws(strip_false(l))
    if not l2:
        return None
    if re.match(r'^[一二三四五六]、?\s*(单选|单项选择|单选题)', l2):
        return 'single'
    if re.match(r'^[一二三四五六]、?\s*(多选|多项选择|多选题)', l2):
        return 'multi'
    if re.match(r'^[一二三四五六]、?\s*(判断|判断题|对错)', l2):
        return 'judge'
    if l2 in ('单选', '单项选择题', '单选题', '单选：'):
        return 'single'
    if l2 in ('多选', '多项选择题', '多选题'):
        return 'multi'
    if l2 in ('判断', '判断题', '对错', '是非题'):
        return 'judge'
    m = re.match(r'^(单选|多选|判断)(题)?\s*[\[【]', l2)
    if m:
        return {'单选': 'single', '多选': 'multi', '判断': 'judge'}[m.group(1)]
    return None

NUMBERED = re.compile(r'^\s*\d+\s*(?:[、.．:：]|【|[一-鿿]|[A-Za-z])')

def is_numbered_start(l):
    return bool(NUMBERED.match(strip_false(l)))

ANS_RE = re.compile(r'^\s*(?:参考答案|正确答案|试题答案|标准答案|答案)\s*[:：]?\s*([A-Ea-e\s、,，√×对错正确错误]+)\s*$', re.IGNORECASE)

def parse_answer_line(l):
    m = ANS_RE.match(l)
    if not m:
        return None
    raw = m.group(1)
    raw = raw.replace('、', ',').replace('，', ',').replace(' ', '')
    if raw in ('对', '√', '正确', '是', 'T', 'TRUE', 'true'):
        return 'T'
    if raw in ('错', '×', '错误', '否', 'F', 'FALSE', 'false'):
        return 'F'
    letters = re.sub(r'[^A-Ea-e]', '', raw).upper()
    return letters if letters else None

def norm_judge(v):
    v = v.strip()
    if v in ('对', '√', '正确', '是', 'T', 'TRUE', 'true'):
        return 'T'
    if v in ('错', '×', '错误', '否', 'F', 'FALSE', 'false'):
        return 'F'
    return v

def judge_from_paren(s):
    m = re.search(r'[（(]\s*(对|错|√|×|正确|错误)\s*[)）]', s)
    if m:
        return norm_judge(m.group(1))
    return None

def letters_from_paren(s):
    j = judge_from_paren(s)
    if j is not None:
        return j, True
    m = re.search(r'[（(]\s*([A-Ea-e](?:\s*[、,，]?\s*[A-Ea-e])*)\s*[)）]', s)
    if m:
        return re.sub(r'[^A-Ea-e]', '', m.group(1)).upper(), False
    return None, False

def clean_stem(s):
    s = strip_false(s)
    s = re.sub(r'^\s*\d+\s*[、.．:：]?\s*', '', s)
    s = re.sub(r'^\s*\d+\s*(?=[一-鿿])', '', s)
    s = re.sub(r'^\s*[（(]\s*(?:单选题|多选题|判断题|单选|多选|判断)\s*[)）]\s*', '', s)
    s = re.sub(r'^\s*【(?:单选题|多选题|判断题)】\s*', '', s)
    s = re.sub(r'^\s*\*\s*', '', s)
    return s.strip()

def explicit_type_marker(s):
    m = re.search(r'[（【](?:单选题|多选题|判断题|单选|多选|判断)[）】]', s)
    if not m:
        return None
    t = m.group(0)
    if '多选' in t:
        return 'multi'
    if '判断' in t:
        return 'judge'
    return 'single'

def strip_opt_prefix(l):
    m = re.match(r'^\s*([A-E])\s*[\.、．:：\)）]?\s*(.*)$', l)
    if m:
        return m.group(1), m.group(2).strip()
    return None, None

def remove_ans_paren(s):
    s = re.sub(r'[（(]\s*([A-Ea-e](?:\s*[、,，]?\s*[A-Ea-e])*)\s*[)）]\s*$', '', s)
    s = re.sub(r'[（(]\s*(对|错|√|×|正确|错误)\s*[)）]\s*$', '', s)
    s = re.sub(r'[（(]\s*[)）]\s*$', '', s)
    return s.strip()

def split_inline_options(l):
    # Option letters A-E that appear inline. Two forms are safe to split on:
    #   1. letter followed by a delimiter ( . 、 ． : ： ) ） )  -> any position
    #   2. letter preceded by start/whitespace and directly followed by a
    #      non-ASCII (CJK) char, e.g. "A厌食症  B强迫症"
    # (Letter followed by plain whitespace is NOT split here: it would falsely
    #  split "维生素 D 属于…" and is handled per-question instead.)
    pat = re.compile(
        r'([A-E])(?=[\.、．:：])'                      # strong delimiters, any position
        r'|(?<![A-Za-z0-9])([A-E])(?=[\)）])'         # close paren, need standalone
        r'|(?<![^\s　])([A-E])(?=[^\x00-\x7F])'       # CJK-attached, need standalone
    )
    ms = list(pat.finditer(l))
    if not ms:
        return []
    letters = []
    for m in ms:
        letter = m.group(1) or m.group(2) or m.group(3)
        letters.append((letter, m.start(), m.end()))
    out = []
    for i, (letter, s, e) in enumerate(letters):
        start = e
        end = letters[i + 1][1] if i + 1 < len(letters) else len(l)
        rest = l[start:end]
        rest = re.sub(r'^[\s　\.、．:：\)）]+', '', rest).strip()
        out.append((letter, rest))
    return out

def make_q(qtype, stem, options, answer):
    seen = set()
    opts = []
    for letter, txt in options:
        letter = letter.upper()
        if letter in seen:
            continue
        seen.add(letter)
        opts.append(ws(txt) if txt else '')
    if qtype == 'judge':
        opts = ['正确', '错误']
        if answer in ('A', 'B'):
            answer = 'T' if answer == 'A' else 'F'
        elif answer in ('对', '√', '正确'):
            answer = 'T'
        elif answer in ('错', '×', '错误'):
            answer = 'F'
    else:
        if not opts:
            # keep the question even with empty options; patched later where needed
            opts = []
    if answer is None:
        return None
    return {'type': qtype, 'stem': stem, 'options': opts, 'answer': answer}

def gen_explain(q):
    a = (q.get('answer') or '').strip()
    if q['type'] == 'judge':
        verdict = '正确' if a in ('T', 'A', '对', '√', '正确') else '错误'
        return '本题说法' + verdict + '。'
    opts = q.get('options') or []
    chosen = []
    for L in a:
        idx = ord(L.upper()) - ord('A')
        if 0 <= idx < len(opts) and opts[idx]:
            chosen.append(L.upper() + '.' + opts[idx])
    if chosen:
        return '正确答案为 ' + '；'.join(chosen) + '。'
    return '正确答案为 ' + a + '。'

# ---------------------------------------------------------------- generic numbered parser

def parse_numbered(text, default_type='single'):
    lines = text.splitlines()
    qs = []
    cur_type = default_type
    block = []
    def flush():
        nonlocal block
        if block:
            q = build_from_block(block, cur_type)
            if q:
                qs.append(q)
            block = []
    for raw in lines:
        l = strip_false(raw).strip()
        if not l:
            continue
        st = is_section_header(l)
        if st is not None:
            flush()
            cur_type = st
            continue
        if re.match(r'^[（(][一二三四五六七八九十][)）]', l):
            flush()
            continue
        if is_numbered_start(l) or re.search(r'[（(]\s*[)）]', l):
            flush()
            block.append(l)
            continue
        block.append(l)
    flush()
    return qs

def build_from_block(block, cur_type):
    stem_raw = block[0]
    qtype = cur_type
    em = explicit_type_marker(stem_raw)
    if em is not None:
        qtype = em

    stem = clean_stem(stem_raw)
    emb, is_judge = letters_from_paren(stem_raw)
    if emb is not None:
        stem = remove_ans_paren(stem)
        if is_judge:
            qtype = 'judge'
            answer = emb
        else:
            answer = emb
    else:
        answer = None

    options = []
    for l in block[1:]:
        av = parse_answer_line(l)
        if av is not None:
            answer = av
            continue
        inl = split_inline_options(l)
        if inl:
            options.extend(inl)
            continue
        letter, rest = strip_opt_prefix(l)
        if letter is not None:
            options.append((letter, rest))
            continue
        stem = stem + ' ' + ws(l)

    if qtype == 'judge':
        return make_q('judge', stem, [], answer)
    return make_q(qtype, stem, options, answer)

# ---------------------------------------------------------------- bio safety

def parse_bio(text):
    lines = [strip_false(l).strip() for l in text.splitlines()]
    qs = []
    cur_type = 'single'
    block = []
    def flush():
        nonlocal block
        if block:
            q = build_bio_block(block, cur_type)
            if q:
                qs.append(q)
            block = []
    for l in lines:
        if not l:
            flush()
            continue
        st = is_section_header(l)
        if st is not None:
            flush()
            cur_type = st
            continue
        if l.startswith('生物安全（') or l in ('非专业题',):
            continue
        if cur_type == 'single':
            j = judge_from_paren(l)
            lett, _ = letters_from_paren(l)
            if lett and not j and re.search(r'[（(]\s*[A-E]\s*[)）]', l):
                flush()
                block.append(l)
                continue
            block.append(l)
            continue
        elif cur_type == 'multi':
            if re.search(r'[（(]\s*[)）]', l) or re.match(r'^\s*\d+[.、]', l):
                flush()
                block.append(l)
                continue
            block.append(l)
            continue
        else:  # judge
            if re.match(r'^\s*\d+[.、]', l) or re.search(r'[（(]\s*(对|错|√|×|正确|错误)\s*[)）]', l):
                flush()
                block.append(l)
                continue
            block.append(l)
            continue
    flush()
    return qs

def build_bio_block(block, cur_type):
    if cur_type == 'single':
        stem_raw = block[0]
        emb, isj = letters_from_paren(stem_raw)
        stem = remove_ans_paren(stem_raw)
        answer = emb
        options = []
        for l in block[1:]:
            letter, rest = strip_opt_prefix(l)
            if letter is not None:
                options.append((letter, rest))
            else:
                options.append((None, l))
        letters = ['A', 'B', 'C', 'D', 'E', 'F']
        opts = []
        for idx, (letter, txt) in enumerate(options):
            L = letter if letter else letters[idx]
            opts.append((L, txt))
        return make_q('single', stem, opts, answer)
    elif cur_type == 'multi':
        stem_raw = block[0]
        emb, isj = letters_from_paren(stem_raw)
        stem = clean_stem(stem_raw)
        stem = remove_ans_paren(stem)
        answer = None
        options = []
        for l in block[1:]:
            av = parse_answer_line(l)
            if av is not None:
                answer = av
                continue
            inl = split_inline_options(l)
            if inl:
                options.extend(inl)
                continue
            letter, rest = strip_opt_prefix(l)
            if letter is not None:
                options.append((letter, rest))
                continue
            stem = stem + ' ' + ws(l)
        if answer is None and emb is not None and not isj:
            answer = emb
        return make_q('multi', stem, options, answer)
    else:
        stem_raw = ' '.join(block)
        j = judge_from_paren(stem_raw)
        stem = re.sub(r'[（(]\s*(对|错|√|×|正确|错误)\s*[)）]', '', stem_raw)
        stem = clean_stem(stem)
        stem = ws(stem)
        return make_q('judge', stem, [], j)

# ---------------------------------------------------------------- nutrition

def parse_nutrition(text):
    lines = [strip_false(l).strip() for l in text.splitlines()]
    key_idx = None
    for i, l in enumerate(lines):
        if '答案提示' in l or l.startswith('答案提示'):
            key_idx = i
            break
    body = lines[:key_idx] if key_idx is not None else lines
    key = lines[key_idx:] if key_idx is not None else []

    single_key, multi_key, judge_key = {}, {}, {}
    cur_key = None
    for l in key:
        if '单选' in l and ('多选' not in l):
            cur_key = single_key
            continue
        if '多选' in l:
            cur_key = multi_key
            continue
        if '判断' in l:
            cur_key = judge_key
            continue
        if cur_key is None:
            continue
        for m in re.finditer(r'(\d+)\s*[.．]\s*([A-E√×]+)', l):
            cur_key[int(m.group(1))] = m.group(2).strip()

    qs = []
    cur = 'single'
    n = {'single': 0, 'multi': 0, 'judge': 0}
    i = 0
    body_len = len(body)
    while i < body_len:
        l = body[i]
        if not l:
            i += 1
            continue
        st = is_section_header(l)
        if st is not None:
            cur = st
            i += 1
            continue
        if '知识竞赛' in l or l.startswith('营养与食品'):
            i += 1
            continue
        if re.search(r'[（(]\s*[)）]', l):
            stem = clean_stem(l)
            stem = remove_ans_paren(stem).strip().lstrip('*').strip()
            opts = []
            j = i + 1
            if j < body_len and body[j]:
                inl = split_inline_options(body[j])
                if inl:
                    opts = inl
                    i = j
            n[cur] += 1
            idx = n[cur]
            if cur == 'judge':
                ans = judge_key.get(idx)
                if ans == '√':
                    ans = 'T'
                elif ans == '×':
                    ans = 'F'
                qs.append(make_q('judge', stem, [], ans))
            else:
                ans = single_key.get(idx) if cur == 'single' else multi_key.get(idx)
                qs.append(make_q(cur, stem, opts, ans))
        i += 1
    return qs

# ---------------------------------------------------------------- main

def build():
    subjects = [
        {'id': 'micro', 'name': '微生物与毒理', 'icon': '🦠', 'questions': parse_numbered(read('2026微生物与毒理非专业组.txt'))},
        {'id': 'epi', 'name': '流行病学', 'icon': '📊', 'questions': parse_numbered(read('2026流行病学非专业组.txt'))},
        {'id': 'mental', 'name': '心理健康', 'icon': '🧠', 'questions': parse_numbered(read('2026心理健康非专业组.txt'))},
        {'id': 'drug', 'name': '禁毒知识', 'icon': '🚭', 'questions': parse_numbered(read('2026禁毒知识.txt'))},
        {'id': 'aids', 'name': '预防艾滋病', 'icon': '🎗️', 'questions': parse_numbered(read('2026预防艾滋病专题.txt'))},
        {'id': 'bio', 'name': '生物安全', 'icon': '🧬', 'questions': parse_bio(read('2026生物安全非专业组.txt'))},
        {'id': 'nutrition', 'name': '营养与食品卫生', 'icon': '🥗', 'questions': parse_nutrition(read('2026营养与食品卫生.txt'))},
    ]
    # post-process: reclassify multi by answer length
    for s in subjects:
        for q in s['questions']:
            a = q.get('answer') or ''
            if q['type'] == 'single' and len(a) > 1 and set(a.upper()) <= set('ABCDE'):
                q['type'] = 'multi'

    # targeted patches: questions whose option letter prefixes were lost in extraction
    def patch(subj_id, contains, **fields):
        subj = next(s for s in subjects if s['id'] == subj_id)
        for q in subj['questions']:
            if contains in q['stem']:
                q.update(fields)
                return q
        return None

    patch('aids', '艾滋病疫情由',
          stem='艾滋病疫情由（ ）人民政府卫生主管部门统一公布，其他任何单位和个人不得公布',
          options=['国家级', '省级', '市级', '县、区级'], answer='B')
    patch('aids', '首先报道世界上第一例艾滋病',
          stem='1981年，哪个国家首先报道世界上第一例艾滋病？',
          options=['中国', '泰国', '美国', '南非'], answer='C')
    patch('nutrition', '牛乳和母乳比较',
          options=['牛乳的乳糖含量低于母乳', '牛乳的钙含量低于母乳',
                   '牛乳的酪蛋白含量低于母乳', '牛乳的脂肪含量低于母乳'], answer='A')
    patch('bio', '埃博拉病毒',
          options=['BSL-1实验室', 'BSL-2实验室', 'BSL-3实验室', 'BSL-4实验室'], answer='D')
    patch('mental', '大学生心理健康日',
          options=['5.25', '5.24', '6.24', '6.25'], answer='A')
    patch('mental', '心理紧张的征兆',
          options=['食欲过盛', '颈背肌肉紧张', '学习力不从心', '注意力难以集中'], answer='ABD')
    patch('mental', '大学生的素质包括',
          options=['思想道德素质', '文化素质', '专业素质', '身体心理素质'], answer='ABCD')
    patch('epi', '心肺复苏',
          stem='实施现场心肺复苏时，成年伤员胸外心脏按压每分钟的次数为',
          options=['50～60 次', '60～80 次', '80～90 次', '90～100 次'], answer='D')

    # clean stems: strip type markers and embedded answer parens anywhere
    def final_clean_stem(s):
        s = re.sub(r'[（(]\s*(?:单选题|多选题|判断题|单项选择|多项选择|单选|多选|判断)\s*[)）]', '', s)
        s = re.sub(r'[（(]\s*[A-Ea-e](?:\s*[、,，]?\s*[A-Ea-e])*\s*[)）]', '', s)
        s = re.sub(r'[（(]\s*(?:对|错|√|×|正确|错误)\s*[)）]', '', s)
        s = re.sub(r'[（(]\s*[)）]\s*[。.]?\s*$', '', s)
        return ws(s)
    for s in subjects:
        for q in s['questions']:
            q['stem'] = final_clean_stem(q['stem'])

    # auto-generate brief explanations for questions without one
    for s in subjects:
        for q in s['questions']:
            if not q.get('explain'):
                q['explain'] = gen_explain(q)
    return subjects

if __name__ == '__main__':
    subs = build()
    total = 0
    for s in subs:
        types = {}
        bad = 0
        for q in s['questions']:
            types[q['type']] = types.get(q['type'], 0) + 1
            if q['type'] != 'judge' and (not q.get('options') or not q.get('answer')):
                bad += 1
            if q['type'] == 'judge' and not q.get('answer'):
                bad += 1
        total += len(s['questions'])
        print(f"{s['name']}: {len(s['questions'])} total {types}  (missing opt/ans: {bad})")
    print('TOTAL:', total)
    os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
    with io.open(os.path.join(ROOT, 'data', 'questions.json'), 'w', encoding='utf-8') as f:
        json.dump(subs, f, ensure_ascii=False, indent=1)
    print('written questions.json')
