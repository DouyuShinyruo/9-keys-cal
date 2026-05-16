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
