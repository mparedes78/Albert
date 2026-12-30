"""Conservative spoken-channel formatting; never alter authorization evidence."""
import re
import unicodedata

# Emoji presentation characters and pictographic symbols. Preserve letters,
# currency, numbers, punctuation, and mathematical signs used by agents.
def clean_for_speech(text):
    def visual_only(char):
        cp=ord(char)
        return (0x1F000<=cp<=0x1FAFF or 0x2600<=cp<=0x27BF or
                0xFE00<=cp<=0xFE0F or cp in (0x200D,0x20E3,0xFEFF)
                or unicodedata.category(char)=="Cf")
    text="".join(" " if visual_only(c) else c for c in text)
    text=re.sub(r"\[([^\]\n]+)\]\(https?://[^)\s]+\)",r"\1",text)
    text=re.sub(r"(?m)^\s*(?:#{1,6}|[-*+])\s+","",text)
    text=text.replace("**","").replace("__","").replace("`","")
    # Remove inline Markdown markers only when paired around text.
    text=re.sub(r"(?<!\w)\*([^*\n]+)\*(?!\w)",r"\1",text)
    text=re.sub(r"(?<!\w)_([^_\n]+)_(?!\w)",r"\1",text)
    return " ".join(text.split())
