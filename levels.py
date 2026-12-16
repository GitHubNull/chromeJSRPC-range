from __future__ import annotations

from levels_ch1 import CHAPTER as CH1
from levels_ch2 import CHAPTER as CH2
from levels_ch3 import CHAPTER as CH3
from levels_ch4 import CHAPTER as CH4

CHAPTERS = [CH1, CH2, CH3, CH4]
LEVELS = [level for chapter in CHAPTERS for level in chapter["levels"]]
TOTAL_LEVELS = len(LEVELS)


def get_level(number: int) -> dict | None:
    for chapter in CHAPTERS:
        for level in chapter["levels"]:
            if level["number"] == number:
                item = dict(level)
                item["chapter_id"] = chapter["id"]
                item["chapter_title"] = chapter["title"]
                item["chapter_tone"] = chapter["tone"]
                item["total_in_chapter"] = len(chapter["levels"])
                return item
    return None
