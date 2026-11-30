import unicodedata


def tokens(text):
    result, word = [], []
    for char in unicodedata.normalize('NFD', text):
        category = unicodedata.category(char)[0]
        if category in 'LNM':
            word.append(char)
            continue
        if word:
            result.append(''.join(word).lower())
            word = []
        if category not in 'ZC':
            result.append(char.lower())
    if word:
        result.append(''.join(word).lower())
    return result


def has_tokens(needle, haystack):
    if not needle:
        return False
    return any(haystack[i:i + len(needle)] == needle for i in range(len(haystack) - len(needle) + 1))


def coverage(groups, text_tokens):
    return [i for i, aliases in enumerate(groups)
            if any(has_tokens(tokens(alias), text_tokens) for alias in aliases)]
