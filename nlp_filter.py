import spacy
from wordfreq import zipf_frequency
import argostranslate.package
import argostranslate.translate
from opencc import OpenCC

class SmartTranslator:
    def __init__(self, zipf_threshold=4.6):
        self.nlp = spacy.load("en_core_web_sm")
        self.cc = OpenCC('s2twp')
        self.zipf_threshold = zipf_threshold
        self.cache = {}
        self._ensure_offline_model()
        # 預熱翻譯引擎（讓模型在啟動時就載入記憶體，首次翻譯 0 延遲）
        self._translate_local("hello")

    def _ensure_offline_model(self):
        """自動檢查並安裝英翻中離線模型"""
        installed_langs = argostranslate.translate.get_installed_languages()
        en_lang = next((l for l in installed_langs if l.code == "en"), None)
        zh_lang = next((l for l in installed_langs if l.code in ("zh", "zt")), None)

        if not (en_lang and zh_lang and en_lang.get_translation(zh_lang)):
            print("正在首次下載本地離線英翻中模型，請稍候...")
            argostranslate.package.update_package_index()
            available = argostranslate.package.get_available_packages()
            pkg = next(
                (p for p in available if p.from_code == "en" and p.to_code in ("zh", "zt")),
                None
            )
            if pkg:
                argostranslate.package.install_from_path(pkg.download())
                print("離線翻譯模型安裝完成！")

    def _translate_local(self, text: str) -> str:
        text = text.strip()
        if not text:
            return ""
        if text in self.cache:
            return self.cache[text]
        try:
            raw_zh = argostranslate.translate.translate(text, "en", "zh")
            # 透過 OpenCC 瞬間轉換為台灣繁體中文
            tw_zh = self.cc.convert(raw_zh)
            self.cache[text] = tw_zh
            return tw_zh
        except Exception as e:
            return f"[翻譯異常: {e}]"

    def process(self, text: str, mode: str = "sentence") -> str:
        text = " ".join(text.split())
        if not text or len(text) < 2:
            return ""

        if any('\u4e00' <= ch <= '\u9fff' for ch in text):
            return "(偵測到中文字幕，請將影片 CC 切換為英文字幕)"

        if mode == "sentence":
            return self._translate_local(text)

        # --- 單字與片語過濾模式 ---
        doc = self.nlp(text)
        target_items = []
        seen_lemmas = set()

        for token in doc:
            if token.pos_ == "VERB":
                particles = [child.text for child in token.children if child.dep_ == "prt"]
                if particles:
                    phrase = f"{token.lemma_} {' '.join(particles)}".lower()
                    if phrase not in seen_lemmas:
                        seen_lemmas.add(phrase)
                        target_items.append(phrase)

        excluded_pos = {"CCONJ", "SCONJ", "ADP", "DET", "PRON", "AUX", "PUNCT", "SPACE", "NUM", "SYM", "PROPN"}
        excluded_ents = {"PERSON", "GPE", "ORG", "LOC"}

        for token in doc:
            if token.pos_ in excluded_pos or token.ent_type_ in excluded_ents:
                continue
            if not token.is_alpha or len(token.text) <= 2:
                continue

            lemma = token.lemma_.lower()
            if lemma in seen_lemmas:
                continue

            freq = zipf_frequency(lemma, 'en')
            if 0 < freq < self.zipf_threshold:
                seen_lemmas.add(lemma)
                target_items.append(lemma)

        if not target_items:
            return "✨ (本句無進階單字或片語)"

        results = []
        for item in target_items[:6]:
            zh = self._translate_local(item)
            results.append(f"• {item} : {zh}")

        return "\n".join(results)