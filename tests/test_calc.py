import pytest
from calc import (
    LETTER_TO_KEY, KEY_TO_LETTERS,
    get_pinyin_letters, char_to_key_presses, count_key_presses,
)


class TestLetterToKeyMapping:
    def test_a_maps_to_2(self):
        assert LETTER_TO_KEY['a'] == '2'

    def test_g_maps_to_4(self):
        assert LETTER_TO_KEY['g'] == '4'

    def test_all_26_letters_mapped(self):
        assert len(LETTER_TO_KEY) == 26

    def test_key_2_has_abc(self):
        for letter in 'abc':
            assert LETTER_TO_KEY[letter] == '2'


class TestKeyToLetters:
    def test_key_4_has_ghi(self):
        assert KEY_TO_LETTERS['4'] == 'GHI'

    def test_key_7_has_pqrs(self):
        assert KEY_TO_LETTERS['7'] == 'PQRS'


class TestPinyinConversion:
    def test_de(self):
        result = get_pinyin_letters('的')
        assert 'de' in result

    def test_wo(self):
        result = get_pinyin_letters('我')
        assert 'wo' in result

    def test_shi(self):
        result = get_pinyin_letters('是')
        assert 'shi' in result

    def test_ni(self):
        result = get_pinyin_letters('你')
        assert 'ni' in result


class TestCharToKeyPresses:
    def test_de_maps_correctly(self):
        sequences = char_to_key_presses('的')
        assert '33' in sequences

    def test_wo_maps_correctly(self):
        sequences = char_to_key_presses('我')
        assert '96' in sequences

    def test_shi_maps_correctly(self):
        sequences = char_to_key_presses('是')
        assert '744' in sequences


class TestCountKeyPresses:
    def test_simple_sequence(self):
        result = count_key_presses('33')
        assert result == {'3': 2}

    def test_multi_key(self):
        result = count_key_presses('744')
        assert result == {'7': 1, '4': 2}

    def test_single_key(self):
        result = count_key_presses('96')
        assert result == {'9': 1, '6': 1}


from calc import (
    parse_char_freq_junda, parse_char_freq_csv,
    parse_word_freq_thuocl, get_builtin_char_freq,
)


class TestParseCharFreqJunDa:
    def test_basic_parsing(self):
        content = "1\t的\t5120615\t4.01\tde5\t(possessive particle)/of"
        result = parse_char_freq_junda(content)
        assert result == [('的', 5120615)]

    def test_skips_non_hanzi(self):
        content = "1\t的\t5120615\t4.01\tde5\tof\n2\tA\t100\t0.1\ta\ta"
        result = parse_char_freq_junda(content)
        assert len(result) == 1
        assert result[0] == ('的', 5120615)

    def test_empty_content(self):
        result = parse_char_freq_junda("")
        assert result == []


class TestParseCharFreqCSV:
    def test_basic_parsing(self):
        content = "character,frequency,usage\n的,5120615,4.01%"
        result = parse_char_freq_csv(content)
        assert result == [('的', 5120615)]

    def test_skips_header(self):
        content = "char,freq\n的,100"
        result = parse_char_freq_csv(content)
        assert result == [('的', 100)]


class TestParseWordFreq:
    def test_basic_parsing(self):
        content = "字符串\t395499\n初始化\t372767"
        result = parse_word_freq_thuocl(content)
        assert result == [('字符串', 395499), ('初始化', 372767)]

    def test_skips_non_chinese(self):
        content = "字符串\t395499\nJava\t100"
        result = parse_word_freq_thuocl(content)
        assert len(result) == 1


class TestBuiltinCharFreq:
    def test_has_data(self):
        data = get_builtin_char_freq()
        assert len(data) > 100

    def test_most_frequent_is_de(self):
        data = get_builtin_char_freq()
        assert data[0][0] == '的'


from calc import (
    calculate_key_freq_from_chars, calculate_key_freq_from_words,
    merge_key_freqs, normalize_key_freq, get_key_ranking,
)


class TestCalculateKeyFreqFromChars:
    def test_single_char(self):
        """我(wo) -> w=9, o=6, 频率100 -> key 9=100, key 6=100"""
        data = [('我', 100)]
        result = calculate_key_freq_from_chars(data)
        assert result['9'] == 100
        assert result['6'] == 100

    def test_multiple_chars(self):
        """我(wo, key9+6, freq100) + 人(ren, key7+3+6, freq50)"""
        data = [('我', 100), ('人', 50)]
        result = calculate_key_freq_from_chars(data)
        assert result['9'] == 100
        assert result['6'] == 150   # 我(o->6)=100 + 人(n->6)=50
        assert result['7'] == 50
        assert result['3'] == 50

    def test_all_keys_initialized(self):
        data = [('的', 100)]
        result = calculate_key_freq_from_chars(data)
        for key in [str(i) for i in range(2, 10)]:
            assert key in result

    def test_skips_multi_char_entries(self):
        data = [('我们', 100)]
        result = calculate_key_freq_from_chars(data)
        assert all(v == 0 for v in result.values())


class TestNormalizeKeyFreq:
    def test_percentages_sum_to_100(self):
        freq = {'2': 100, '3': 200, '4': 300, '5': 50,
                '6': 150, '7': 80, '8': 70, '9': 50}
        result = normalize_key_freq(freq)
        assert abs(sum(result.values()) - 100) < 0.01

    def test_zero_total(self):
        freq = {'2': 0, '3': 0, '4': 0, '5': 0,
                '6': 0, '7': 0, '8': 0, '9': 0}
        result = normalize_key_freq(freq)
        assert all(v == 0.0 for v in result.values())


class TestGetKeyRanking:
    def test_sorted_descending(self):
        freq = {'2': 10, '3': 30, '4': 20}
        ranking = get_key_ranking(freq)
        assert ranking[0][0] == '3'
        assert ranking[1][0] == '4'
        assert ranking[2][0] == '2'


class TestMergeKeyFreqs:
    def test_weighted_merge(self):
        char = {'3': 100}
        word = {'3': 200}
        merged = merge_key_freqs(char, word, 0.6, 0.4)
        assert abs(merged['3'] - (100 * 0.6 + 200 * 0.4)) < 0.01


from calc import generate_html


class TestGenerateHtml:
    def test_generates_valid_html(self):
        freq = {'2': 10, '3': 15, '4': 20, '5': 5,
                '6': 18, '7': 3, '8': 12, '9': 17}
        ranking = sorted(freq.items(), key=lambda x: x[1], reverse=True)
        html = generate_html(freq, ranking)
        assert '<!DOCTYPE html>' in html
        assert '</html>' in html

    def test_contains_all_keys(self):
        freq = {'2': 10, '3': 15, '4': 20, '5': 5,
                '6': 18, '7': 3, '8': 12, '9': 17}
        ranking = sorted(freq.items(), key=lambda x: x[1], reverse=True)
        html = generate_html(freq, ranking)
        for key in [str(i) for i in range(2, 10)]:
            assert f'">{key}</div>' in html

    def test_contains_comparison(self):
        freq = {'2': 10, '3': 15, '4': 20, '5': 5,
                '6': 18, '7': 3, '8': 12, '9': 17}
        ranking = sorted(freq.items(), key=lambda x: x[1], reverse=True)
        html = generate_html(freq, ranking)
        assert '钢化膜磨损' in html
