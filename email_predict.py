import os
import re
import pandas as pd
import jieba
import joblib
import nltk
from nltk.stem import PorterStemmer
from nltk.tokenize import RegexpTokenizer

eng_tokenizer = RegexpTokenizer(r'\b[a-zA-Z]+\b')
stemmer = PorterStemmer()
CHINESE_STOPWORDS = {
    "的", "请", "，", "。", "！", "在", "有", "是", "我", "你", "了", "就", "都", "和", "也",
    "您好", "烦请", "敬请", "此致", "顺颂", "商祺", "谢谢", "感谢", "麻烦", "辛苦", "见告", "知悉",
    "一下", "一个", "一些", "各位", "大家", "本人", "本公司", "贵公司", "即", "并", "及", "与", "或",
    "！", "？", "；", "：", "（", "）", "【", "】", "《", "》", "、", "。", "，", ".", ",", "?", "!"
}
try:
    ENGLISH_STOPWORDS = set(nltk.corpus.stopwords.words('english'))
except LookupError:
    ENGLISH_STOPWORDS = {'the', 'a', 'an', 'and', 'or', 'but', 'is', 'are', 'was', 'were',
                         'in', 'on', 'at', 'to', 'for', 'of', 'with', 'about', 'as', 'by'}
ENGLISH_STOPWORDS.update({
    'dear', 'best', 'regards', 'thanks', 'thank', 'sincerely', 'yours', 'br', 'kindly',
    'please', 'hi', 'hello', 'good', 'morning', 'afternoon', 'evening', 'from', 'subject',
    'email', 'mail', 'message', 'attached', 'attachment', 'file', 'document'
})

def preprocess_mixed_text(text):
    if not isinstance(text, str):
        return ""
    text = re.sub(r'\n+|\t+|\s{2,}', ' ', text)
    text = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9\s]', '', text)
    chinese_part = re.findall(r'[\u4e00-\u9fa5]+', text)
    chinese_words = []
    if chinese_part:
        chinese_str = ''.join(chinese_part)
        chinese_words = jieba.lcut(chinese_str)
        chinese_words = [w for w in chinese_words if w not in CHINESE_STOPWORDS and len(w) > 1]
    english_part = re.findall(r'[a-zA-Z]+', text)
    english_words = []
    if english_part:
        english_str = ' '.join(english_part)
        english_tokens = eng_tokenizer.tokenize(english_str.lower())
        english_words = [stemmer.stem(w) for w in english_tokens
                         if w not in ENGLISH_STOPWORDS and len(w) > 2]
    return " ".join(chinese_words + english_words)

def predict_single_email_optimized(email_text, model_path, vectorizer_path,
                                   extra_blacklist=None, extra_whitelist=None):
    """
    预测单封邮件
    :param extra_blacklist: 用户自定义黑名单列表
    :param extra_whitelist: 用户自定义白名单列表
    """
    email_text_lower = email_text.lower()

    # 基础黑名单
    spam_strong_identifiers = [
        "私生子", "急需用钱", "解冻", "资产被冻结", "地下掩体", "反法西斯",
        "v我50", "打款", "汇款", "重金求子", "刷单", "代开发票"
    ]
    # 合并用户黑名单
    if extra_blacklist:
        spam_strong_identifiers = list(set(spam_strong_identifiers + extra_blacklist))

    if any(keyword in email_text_lower for keyword in spam_strong_identifiers):
        return "垃圾邮件", 0.9999

    # 基础白名单
    strong_white_keywords = [
        "校招", "校园招聘", "投递", "测评", "笔试", "面试通知", "录用通知",
        "简历", "网申", "offer", "系统信函", "人才库", "系统检测到",
        "新设备登录", "验证码", "修改密码",
        "talebase", "mokahr", "ibeisen", "wintalent", "byd.com", "163.com", "chery"
    ]
    # 合并用户白名单
    if extra_whitelist:
        strong_white_keywords = list(set(strong_white_keywords + extra_whitelist))

    if any(kw in email_text_lower for kw in strong_white_keywords):
        return "正常邮件", 0.01

    aux_white_keywords = [
        "面试", "招聘", "职位", "应聘", "联系人", "系统发出", "保密信息",
        "查收", "同学", "感谢", "股份", "公司", "入职", "邀请", "加入", "附件"
    ]
    # 注意：辅助白名单暂不与用户白名单合并，保持原有逻辑
    hit_count = sum(1 for kw in aux_white_keywords if kw in email_text_lower)
    if hit_count >= 2:
        return "正常邮件", 0.02

    literature_identifiers = [
        "歌曲：", "歌手：", "作词：", "作曲：", "歌词：", "歌名：", "演唱：", "词：", "曲：",
        "标题：", "诗人：", "诗歌：", "律诗：", "绝句：", "词牌：", "古风：", "现代诗：", "诗集：",
        "书名：", "作者：", "章节：", "正文：", "小说：", "连载：", "番外：", "序言：", "后记："
    ]
    if any(identifier in email_text_lower for identifier in literature_identifiers):
        return "正常邮件", 0.02

    try:
        loaded_model = joblib.load(model_path)
        loaded_vectorizer = joblib.load(vectorizer_path)
    except FileNotFoundError as e:
        print(f"❌ 模型文件未找到：{e}")
        return "预测失败", 0.0

    processed_text = preprocess_mixed_text(email_text)
    text_feature = loaded_vectorizer.transform([processed_text])
    pred_label = loaded_model.predict(text_feature)[0]
    pred_prob = loaded_model.predict_proba(text_feature)[0][1]

    if pred_prob > 0.70:
        return "垃圾邮件", round(pred_prob, 4)
    else:
        return "正常邮件", round(pred_prob, 4)