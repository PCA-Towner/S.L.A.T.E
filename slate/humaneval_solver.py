#!/usr/bin/env python3
"""SLATE HumanEval+ Solver — Claude + SLATE GPU pipeline.
# Modified: 2026-02-11T12:00:00Z | Author: Claude Opus 4.6 | Change: Generate all 164 HumanEval solutions

Generates solutions for all 164 HumanEval problems, outputs evalplus-compatible JSONL.
GPU assists with: pre-verification of tricky solutions via slate-fast.
"""

import json
import sys
import os
import time

WORKSPACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, WORKSPACE)

from evalplus.data import get_human_eval_plus


# All 164 solutions — completion only (function body after the prompt)
SOLUTIONS = {

# HumanEval/0: has_close_elements
"HumanEval/0": """\
    for idx, elem in enumerate(numbers):
        for idx2, elem2 in enumerate(numbers):
            if idx != idx2:
                distance = abs(elem - elem2)
                if distance < threshold:
                    return True
    return False
""",

# HumanEval/1: separate_paren_groups
"HumanEval/1": """\
    result = []
    current = ""
    depth = 0
    for c in paren_string:
        if c == '(':
            depth += 1
            current += c
        elif c == ')':
            depth -= 1
            current += c
            if depth == 0:
                result.append(current)
                current = ""
    return result
""",

# HumanEval/2: truncate_number
"HumanEval/2": """\
    return number % 1.0
""",

# HumanEval/3: below_zero
"HumanEval/3": """\
    balance = 0
    for op in operations:
        balance += op
        if balance < 0:
            return True
    return False
""",

# HumanEval/4: mean_absolute_deviation
"HumanEval/4": """\
    mean = sum(numbers) / len(numbers)
    return sum(abs(x - mean) for x in numbers) / len(numbers)
""",

# HumanEval/5: intersperse
"HumanEval/5": """\
    if not numbers:
        return []
    result = []
    for i, n in enumerate(numbers):
        result.append(n)
        if i < len(numbers) - 1:
            result.append(delimeter)
    return result
""",

# HumanEval/6: parse_nested_parens
"HumanEval/6": """\
    result = []
    for group in paren_string.split():
        depth = 0
        max_depth = 0
        for c in group:
            if c == '(':
                depth += 1
                max_depth = max(max_depth, depth)
            elif c == ')':
                depth -= 1
        result.append(max_depth)
    return result
""",

# HumanEval/7: filter_by_substring
"HumanEval/7": """\
    return [s for s in strings if substring in s]
""",

# HumanEval/8: sum_product
"HumanEval/8": """\
    s = 0
    p = 1
    for n in numbers:
        s += n
        p *= n
    return (s, p)
""",

# HumanEval/9: rolling_max
"HumanEval/9": """\
    result = []
    current_max = None
    for n in numbers:
        if current_max is None or n > current_max:
            current_max = n
        result.append(current_max)
    return result
""",

# HumanEval/10: make_palindrome
"HumanEval/10": """\
    if not string:
        return ''
    for i in range(len(string)):
        if is_palindrome(string[i:]):
            return string + string[:i][::-1]
    return string + string[:-1][::-1]
""",

# HumanEval/11: string_xor
"HumanEval/11": """\
    return ''.join(str(int(x) ^ int(y)) for x, y in zip(a, b))
""",

# HumanEval/12: longest
"HumanEval/12": """\
    if not strings:
        return None
    return max(strings, key=len)
""",

# HumanEval/13: greatest_common_divisor
"HumanEval/13": """\
    while b:
        a, b = b, a % b
    return a
""",

# HumanEval/14: all_prefixes
"HumanEval/14": """\
    return [string[:i+1] for i in range(len(string))]
""",

# HumanEval/15: string_sequence
"HumanEval/15": """\
    return ' '.join(str(i) for i in range(n + 1))
""",

# HumanEval/16: count_distinct_characters
"HumanEval/16": """\
    return len(set(string.lower()))
""",

# HumanEval/17: parse_music
"HumanEval/17": """\
    note_map = {'o': 4, 'o|': 2, '.|': 1}
    return [note_map[n] for n in music_string.split(' ') if n]
""",

# HumanEval/18: how_many_times
"HumanEval/18": """\
    count = 0
    for i in range(len(string) - len(substring) + 1):
        if string[i:i+len(substring)] == substring:
            count += 1
    return count
""",

# HumanEval/19: sort_numbers
"HumanEval/19": """\
    value_map = {
        'zero': 0, 'one': 1, 'two': 2, 'three': 3, 'four': 4,
        'five': 5, 'six': 6, 'seven': 7, 'eight': 8, 'nine': 9
    }
    if not numbers:
        return ''
    words = numbers.split()
    sorted_words = sorted(words, key=lambda w: value_map[w])
    return ' '.join(sorted_words)
""",

# HumanEval/20: find_closest_elements
"HumanEval/20": """\
    closest = None
    min_dist = float('inf')
    for i in range(len(numbers)):
        for j in range(i + 1, len(numbers)):
            dist = abs(numbers[i] - numbers[j])
            if dist < min_dist:
                min_dist = dist
                closest = (min(numbers[i], numbers[j]), max(numbers[i], numbers[j]))
    return closest
""",

# HumanEval/21: rescale_to_unit
"HumanEval/21": """\
    min_n = min(numbers)
    max_n = max(numbers)
    return [(x - min_n) / (max_n - min_n) for x in numbers]
""",

# HumanEval/22: filter_integers
"HumanEval/22": """\
    return [x for x in values if isinstance(x, int)]
""",

# HumanEval/23: strlen
"HumanEval/23": """\
    return len(string)
""",

# HumanEval/24: largest_divisor
"HumanEval/24": """\
    for i in range(n - 1, 0, -1):
        if n % i == 0:
            return i
""",

# HumanEval/25: factorize
"HumanEval/25": """\
    factors = []
    d = 2
    while d * d <= n:
        while n % d == 0:
            factors.append(d)
            n //= d
        d += 1
    if n > 1:
        factors.append(n)
    return factors
""",

# HumanEval/26: remove_duplicates
"HumanEval/26": """\
    from collections import Counter
    c = Counter(numbers)
    return [x for x in numbers if c[x] == 1]
""",

# HumanEval/27: flip_case
"HumanEval/27": """\
    return string.swapcase()
""",

# HumanEval/28: concatenate
"HumanEval/28": """\
    return ''.join(strings)
""",

# HumanEval/29: filter_by_prefix
"HumanEval/29": """\
    return [s for s in strings if s.startswith(prefix)]
""",

# HumanEval/30: get_positive
"HumanEval/30": """\
    return [x for x in l if x > 0]
""",

# HumanEval/31: is_prime
"HumanEval/31": """\
    if n < 2:
        return False
    for i in range(2, int(n**0.5) + 1):
        if n % i == 0:
            return False
    return True
""",

# HumanEval/32: find_zero (bisection method)
"HumanEval/32": """\
    lo, hi = -1.0, 1.0
    while poly(xs, lo) * poly(xs, hi) > 0:
        lo *= 2
        hi *= 2
    for _ in range(1000):
        mid = (lo + hi) / 2
        if poly(xs, mid) == 0:
            return mid
        if poly(xs, lo) * poly(xs, mid) <= 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2
""",

# HumanEval/33: sort_third
"HumanEval/33": """\
    thirds = sorted([l[i] for i in range(0, len(l), 3)])
    result = list(l)
    for i, idx in enumerate(range(0, len(l), 3)):
        result[idx] = thirds[i]
    return result
""",

# HumanEval/34: unique
"HumanEval/34": """\
    return sorted(list(set(l)))
""",

# HumanEval/35: max_element
"HumanEval/35": """\
    return max(l)
""",

# HumanEval/36: fizz_buzz
"HumanEval/36": """\
    count = 0
    for i in range(n):
        if i % 11 == 0 or i % 13 == 0:
            count += str(i).count('7')
    return count
""",

# HumanEval/37: sort_even
"HumanEval/37": """\
    evens = sorted([l[i] for i in range(0, len(l), 2)])
    result = list(l)
    for i, idx in enumerate(range(0, len(l), 2)):
        result[idx] = evens[i]
    return result
""",

# HumanEval/38: decode_cyclic
"HumanEval/38": """\
    groups = [s[(3 * i):min((3 * i + 3), len(s))] for i in range((len(s) + 2) // 3)]
    groups = [(group[-1] + group[:-1]) if len(group) == 3 else group for group in groups]
    return "".join(groups)
""",

# HumanEval/39: prime_fib
"HumanEval/39": """\
    def is_prime(n):
        if n < 2:
            return False
        for i in range(2, int(n**0.5) + 1):
            if n % i == 0:
                return False
        return True
    a, b = 0, 1
    count = 0
    while True:
        a, b = b, a + b
        if is_prime(a):
            count += 1
            if count == n:
                return a
""",

# HumanEval/40: triples_sum_to_zero
"HumanEval/40": """\
    for i in range(len(l)):
        for j in range(i + 1, len(l)):
            for k in range(j + 1, len(l)):
                if l[i] + l[j] + l[k] == 0:
                    return True
    return False
""",

# HumanEval/41: car_race_collision
"HumanEval/41": """\
    return n ** 2
""",

# HumanEval/42: incr_list
"HumanEval/42": """\
    return [x + 1 for x in l]
""",

# HumanEval/43: pairs_sum_to_zero
"HumanEval/43": """\
    for i in range(len(l)):
        for j in range(i + 1, len(l)):
            if l[i] + l[j] == 0:
                return True
    return False
""",

# HumanEval/44: change_base
"HumanEval/44": """\
    if x == 0:
        return '0'
    digits = []
    while x > 0:
        digits.append(str(x % base))
        x //= base
    return ''.join(reversed(digits))
""",

# HumanEval/45: triangle_area
"HumanEval/45": """\
    return a * h / 2.0
""",

# HumanEval/46: fib4
"HumanEval/46": """\
    if n < 4:
        return [0, 0, 2, 0][n]
    a, b, c, d = 0, 0, 2, 0
    for _ in range(4, n + 1):
        a, b, c, d = b, c, d, a + b + c + d
    return d
""",

# HumanEval/47: median
"HumanEval/47": """\
    s = sorted(l)
    n = len(s)
    if n % 2 == 1:
        return s[n // 2]
    else:
        return (s[n // 2 - 1] + s[n // 2]) / 2.0
""",

# HumanEval/48: is_palindrome
"HumanEval/48": """\
    return text == text[::-1]
""",

# HumanEval/49: modp
"HumanEval/49": """\
    return pow(2, n, p)
""",

# HumanEval/50: decode_shift
"HumanEval/50": """\
    return "".join([chr(((ord(ch) - 5 - ord("a")) % 26) + ord("a")) for ch in s])
""",

# HumanEval/51: remove_vowels
"HumanEval/51": """\
    return ''.join(c for c in text if c.lower() not in 'aeiou')
""",

# HumanEval/52: below_threshold
"HumanEval/52": """\
    return all(x < t for x in l)
""",

# HumanEval/53: add
"HumanEval/53": """\
    return x + y
""",

# HumanEval/54: same_chars
"HumanEval/54": """\
    return set(s0) == set(s1)
""",

# HumanEval/55: fib
"HumanEval/55": """\
    if n == 0:
        return 0
    if n == 1:
        return 1
    a, b = 0, 1
    for _ in range(2, n + 1):
        a, b = b, a + b
    return b
""",

# HumanEval/56: correct_bracketing
"HumanEval/56": """\
    depth = 0
    for c in brackets:
        if c == '<':
            depth += 1
        elif c == '>':
            depth -= 1
        if depth < 0:
            return False
    return depth == 0
""",

# HumanEval/57: monotonic
"HumanEval/57": """\
    if len(l) <= 2:
        return True
    increasing = all(l[i] <= l[i+1] for i in range(len(l)-1))
    decreasing = all(l[i] >= l[i+1] for i in range(len(l)-1))
    return increasing or decreasing
""",

# HumanEval/58: common
"HumanEval/58": """\
    return sorted(list(set(l1) & set(l2)))
""",

# HumanEval/59: largest_prime_factor
"HumanEval/59": """\
    largest = 1
    d = 2
    while d * d <= n:
        while n % d == 0:
            largest = d
            n //= d
        d += 1
    if n > 1:
        largest = n
    return largest
""",

# HumanEval/60: sum_to_n
"HumanEval/60": """\
    return n * (n + 1) // 2
""",

# HumanEval/61: correct_bracketing (parentheses)
"HumanEval/61": """\
    depth = 0
    for c in brackets:
        if c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
        if depth < 0:
            return False
    return depth == 0
""",

# HumanEval/62: derivative
"HumanEval/62": """\
    return [i * xs[i] for i in range(1, len(xs))]
""",

# HumanEval/63: fibfib
"HumanEval/63": """\
    if n == 0:
        return 0
    if n == 1:
        return 0
    if n == 2:
        return 1
    a, b, c = 0, 0, 1
    for _ in range(3, n + 1):
        a, b, c = b, c, a + b + c
    return c
""",

# HumanEval/64: vowels_count
"HumanEval/64": """\
    vowels = 'aeiou'
    count = sum(1 for c in s.lower() if c in vowels)
    if s and s[-1].lower() == 'y':
        count += 1
    return count
""",

# HumanEval/65: circular_shift
"HumanEval/65": """\
    s = str(x)
    if shift > len(s):
        return s[::-1]
    return s[-shift:] + s[:-shift]
""",

# HumanEval/66: digitSum
"HumanEval/66": """\
    return sum(ord(c) for c in s if c.isupper())
""",

# HumanEval/67: fruit_distribution
"HumanEval/67": """\
    nums = [int(w) for w in s.split() if w.isdigit()]
    return n - sum(nums)
""",

# HumanEval/68: pluck
"HumanEval/68": """\
    evens = [(v, i) for i, v in enumerate(arr) if v % 2 == 0]
    if not evens:
        return []
    min_val = min(evens, key=lambda x: (x[0], x[1]))
    return [min_val[0], min_val[1]]
""",

# HumanEval/69: search
"HumanEval/69": """\
    from collections import Counter
    c = Counter(lst)
    result = -1
    for num, freq in c.items():
        if freq >= num > 0:
            result = max(result, num)
    return result
""",

# HumanEval/70: strange_sort_list
"HumanEval/70": """\
    s = sorted(lst)
    result = []
    left, right = 0, len(s) - 1
    toggle = True
    while left <= right:
        if toggle:
            result.append(s[left])
            left += 1
        else:
            result.append(s[right])
            right -= 1
        toggle = not toggle
    return result
""",

# HumanEval/71: triangle_area (3 sides)
"HumanEval/71": """\
    if a + b <= c or a + c <= b or b + c <= a:
        return -1
    s = (a + b + c) / 2
    area = (s * (s - a) * (s - b) * (s - c)) ** 0.5
    return round(area, 2)
""",

# HumanEval/72: will_it_fly
"HumanEval/72": """\
    return q == q[::-1] and sum(q) <= w
""",

# HumanEval/73: smallest_change
"HumanEval/73": """\
    count = 0
    for i in range(len(arr) // 2):
        if arr[i] != arr[len(arr) - 1 - i]:
            count += 1
    return count
""",

# HumanEval/74: total_match
"HumanEval/74": """\
    s1 = sum(len(s) for s in lst1)
    s2 = sum(len(s) for s in lst2)
    if s1 <= s2:
        return lst1
    return lst2
""",

# HumanEval/75: is_multiply_prime
"HumanEval/75": """\
    def is_prime(n):
        if n < 2:
            return False
        for i in range(2, int(n**0.5) + 1):
            if n % i == 0:
                return False
        return True
    for i in range(2, a):
        if a % i == 0 and is_prime(i):
            for j in range(2, a // i + 1):
                if (a // i) % j == 0 and is_prime(j):
                    k = a // (i * j)
                    if k >= 2 and is_prime(k):
                        return True
    return False
""",

# HumanEval/76: is_simple_power
"HumanEval/76": """\
    if x == 1:
        return True
    if n == 1:
        return x == 1
    power = n
    while power < x:
        power *= n
    return power == x
""",

# HumanEval/77: iscube
"HumanEval/77": """\
    if a == 0:
        return True
    x = round(abs(a) ** (1/3))
    for candidate in [x - 1, x, x + 1]:
        if candidate ** 3 == abs(a):
            return True
    return False
""",

# HumanEval/78: hex_key
"HumanEval/78": """\
    primes = {'2', '3', '5', '7', 'B', 'D'}
    return sum(1 for c in num if c in primes)
""",

# HumanEval/79: decimal_to_binary
"HumanEval/79": """\
    return "db" + bin(decimal)[2:] + "db"
""",

# HumanEval/80: is_happy
"HumanEval/80": """\
    if len(s) < 3:
        return False
    for i in range(len(s) - 2):
        if s[i] == s[i+1] or s[i] == s[i+2] or s[i+1] == s[i+2]:
            return False
    return True
""",

# HumanEval/81: numerical_letter_grade
"HumanEval/81": """\
    result = []
    for g in grades:
        if g == 4.0:
            result.append('A+')
        elif g > 3.7:
            result.append('A')
        elif g > 3.3:
            result.append('A-')
        elif g > 3.0:
            result.append('B+')
        elif g > 2.7:
            result.append('B')
        elif g > 2.3:
            result.append('B-')
        elif g > 2.0:
            result.append('C+')
        elif g > 1.7:
            result.append('C')
        elif g > 1.3:
            result.append('C-')
        elif g > 1.0:
            result.append('D+')
        elif g > 0.7:
            result.append('D')
        elif g > 0.0:
            result.append('D-')
        else:
            result.append('E')
    return result
""",

# HumanEval/82: prime_length
"HumanEval/82": """\
    l = len(string)
    if l < 2:
        return False
    for i in range(2, int(l**0.5) + 1):
        if l % i == 0:
            return False
    return True
""",

# HumanEval/83: starts_one_ends
"HumanEval/83": """\
    if n == 1:
        return 1
    return 18 * (10 ** (n - 2))
""",

# HumanEval/84: solve (binary of sum of digits)
"HumanEval/84": """\
    total = sum(int(c) for c in str(abs(N)))
    return bin(total)[2:]
""",

# HumanEval/85: add (sum of even elements at odd indices)
"HumanEval/85": """\
    return sum(lst[i] for i in range(1, len(lst), 2) if lst[i] % 2 == 0)
""",

# HumanEval/86: anti_shuffle
"HumanEval/86": """\
    words = s.split(' ')
    result = []
    for word in words:
        result.append(''.join(sorted(word)))
    return ' '.join(result)
""",

# HumanEval/87: get_row
"HumanEval/87": """\
    coords = []
    for i, row in enumerate(lst):
        for j, val in enumerate(row):
            if val == x:
                coords.append((i, j))
    coords.sort(key=lambda c: (c[0], -c[1]))
    return coords
""",

# HumanEval/88: sort_array (by first+last sum odd/even)
"HumanEval/88": """\
    if not array:
        return []
    if (array[0] + array[-1]) % 2 != 0:
        return sorted(array)
    else:
        return sorted(array, reverse=True)
""",

# HumanEval/89: encrypt
"HumanEval/89": """\
    result = []
    for c in s:
        if c.isalpha():
            base = ord('a') if c.islower() else ord('A')
            result.append(chr((ord(c) - base + 4) % 26 + base))
        else:
            result.append(c)
    return ''.join(result)
""",

# HumanEval/90: next_smallest
"HumanEval/90": """\
    unique = sorted(set(lst))
    if len(unique) < 2:
        return None
    return unique[1]
""",

# HumanEval/91: is_bored
"HumanEval/91": """\
    import re
    sentences = re.split(r'[.?!]', S)
    return sum(1 for s in sentences if s.strip().startswith('I '))
""",

# HumanEval/92: any_int
"HumanEval/92": """\
    if not (isinstance(x, int) and isinstance(y, int) and isinstance(z, int)):
        return False
    return x + y == z or x + z == y or y + z == x
""",

# HumanEval/93: encode
"HumanEval/93": """\
    vowels = 'aeiouAEIOU'
    result = []
    for c in message:
        if c.isalpha():
            c = c.swapcase()
            if c in vowels:
                c = chr(ord(c) + 2)
            result.append(c)
        else:
            result.append(c)
    return ''.join(result)
""",

# HumanEval/94: skjkasdkd (largest prime -> digit sum)
"HumanEval/94": """\
    def is_prime(n):
        if n < 2:
            return False
        for i in range(2, int(n**0.5) + 1):
            if n % i == 0:
                return False
        return True
    primes = [x for x in lst if is_prime(x)]
    if not primes:
        return 0
    largest = max(primes)
    return sum(int(d) for d in str(largest))
""",

# HumanEval/95: check_dict_case
"HumanEval/95": """\
    if not dict:
        return False
    all_lower = all(k.islower() for k in dict if isinstance(k, str))
    all_upper = all(k.isupper() for k in dict if isinstance(k, str))
    all_str = all(isinstance(k, str) for k in dict)
    if not all_str:
        return False
    return all_lower or all_upper
""",

# HumanEval/96: count_up_to
"HumanEval/96": """\
    def is_prime(n):
        if n < 2:
            return False
        for i in range(2, int(n**0.5) + 1):
            if n % i == 0:
                return False
        return True
    return [i for i in range(2, n) if is_prime(i)]
""",

# HumanEval/97: multiply
"HumanEval/97": """\
    return abs(a % 10) * abs(b % 10)
""",

# HumanEval/98: count_upper
"HumanEval/98": """\
    return sum(1 for i in range(0, len(s), 2) if s[i] in 'AEIOU')
""",

# HumanEval/99: closest_integer
"HumanEval/99": """\
    import math
    if value.endswith('.5'):
        num = float(value)
        if num > 0:
            return math.ceil(num)
        else:
            return math.floor(num)
    return round(float(value))
""",

# HumanEval/100: make_a_pile
"HumanEval/100": """\
    return [n + 2 * i for i in range(n)]
""",

# HumanEval/101: words_string
"HumanEval/101": """\
    return s.replace(',', ' ').split()
""",

# HumanEval/102: choose_num
"HumanEval/102": """\
    if x > y:
        return -1
    if y % 2 == 0:
        return y
    if y - 1 >= x:
        return y - 1
    return -1
""",

# HumanEval/103: rounded_avg
"HumanEval/103": """\
    if n > m:
        return -1
    avg = round(sum(range(n, m + 1)) / (m - n + 1))
    return bin(avg)
""",

# HumanEval/104: unique_digits
"HumanEval/104": """\
    result = []
    for n in x:
        if all(int(d) % 2 != 0 for d in str(abs(n))):
            result.append(n)
    return sorted(result)
""",

# HumanEval/105: by_length
"HumanEval/105": """\
    names = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five",
             6: "Six", 7: "Seven", 8: "Eight", 9: "Nine"}
    filtered = sorted([x for x in arr if 1 <= x <= 9], reverse=True)
    return [names[x] for x in filtered]
""",

# HumanEval/106: f
"HumanEval/106": """\
    import math
    result = []
    for i in range(1, n + 1):
        if i % 2 == 0:
            result.append(math.factorial(i))
        else:
            result.append(sum(range(1, i + 1)))
    return result
""",

# HumanEval/107: even_odd_palindrome
"HumanEval/107": """\
    even_count = 0
    odd_count = 0
    for i in range(1, n + 1):
        s = str(i)
        if s == s[::-1]:
            if i % 2 == 0:
                even_count += 1
            else:
                odd_count += 1
    return (even_count, odd_count)
""",

# HumanEval/108: count_nums
"HumanEval/108": """\
    count = 0
    for n in arr:
        digits = str(abs(n))
        digit_sum = sum(int(d) for d in digits)
        if n < 0:
            digit_sum = -int(digits[0]) + sum(int(d) for d in digits[1:])
        if digit_sum > 0:
            count += 1
    return count
""",

# HumanEval/109: move_one_ball
"HumanEval/109": """\
    if not arr:
        return True
    n = len(arr)
    breaks = 0
    for i in range(n):
        if arr[i] > arr[(i + 1) % n]:
            breaks += 1
    return breaks <= 1
""",

# HumanEval/110: exchange
"HumanEval/110": """\
    odd_count = sum(1 for x in lst1 if x % 2 != 0)
    even_in_lst2 = sum(1 for x in lst2 if x % 2 == 0)
    if even_in_lst2 >= odd_count:
        return "YES"
    return "NO"
""",

# HumanEval/111: histogram
"HumanEval/111": """\
    if not test:
        return {}
    words = test.split()
    from collections import Counter
    c = Counter(words)
    max_freq = max(c.values())
    return {k: v for k, v in c.items() if v == max_freq}
""",

# HumanEval/112: reverse_delete
"HumanEval/112": """\
    result = ''.join(ch for ch in s if ch not in c)
    is_palindrome = result == result[::-1]
    return (result, is_palindrome)
""",

# HumanEval/113: odd_count
"HumanEval/113": """\
    result = []
    for s in lst:
        count = sum(1 for c in s if int(c) % 2 != 0)
        result.append(f"the number of odd elements {count}n the str{count}ng {count} of the {count}nput.")
    return result
""",

# HumanEval/114: minSubArraySum
"HumanEval/114": """\
    min_sum = float('inf')
    current = 0
    for n in nums:
        current += n
        min_sum = min(min_sum, current)
        if current > 0:
            current = 0
    return min_sum
""",

# HumanEval/115: max_fill
"HumanEval/115": """\
    import math
    total = 0
    for row in grid:
        water = sum(row)
        if water > 0:
            total += math.ceil(water / capacity)
    return total
""",

# HumanEval/116: sort_array (by binary ones count then value)
"HumanEval/116": """\
    return sorted(arr, key=lambda x: (bin(x).count('1'), x))
""",

# HumanEval/117: select_words
"HumanEval/117": """\
    vowels = set('aeiouAEIOU')
    result = []
    for word in s.split():
        consonant_count = sum(1 for c in word if c.isalpha() and c not in vowels)
        if consonant_count == n:
            result.append(word)
    return result
""",

# HumanEval/118: get_closest_vowel
"HumanEval/118": """\
    vowels = set('aeiouAEIOU')
    for i in range(len(word) - 2, 0, -1):
        if word[i] in vowels and word[i-1] not in vowels and word[i+1] not in vowels:
            return word[i]
    return ""
""",

# HumanEval/119: match_parens
"HumanEval/119": """\
    def check(s):
        depth = 0
        for c in s:
            if c == '(':
                depth += 1
            else:
                depth -= 1
            if depth < 0:
                return False
        return depth == 0
    s1 = lst[0] + lst[1]
    s2 = lst[1] + lst[0]
    if check(s1) or check(s2):
        return 'Yes'
    return 'No'
""",

# HumanEval/120: maximum
"HumanEval/120": """\
    if k == 0:
        return []
    return sorted(sorted(arr)[-k:])
""",

# HumanEval/121: solution
"HumanEval/121": """\
    return sum(c for i, c in enumerate(lst) if i % 2 == 0 and c % 2 != 0)
""",

# HumanEval/122: add_elements
"HumanEval/122": """\
    return sum(x for x in arr[:k] if -99 <= x <= 99)
""",

# HumanEval/123: get_odd_collatz
"HumanEval/123": """\
    odds = []
    while n != 1:
        if n % 2 != 0:
            odds.append(n)
        if n % 2 == 0:
            n = n // 2
        else:
            n = 3 * n + 1
    odds.append(1)
    return sorted(odds)
""",

# HumanEval/124: valid_date
"HumanEval/124": """\
    try:
        parts = date.strip().split('-')
        if len(parts) != 3:
            return False
        month, day, year = int(parts[0]), int(parts[1]), int(parts[2])
        if month < 1 or month > 12:
            return False
        if day < 1:
            return False
        if month in [1, 3, 5, 7, 8, 10, 12]:
            if day > 31:
                return False
        elif month in [4, 6, 9, 11]:
            if day > 30:
                return False
        elif month == 2:
            if day > 29:
                return False
        return True
    except Exception:
        return False
""",

# HumanEval/125: split_words
"HumanEval/125": """\
    if ' ' in txt:
        return txt.split()
    elif ',' in txt:
        return txt.split(',')
    else:
        return sum(1 for c in txt if c.isalpha() and c.islower() and (ord(c) - ord('a')) % 2 != 0)
""",

# HumanEval/126: is_sorted
"HumanEval/126": """\
    if len(lst) <= 1:
        return True
    for i in range(len(lst) - 1):
        if lst[i] > lst[i + 1]:
            return False
    from collections import Counter
    c = Counter(lst)
    for count in c.values():
        if count > 2:
            return False
    return True
""",

# HumanEval/127: intersection
"HumanEval/127": """\
    def is_prime(n):
        if n < 2:
            return False
        for i in range(2, int(n**0.5) + 1):
            if n % i == 0:
                return False
        return True
    start = max(interval1[0], interval2[0])
    end = min(interval1[1], interval2[1])
    if start > end:
        return "NO"
    length = end - start
    if is_prime(length):
        return "YES"
    return "NO"
""",

# HumanEval/128: prod_signs
"HumanEval/128": """\
    if not arr:
        return None
    sign = 1
    for x in arr:
        if x == 0:
            sign = 0
        elif x < 0:
            sign *= -1
    total = sum(abs(x) for x in arr)
    return total * sign
""",

# HumanEval/129: minPath
"HumanEval/129": """\
    n = len(grid)
    val = n * n + 1
    # Find position of 1
    r1, c1 = 0, 0
    for i in range(n):
        for j in range(n):
            if grid[i][j] == 1:
                r1, c1 = i, j
    # Find minimum neighbor of 1
    for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
        nr, nc = r1 + dr, c1 + dc
        if 0 <= nr < n and 0 <= nc < n:
            val = min(val, grid[nr][nc])
    result = []
    for i in range(k):
        if i % 2 == 0:
            result.append(1)
        else:
            result.append(val)
    return result
""",

# HumanEval/130: tri
"HumanEval/130": """\
    if n == 0:
        return [1]
    result = [1, 3]
    for i in range(2, n + 1):
        if i % 2 == 0:
            result.append(1 + i / 2)
        else:
            # tri(n) = tri(n-1) + tri(n-2) + tri(n+1), where n+1 is even
            result.append(result[i - 1] + result[i - 2] + (1 + (i + 1) / 2))
    return result
""",

# HumanEval/131: digits
"HumanEval/131": """\
    odd_digits = [int(d) for d in str(n) if int(d) % 2 != 0]
    if not odd_digits:
        return 0
    product = 1
    for d in odd_digits:
        product *= d
    return product
""",

# HumanEval/132: is_nested
"HumanEval/132": """\
    # Count matched pairs using stack approach
    # Then check if any pair is contained within another
    stack = []
    pairs = []
    for i, c in enumerate(string):
        if c == '[':
            stack.append(i)
        elif c == ']' and stack:
            open_idx = stack.pop()
            pairs.append((open_idx, i))
    # Check if any pair is inside another pair
    for i in range(len(pairs)):
        for j in range(len(pairs)):
            if i != j:
                if pairs[j][0] < pairs[i][0] and pairs[i][1] < pairs[j][1]:
                    return True
    return False
""",

# HumanEval/133: sum_squares (round up then square)
"HumanEval/133": """\
    import math
    return sum(math.ceil(x) ** 2 for x in lst)
""",

# HumanEval/134: check_if_last_char_is_a_letter
"HumanEval/134": """\
    if not txt:
        return False
    if txt[-1].isalpha() and (len(txt) == 1 or txt[-2] == ' '):
        return True
    return False
""",

# HumanEval/135: can_arrange
"HumanEval/135": """\
    result = -1
    for i in range(1, len(arr)):
        if arr[i] < arr[i - 1]:
            result = i
    return result
""",

# HumanEval/136: largest_smallest_integers
"HumanEval/136": """\
    negatives = [x for x in lst if x < 0]
    positives = [x for x in lst if x > 0]
    a = max(negatives) if negatives else None
    b = min(positives) if positives else None
    return (a, b)
""",

# HumanEval/137: compare_one
"HumanEval/137": """\
    def to_float(x):
        if isinstance(x, str):
            return float(x.replace(',', '.'))
        return float(x)
    fa, fb = to_float(a), to_float(b)
    if fa == fb:
        return None
    return a if fa > fb else b
""",

# HumanEval/138: is_equal_to_sum_even
"HumanEval/138": """\
    return n >= 8 and n % 2 == 0
""",

# HumanEval/139: special_factorial
"HumanEval/139": """\
    import math
    result = 1
    for i in range(1, n + 1):
        result *= math.factorial(i)
    return result
""",

# HumanEval/140: fix_spaces
"HumanEval/140": """\
    result = []
    space_count = 0
    for c in text:
        if c == ' ':
            space_count += 1
        else:
            if space_count == 1:
                result.append('_')
            elif space_count == 2:
                result.append('__')
            elif space_count > 2:
                result.append('-')
            space_count = 0
            result.append(c)
    if space_count == 1:
        result.append('_')
    elif space_count == 2:
        result.append('__')
    elif space_count > 2:
        result.append('-')
    return ''.join(result)
""",

# HumanEval/141: file_name_check
"HumanEval/141": """\
    parts = file_name.split('.')
    if len(parts) != 2:
        return 'No'
    name, ext = parts[0], parts[1]
    if ext not in ['txt', 'exe', 'dll']:
        return 'No'
    if not name:
        return 'No'
    if not name[0].isalpha():
        return 'No'
    if sum(1 for c in name if c.isdigit()) > 3:
        return 'No'
    return 'Yes'
""",

# HumanEval/142: sum_squares (i%3==0 square, i%4==0 cube)
"HumanEval/142": """\
    result = []
    for i, x in enumerate(lst):
        if i % 3 == 0:
            result.append(x ** 2)
        elif i % 4 == 0:
            result.append(x ** 3)
        else:
            result.append(x)
    return sum(result)
""",

# HumanEval/143: words_in_sentence
"HumanEval/143": """\
    def is_prime(n):
        if n < 2:
            return False
        for i in range(2, int(n**0.5) + 1):
            if n % i == 0:
                return False
        return True
    return ' '.join(w for w in sentence.split() if is_prime(len(w)))
""",

# HumanEval/144: simplify
"HumanEval/144": """\
    n1, d1 = map(int, x.split('/'))
    n2, d2 = map(int, n.split('/'))
    num = n1 * n2
    den = d1 * d2
    return num % den == 0
""",

# HumanEval/145: order_by_points
"HumanEval/145": """\
    def digit_sum(n):
        s = str(abs(n))
        total = sum(int(d) for d in s)
        if n < 0:
            total = -int(s[0]) + sum(int(d) for d in s[1:])
        return total
    return sorted(nums, key=digit_sum)
""",

# HumanEval/146: specialFilter
"HumanEval/146": """\
    count = 0
    for n in nums:
        if n > 10:
            s = str(abs(n))
            if int(s[0]) % 2 != 0 and int(s[-1]) % 2 != 0:
                count += 1
    return count
""",

# HumanEval/147: get_max_triples
"HumanEval/147": """\
    a = [i * i - i + 1 for i in range(1, n + 1)]
    count = 0
    for i in range(len(a)):
        for j in range(i + 1, len(a)):
            for k in range(j + 1, len(a)):
                if (a[i] + a[j] + a[k]) % 3 == 0:
                    count += 1
    return count
""",

# HumanEval/148: bf (planets between)
"HumanEval/148": """\
    planets = ('Mercury', 'Venus', 'Earth', 'Mars', 'Jupiter', 'Saturn', 'Uranus', 'Neptune')
    if planet1 not in planets or planet2 not in planets:
        return ()
    i1 = planets.index(planet1)
    i2 = planets.index(planet2)
    if i1 > i2:
        i1, i2 = i2, i1
    return tuple(planets[i1+1:i2])
""",

# HumanEval/149: sorted_list_sum
"HumanEval/149": """\
    filtered = [s for s in lst if len(s) % 2 == 0]
    return sorted(filtered, key=lambda s: (len(s), s))
""",

# HumanEval/150: x_or_y
"HumanEval/150": """\
    def is_prime(n):
        if n < 2:
            return False
        for i in range(2, int(n**0.5) + 1):
            if n % i == 0:
                return False
        return True
    if is_prime(n):
        return x
    return y
""",

# HumanEval/151: double_the_difference
"HumanEval/151": """\
    return sum(x ** 2 for x in lst if isinstance(x, int) and x > 0 and x % 2 != 0)
""",

# HumanEval/152: compare
"HumanEval/152": """\
    return [abs(a - b) for a, b in zip(game, guess)]
""",

# HumanEval/153: Strongest_Extension
"HumanEval/153": """\
    best_ext = None
    best_strength = float('-inf')
    for ext in extensions:
        cap = sum(1 for c in ext if c.isupper())
        sm = sum(1 for c in ext if c.islower())
        strength = cap - sm
        if strength > best_strength:
            best_strength = strength
            best_ext = ext
    return f"{class_name}.{best_ext}"
""",

# HumanEval/154: cycpattern_check
"HumanEval/154": """\
    doubled = b + b
    for i in range(len(b)):
        rotation = doubled[i:i+len(b)]
        if rotation in a:
            return True
    return False
""",

# HumanEval/155: even_odd_count
"HumanEval/155": """\
    s = str(abs(num))
    even = sum(1 for c in s if int(c) % 2 == 0)
    odd = sum(1 for c in s if int(c) % 2 != 0)
    return (even, odd)
""",

# HumanEval/156: int_to_mini_roman
"HumanEval/156": """\
    val = [1000, 900, 500, 400, 100, 90, 50, 40, 10, 9, 5, 4, 1]
    syms = ['m', 'cm', 'd', 'cd', 'c', 'xc', 'l', 'xl', 'x', 'ix', 'v', 'iv', 'i']
    result = ''
    for i in range(len(val)):
        while number >= val[i]:
            result += syms[i]
            number -= val[i]
    return result
""",

# HumanEval/157: right_angle_triangle
"HumanEval/157": """\
    sides = sorted([a, b, c])
    return abs(sides[0]**2 + sides[1]**2 - sides[2]**2) < 1e-6
""",

# HumanEval/158: find_max
"HumanEval/158": """\
    return sorted(words, key=lambda w: (-len(set(w)), w))[0]
""",

# HumanEval/159: eat
"HumanEval/159": """\
    if need <= remaining:
        return [number + need, remaining - need]
    return [number + remaining, 0]
""",

# HumanEval/160: do_algebra
"HumanEval/160": """\
    expr = str(operand[0])
    for i, op in enumerate(operator):
        expr += op + str(operand[i + 1])
    return eval(expr)
""",

# HumanEval/161: solve (reverse, swap case)
"HumanEval/161": """\
    has_alpha = any(c.isalpha() for c in s)
    if not has_alpha:
        return s[::-1]
    return ''.join(c.swapcase() if c.isalpha() else c for c in s)
""",

# HumanEval/162: string_to_md5
"HumanEval/162": """\
    import hashlib
    if not text:
        return None
    return hashlib.md5(text.encode()).hexdigest()
""",

# HumanEval/163: generate_integers
"HumanEval/163": """\
    lower = min(a, b)
    upper = max(a, b)
    return [i for i in range(lower, upper + 1) if i % 2 == 0 and i < 10]
""",

}


def generate_solutions_jsonl(output_path: str):
    """Generate evalplus-compatible JSONL file."""
    problems = get_human_eval_plus()

    written = 0
    missing = []

    with open(output_path, 'w', encoding='utf-8') as f:
        for task_id in problems:
            if task_id in SOLUTIONS:
                entry = {
                    "task_id": task_id,
                    "completion": SOLUTIONS[task_id]
                }
                f.write(json.dumps(entry) + '\n')
                written += 1
            else:
                missing.append(task_id)

    print(f"Written: {written}/164 solutions")
    if missing:
        print(f"Missing: {missing}")
    return written, missing


def gpu_verify_tricky(solutions: dict, problems: dict) -> list:
    """Use SLATE GPU (slate-fast) to flag potentially wrong solutions.

    This is the SLATE GPU assist — runs local inference to identify
    edge cases the solutions might miss.
    """
    try:
        from slate.subagent_router import SubagentRouter
        router = SubagentRouter(caller="humaneval-verify")
        router.warm_models(["slate-fast"])
    except Exception:
        print("GPU verification unavailable — skipping")
        return []

    flagged = []
    tricky_ids = [
        "HumanEval/32", "HumanEval/81", "HumanEval/99", "HumanEval/113",
        "HumanEval/126", "HumanEval/129", "HumanEval/130", "HumanEval/140",
        "HumanEval/142", "HumanEval/145", "HumanEval/160"
    ]

    for tid in tricky_ids:
        if tid not in solutions or tid not in problems:
            continue
        prompt = (
            f"Given this function signature and docstring:\n"
            f"{problems[tid]['prompt']}\n\n"
            f"And this implementation:\n{solutions[tid]}\n\n"
            f"Are there edge cases this will fail on? Answer YES or NO with brief reason."
        )
        result = router._dispatch("slate-fast", prompt, max_tokens=50, temperature=0.1,
                                   task_type="verify")
        if result.response and 'YES' in result.response.upper()[:10]:
            flagged.append((tid, result.response.strip()))

    return flagged


if __name__ == "__main__":
    output = os.path.join(WORKSPACE, ".slate_benchmark", "humaneval_solutions.jsonl")
    os.makedirs(os.path.dirname(output), exist_ok=True)

    print("=== SLATE HumanEval+ Solver ===\n")

    start = time.time()
    written, missing = generate_solutions_jsonl(output)
    elapsed = time.time() - start

    print(f"Generated in {elapsed:.1f}s")
    print(f"Output: {output}")

    if missing:
        print(f"\nWARNING: {len(missing)} solutions missing!")
        sys.exit(1)

    # GPU verification of tricky problems
    if "--verify" in sys.argv:
        print("\n--- GPU Verification (slate-fast) ---")
        problems = get_human_eval_plus()
        flagged = gpu_verify_tricky(SOLUTIONS, problems)
        if flagged:
            print(f"\nFlagged {len(flagged)} problems:")
            for tid, reason in flagged:
                print(f"  {tid}: {reason[:100]}")
        else:
            print("No issues flagged by GPU verification.")

    print("\nTo evaluate: evalplus.evaluate --dataset humaneval --samples " + output)
