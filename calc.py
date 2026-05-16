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
