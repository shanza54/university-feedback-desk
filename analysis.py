import re
from collections import Counter

STOP = set("a an the is are in to of and it at on for my our was were with i we please this that from has have be".split())


class TextAnalyzer:
    def words(self, text):
        return [w for w in re.findall(r"[a-z]+", text.lower()) if w not in STOP]

    def suggest(self, text, categories):
        words = set(self.words(text))
        best, matches = "", []
        for category in categories:
            found = sorted(words.intersection(category.keywords.lower().split()))
            if len(found) > len(matches):
                best, matches = category.name, found
        return best, matches

    def similarity(self, first, second):
        left = set(self.words(first))
        right = set(self.words(second))
        union = left | right
        return len(left & right) / len(union) if union else 0

    def frequent(self, descriptions):
        counts = Counter()
        for description in descriptions:
            counts.update(self.words(description))
        return counts.most_common(12)
