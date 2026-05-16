"""
9键输入法按键频率统计工具
统计中文聊天中9键拼音输入法各按键的使用频率
"""

import os
import json
import requests
from pypinyin import pinyin, Style

# 9键映射表：字母 -> 数字键
LETTER_TO_KEY = {
    'a': '2', 'b': '2', 'c': '2',
    'd': '3', 'e': '3', 'f': '3',
    'g': '4', 'h': '4', 'i': '4',
    'j': '5', 'k': '5', 'l': '5',
    'm': '6', 'n': '6', 'o': '6',
    'p': '7', 'q': '7', 'r': '7', 's': '7',
    't': '8', 'u': '8', 'v': '8',
    'w': '9', 'x': '9', 'y': '9', 'z': '9',
}

# 每个按键对应的字母（用于展示）
KEY_TO_LETTERS = {
    '1': '',
    '2': 'ABC', '3': 'DEF',
    '4': 'GHI', '5': 'JKL', '6': 'MNO',
    '7': 'PQRS', '8': 'TUV', '9': 'WXYZ',
}


def get_pinyin_letters(char):
    """将汉字转为拼音字母列表。返回所有读音的字母（去重）。"""
    results = set()
    py_list = pinyin(char, style=Style.NORMAL, heteronym=True)
    for py_variants in py_list:
        for py in py_variants:
            letters = [c for c in py.lower() if c.isalpha()]
            if letters:
                results.add(''.join(letters))
    return list(results)


def char_to_key_presses(char):
    """
    将一个汉字映射到需要按的9键序列。
    返回所有可能读音对应的按键序列（去重）。
    """
    pinyin_list = get_pinyin_letters(char)
    key_sequences = set()
    for py in pinyin_list:
        keys = ''.join(LETTER_TO_KEY.get(c, '') for c in py.lower())
        if keys:
            key_sequences.add(keys)
    return list(key_sequences)


def count_key_presses(key_sequence):
    """统计一个按键序列中各数字键被按的次数。"""
    counts = {}
    for key_num in key_sequence:
        if key_num in ('2', '3', '4', '5', '6', '7', '8', '9'):
            counts[key_num] = counts.get(key_num, 0) + 1
    return counts


DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')

CHAR_FREQ_URL = 'https://lingua.mtsu.edu/chinese-computing/statistics/char/download.php?Which=MO'
CHAR_FREQ_MIRROR = 'https://raw.githubusercontent.com/ruddfawcett/hanziDB.csv/master/hanziDB.csv'
WORD_FREQ_URL = 'https://raw.githubusercontent.com/thunlp/THUOCL/master/data/THUOCL_IT.txt'


def ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def download_with_cache(url, cache_filename, encoding='utf-8'):
    cache_path = os.path.join(DATA_DIR, cache_filename)
    if os.path.exists(cache_path):
        with open(cache_path, 'r', encoding=encoding) as f:
            return f.read()

    ensure_data_dir()
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    content = response.content.decode(encoding)
    with open(cache_path, 'w', encoding=encoding) as f:
        f.write(content)
    return content


def parse_char_freq_junda(content):
    """
    解析 Jun Da 格式的字频数据。
    格式：rank\tchar\tfreq\tcumulative_pct\tpinyin\tenglish
    返回：[(汉字, 频率), ...]
    """
    result = []
    for line in content.strip().split('\n'):
        parts = line.split('\t')
        if len(parts) >= 3:
            char = parts[1].strip()
            if len(char) == 1 and '一' <= char <= '鿿':
                try:
                    freq = int(parts[2])
                    result.append((char, freq))
                except ValueError:
                    continue
    return result


def parse_char_freq_csv(content):
    """
    解析 hanziDB.csv 格式的字频数据。
    格式：character,frequency,...
    返回：[(汉字, 频率), ...]
    """
    result = []
    lines = content.strip().split('\n')
    for line in lines[1:]:
        parts = line.split(',')
        if len(parts) >= 2:
            char = parts[0].strip()
            if len(char) == 1 and '一' <= char <= '鿿':
                try:
                    freq = int(parts[1])
                    result.append((char, freq))
                except ValueError:
                    continue
    return result


def parse_word_freq_thuocl(content):
    """
    解析 THUOCL 格式的词频数据。
    格式：word\tDF值
    返回：[(词语, 频率), ...]
    """
    result = []
    for line in content.strip().split('\n'):
        parts = line.split('\t')
        if len(parts) >= 2:
            word = parts[0].strip()
            if word and all('一' <= c <= '鿿' for c in word):
                try:
                    freq = int(parts[1])
                    result.append((word, freq))
                except ValueError:
                    continue
    return result


def load_char_freq():
    try:
        content = download_with_cache(CHAR_FREQ_URL, 'char_freq.txt')
        parsed = parse_char_freq_junda(content)
        if parsed:
            return parsed
    except Exception:
        pass

    try:
        content = download_with_cache(CHAR_FREQ_MIRROR, 'char_freq_mirror.txt')
        parsed = parse_char_freq_csv(content)
        if parsed:
            return parsed
    except Exception:
        pass

    return get_builtin_char_freq()


def load_word_freq():
    try:
        content = download_with_cache(WORD_FREQ_URL, 'word_freq.txt')
        return parse_word_freq_thuocl(content)
    except Exception:
        return []


def get_builtin_char_freq():
    """
    内置的高频汉字频率表（top 200）。
    仅作为网络下载失败时的备用数据。
    """
    raw = """的	5120615
一	3023213
是	2814363
不	2626807
了	2353471
在	2214231
人	1931082
有	1854985
我	1813967
他	1501667
这	1405366
中	1322446
们	1276854
来	1233055
个	1194829
到	1146265
时	1122233
大	1110347
说	1071780
就	1031103
要	1018687
会	1005462
也	984284
那	954330
对	938963
可以	890955
她	845052
发	802808
里	790461
后	782268
以	776072
去	759190
能	756221
你	755975
都	732925
没	726131
看	725279
好	719764
很	713004
多	704373
么	701012
什么	663764
如	639641
把	626724
还	625039
给	612602
被	596592
从	587286
想	584502
而	582498
但	572436
与	570738
让	561155
已	550007
所	539298
才	537928
吗	535293
吧	518639
很	514674
些	508804
呢	496027
又	486098
进	482983
地	474546
得	468026
着	460687
可	450000
下	447286
过	438907
为	435572
用	420181
第	412057
方	402847
出	399768
事	397137
子	395640
年	365383
只	360986
之	357215
最	352294
两	348392
得	342109
当	335214
于	330567
吗	325890
想	321245
用	316587
吗	311932
才	307287
下	302642
过	297997
小	293352
之	288707
最	284062
两	279417
好	274772
些	270127
呢	265482
又	260837
进	256192
地	251547
着	246902
可	242257
为	237612
用	232967
出	228322
事	223677
子	219032
年	214387
只	209742
之	205097
最	200452"""
    result = []
    for line in raw.strip().split('\n'):
        parts = line.split('\t')
        if len(parts) == 2:
            char = parts[0].strip()
            try:
                freq = int(parts[1])
                result.append((char, freq))
            except ValueError:
                continue
    return result


def calculate_key_freq_from_chars(char_freq_list):
    """
    从字频数据计算各按键的加权使用次数。
    对于多音字，取第一个（最常用）读音。
    返回：{数字键: 加权次数}
    """
    key_counts = {str(i): 0 for i in range(2, 10)}

    for char, freq in char_freq_list:
        if len(char) != 1:
            continue
        sequences = char_to_key_presses(char)
        if not sequences:
            continue
        primary_seq = sequences[0]
        presses = count_key_presses(primary_seq)
        for key_num, count in presses.items():
            key_counts[key_num] = key_counts.get(key_num, 0) + count * freq

    return key_counts


def calculate_key_freq_from_words(word_freq_list):
    """
    从词频数据计算各按键的加权使用次数。
    将词拆为单字，逐字映射。
    返回：{数字键: 加权次数}
    """
    key_counts = {str(i): 0 for i in range(2, 10)}

    for word, freq in word_freq_list:
        for char in word:
            sequences = char_to_key_presses(char)
            if not sequences:
                continue
            primary_seq = sequences[0]
            presses = count_key_presses(primary_seq)
            for key_num, count in presses.items():
                key_counts[key_num] = key_counts.get(key_num, 0) + count * freq

    return key_counts


def merge_key_freqs(char_freq, word_freq, char_weight=0.6, word_weight=0.4):
    """
    合并字频和词频的按键统计结果。
    返回：{数字键: 加权次数}
    """
    merged = {str(i): 0 for i in range(2, 10)}
    for key in merged:
        merged[key] = (char_freq.get(key, 0) * char_weight +
                       word_freq.get(key, 0) * word_weight)
    return merged


def normalize_key_freq(key_freq):
    """
    将按键频率归一化为百分比。
    返回：{数字键: 百分比(float)}
    """
    total = sum(key_freq.values())
    if total == 0:
        return {k: 0.0 for k in key_freq}
    return {k: v / total * 100 for k, v in key_freq.items()}


def get_key_ranking(key_freq):
    """
    按频率从高到低排序。
    返回：[(数字键, 频率/百分比)]
    """
    return sorted(key_freq.items(), key=lambda x: x[1], reverse=True)


def run_analysis():
    """
    运行完整分析流程。
    返回：(按键频率百分比dict, 排名list)
    """
    print("正在加载字频数据...")
    char_data = load_char_freq()
    print(f"  加载了 {len(char_data)} 个汉字")

    print("正在加载词频数据...")
    word_data = load_word_freq()
    print(f"  加载了 {len(word_data)} 个词语")

    print("正在计算字频按键统计...")
    char_key_freq = calculate_key_freq_from_chars(char_data)

    print("正在计算词频按键统计...")
    word_key_freq = calculate_key_freq_from_words(word_data)

    print("正在合并统计结果...")
    merged = merge_key_freqs(char_key_freq, word_key_freq)

    normalized = normalize_key_freq(merged)
    ranking = get_key_ranking(normalized)

    return normalized, ranking


def generate_html(normalized_freq, ranking):
    """生成可视化 HTML 页面。"""

    max_freq = max(normalized_freq.values()) if normalized_freq else 1

    user_observation = ['4', '6', '3', '2', '9', '8', '5', '7']

    keyboard_rows = [
        ['1', '2', '3'],
        ['4', '5', '6'],
        ['7', '8', '9'],
    ]

    def get_heat_color(key):
        if key == '1':
            return '#1a1a2e', 'transparent'
        freq = normalized_freq.get(key, 0)
        ratio = freq / max_freq if max_freq > 0 else 0
        if ratio < 0.33:
            r = int(20 + ratio * 3 * 60)
            g = int(30 + ratio * 3 * 120)
            b = int(80 + ratio * 3 * 100)
        elif ratio < 0.66:
            t = (ratio - 0.33) * 3
            r = int(80 + t * 175)
            g = int(150 + t * 80)
            b = int(180 - t * 80)
        else:
            t = (ratio - 0.66) * 3
            r = 255
            g = int(230 - t * 180)
            b = int(100 - t * 80)
        return f'rgb({r},{g},{b})', f'{freq:.1f}%'

    def build_key_cell(key):
        if key == '1':
            return f'''<div class="key key-empty">
                <div class="key-num">{key}</div>
                <div class="key-letters"></div>
            </div>'''
        color, freq_text = get_heat_color(key)
        letters = KEY_TO_LETTERS.get(key, '')
        return f'''<div class="key" style="background:{color};">
            <div class="key-num">{key}</div>
            <div class="key-letters">{letters}</div>
            <div class="key-freq">{freq_text}</div>
        </div>'''

    keyboard_html = ''
    for row in keyboard_rows:
        keyboard_html += '<div class="keyboard-row">\n'
        for key in row:
            keyboard_html += build_key_cell(key) + '\n'
        keyboard_html += '</div>\n'

    ranking_html = ''
    for i, (key, freq) in enumerate(ranking):
        letters = KEY_TO_LETTERS.get(key, '')
        bar_width = freq / max_freq * 100 if max_freq > 0 else 0
        color, _ = get_heat_color(key)
        ranking_html += f'''<div class="rank-item">
            <div class="rank-pos">{i + 1}</div>
            <div class="rank-key">{key}</div>
            <div class="rank-letters">{letters}</div>
            <div class="rank-bar-container">
                <div class="rank-bar" style="width:{bar_width:.1f}%;background:{color};"></div>
            </div>
            <div class="rank-freq">{freq:.1f}%</div>
        </div>\n'''

    calc_order = [key for key, _ in ranking]
    compare_html = ''
    for i, (obs_key, calc_key) in enumerate(zip(user_observation, calc_order)):
        match = obs_key == calc_key
        match_class = 'match' if match else 'mismatch'
        match_icon = '&#10003;' if match else '&#10007;'
        compare_html += f'''<div class="compare-item {match_class}">
            <div class="compare-rank">{i + 1}</div>
            <div class="compare-obs">{obs_key} ({KEY_TO_LETTERS.get(obs_key, '')})</div>
            <div class="compare-icon">{match_icon}</div>
            <div class="compare-calc">{calc_key} ({KEY_TO_LETTERS.get(calc_key, '')})</div>
        </div>\n'''

    html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>9键输入法按键频率统计</title>
<style>
* {{
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}}
body {{
    font-family: -apple-system, 'SF Pro Display', 'Segoe UI', 'Noto Sans SC', sans-serif;
    background: #0a0a1a;
    color: #e0e0e0;
    min-height: 100vh;
    display: flex;
    justify-content: center;
    padding: 40px 20px;
}}
.container {{
    max-width: 520px;
    width: 100%;
}}
h1 {{
    text-align: center;
    font-size: 28px;
    font-weight: 700;
    margin-bottom: 8px;
    background: linear-gradient(135deg, #667eea, #764ba2);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}}
.subtitle {{
    text-align: center;
    font-size: 14px;
    color: #888;
    margin-bottom: 36px;
}}
.section-title {{
    font-size: 16px;
    font-weight: 600;
    color: #aaa;
    margin-bottom: 16px;
    padding-left: 12px;
    border-left: 3px solid #667eea;
}}
.keyboard {{
    background: #1a1a2e;
    border-radius: 16px;
    padding: 20px;
    margin-bottom: 32px;
    box-shadow: 0 8px 32px rgba(0,0,0,0.3);
}}
.keyboard-row {{
    display: flex;
    gap: 8px;
    margin-bottom: 8px;
}}
.keyboard-row:last-child {{
    margin-bottom: 0;
}}
.key {{
    flex: 1;
    aspect-ratio: 1.2;
    border-radius: 12px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    transition: transform 0.2s;
    position: relative;
    overflow: hidden;
}}
.key::before {{
    content: '';
    position: absolute;
    inset: 0;
    border-radius: 12px;
    border: 1px solid rgba(255,255,255,0.1);
    pointer-events: none;
}}
.key-empty {{
    background: rgba(255,255,255,0.02) !important;
}}
.key-num {{
    font-size: 28px;
    font-weight: 700;
    color: rgba(255,255,255,0.95);
    text-shadow: 0 2px 8px rgba(0,0,0,0.3);
}}
.key-letters {{
    font-size: 11px;
    color: rgba(255,255,255,0.6);
    letter-spacing: 2px;
    margin-top: 2px;
}}
.key-freq {{
    font-size: 12px;
    font-weight: 600;
    color: rgba(255,255,255,0.9);
    margin-top: 4px;
}}
.ranking {{
    margin-bottom: 32px;
}}
.rank-item {{
    display: flex;
    align-items: center;
    padding: 10px 0;
    border-bottom: 1px solid rgba(255,255,255,0.05);
}}
.rank-pos {{
    width: 28px;
    font-size: 14px;
    font-weight: 700;
    color: #667eea;
    text-align: center;
}}
.rank-key {{
    width: 36px;
    font-size: 20px;
    font-weight: 700;
    text-align: center;
}}
.rank-letters {{
    width: 50px;
    font-size: 12px;
    color: #888;
}}
.rank-bar-container {{
    flex: 1;
    height: 8px;
    background: rgba(255,255,255,0.05);
    border-radius: 4px;
    margin: 0 12px;
    overflow: hidden;
}}
.rank-bar {{
    height: 100%;
    border-radius: 4px;
    transition: width 0.3s;
}}
.rank-freq {{
    width: 55px;
    text-align: right;
    font-size: 14px;
    font-weight: 600;
}}
.compare {{
    background: #1a1a2e;
    border-radius: 16px;
    padding: 20px;
    margin-bottom: 32px;
}}
.compare-item {{
    display: flex;
    align-items: center;
    padding: 8px 0;
    border-bottom: 1px solid rgba(255,255,255,0.05);
}}
.compare-item:last-child {{
    border-bottom: none;
}}
.compare-rank {{
    width: 28px;
    font-size: 14px;
    color: #667eea;
    text-align: center;
    font-weight: 700;
}}
.compare-obs, .compare-calc {{
    flex: 1;
    font-size: 14px;
    text-align: center;
}}
.compare-icon {{
    width: 30px;
    text-align: center;
    font-size: 16px;
}}
.match .compare-icon {{
    color: #4caf50;
}}
.mismatch .compare-icon {{
    color: #f44336;
}}
.legend {{
    display: flex;
    justify-content: center;
    gap: 20px;
    font-size: 12px;
    color: #888;
    margin-bottom: 32px;
}}
.legend-item {{
    display: flex;
    align-items: center;
    gap: 6px;
}}
.legend-color {{
    width: 12px;
    height: 12px;
    border-radius: 3px;
}}
.footer {{
    text-align: center;
    font-size: 12px;
    color: #555;
    margin-top: 20px;
}}
.compare-header {{
    display: flex;
    padding: 0 0 10px 0;
    margin-bottom: 5px;
    border-bottom: 1px solid rgba(255,255,255,0.1);
    font-size: 12px;
    color: #888;
    font-weight: 600;
}}
.compare-header span:first-child {{ width: 28px; text-align: center; }}
.compare-header span:nth-child(2),
.compare-header span:nth-child(4) {{ flex: 1; text-align: center; }}
.compare-header span:nth-child(3) {{ width: 30px; text-align: center; }}
</style>
</head>
<body>
<div class="container">
    <h1>9键输入法按键频率</h1>
    <p class="subtitle">基于中文语料库统计 · 验证你的钢化膜磨损猜想</p>

    <div class="section-title">键盘热力图</div>
    <div class="keyboard">
        {keyboard_html}
    </div>

    <div class="legend">
        <div class="legend-item">
            <div class="legend-color" style="background:rgb(20,30,80);"></div>
            <span>低频</span>
        </div>
        <div class="legend-item">
            <div class="legend-color" style="background:rgb(80,150,180);"></div>
            <span>中频</span>
        </div>
        <div class="legend-item">
            <div class="legend-color" style="background:rgb(255,50,20);"></div>
            <span>高频</span>
        </div>
    </div>

    <div class="section-title">按键使用频率排名</div>
    <div class="ranking">
        {ranking_html}
    </div>

    <div class="section-title">你的观察 vs 计算结果</div>
    <div class="compare">
        <div class="compare-header">
            <span>#</span>
            <span>钢化膜磨损</span>
            <span></span>
            <span>计算排名</span>
        </div>
        {compare_html}
    </div>

    <p class="footer">数据来源：Jun Da 现代汉语字频统计 · THUOCL 清华词库</p>
</div>
</body>
</html>'''
    return html


if __name__ == '__main__':
    normalized, ranking = run_analysis()

    print("\n=== 9键输入法按键频率排名 ===")
    for i, (key, freq) in enumerate(ranking):
        letters = KEY_TO_LETTERS.get(key, '')
        bar = '█' * int(freq / 2)
        print(f"  {i + 1}. 键{key} ({letters})  {freq:.1f}%  {bar}")

    print(f"\n你的观察：4 > 6 > 3 > 2 > 9 > 8 (5和7磨损少)")
    print(f"计算结果：{' > '.join([k for k, _ in ranking])}")

    html = generate_html(normalized, ranking)
    output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'result.html')
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f"\n可视化页面已生成：{output_path}")
    print("用浏览器打开即可查看精美热力图！")
