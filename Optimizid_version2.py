import os
import re
import time
import pandas as pd
import jieba
import nltk
from nltk.stem import PorterStemmer
from nltk.tokenize import RegexpTokenizer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.metrics import accuracy_score, precision_score, recall_score
import joblib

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

def batch_preprocess(text_series):
    start_time = time.time()
    result = text_series.apply(preprocess_mixed_text)
    end_time = time.time()
    print(f"批量预处理完成：共{len(text_series)}条，耗时{end_time - start_time:.2f}秒")
    return result

def load_original_english_data():
    original_english_path = "E:/paper1/english_email_data/enron_spam_data.csv"
    try:
        df = pd.read_csv(original_english_path, encoding="utf-8-sig")
        df["Message"] = df["Message"].astype(str).fillna("empty")
        df = df[["Message", "Spam/Ham"]].copy()
        df = df[df["Message"].str.strip() != ""]
        df["label"] = df["Spam/Ham"].str.lower().map({"spam": 1, "ham": 0})
        df = df[df["label"].notna()]
        df["clean_text"] = batch_preprocess(df["Message"])
        df = df[df["clean_text"].str.strip() != ""]
        print(f"原英文数据集读取完成：{len(df)}条")
        return df
    except Exception as e:
        print(f"读取原英文数据集失败：{e}")
        return pd.DataFrame()

def load_original_chinese_data():
    original_label_path = "E:/paper1/chinese_email_data/label.txt"
    original_data_root = "E:/paper1/chinese_email_data/trec06c/data"
    texts = []
    labels = []
    try:
        with open(original_label_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                parts = line.split(maxsplit=1)
                if len(parts) != 2:
                    continue
                label = parts[0].strip().lower()
                file_rel_path = parts[1].strip()
                file_abs_path = file_rel_path.replace("../data/", f"{original_data_root}/").replace("/", os.sep)
                try:
                    with open(file_abs_path, "r", encoding="gbk", errors="ignore") as email_f:
                        texts.append(email_f.read())
                        labels.append(1 if label == "spam" else 0)
                except FileNotFoundError:
                    continue
        df = pd.DataFrame({"text": texts, "label": labels})
        df["clean_text"] = batch_preprocess(df["text"])
        df = df[df["clean_text"].str.strip() != ""]
        print(f"原中文数据集读取完成：{len(df)}条")
        return df
    except Exception as e:
        print(f"读取原中文数据集失败：{e}")
        return pd.DataFrame()

if __name__ == "__main__":
    MODEL_SAVE_PATH = "E:/paper1/spam_email_model.pkl"
    VECTORIZER_SAVE_PATH = "E:/paper1/tfidf_vectorizer.pkl"

    original_english_df = load_original_english_data()
    original_chinese_df = load_original_chinese_data()

    all_dfs = []
    if not original_english_df.empty:
        all_dfs.append(original_english_df[["clean_text", "label"]])
    if not original_chinese_df.empty:
        all_dfs.append(original_chinese_df[["clean_text", "label"]])

    if not all_dfs:
        print("所有数据集均为空，训练终止！")
        exit()
    combined_df = pd.concat(all_dfs, ignore_index=True)
    combined_df = combined_df[combined_df["clean_text"].str.strip() != ""]
    total_spam = sum(combined_df['label'] == 1)
    total_ham = sum(combined_df['label'] == 0)
    print(f"\n全量数据集合并完成：{len(combined_df)}条（垃圾{total_spam}条，正常{total_ham}条）")

    vectorizer = TfidfVectorizer(
        max_features=5000,
        ngram_range=(1, 2)
    )
    X = combined_df["clean_text"]
    y = combined_df["label"].astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.3, random_state=42, stratify=y
    )
    X_train_vec = vectorizer.fit_transform(X_train)
    X_test_vec = vectorizer.transform(X_test)

    model = MultinomialNB(alpha=0.05)
    model.fit(X_train_vec, y_train)
    y_pred = model.predict(X_test_vec)

    print("\n===== 模型训练结果 ======")
    print(f"训练集条数：{len(X_train)} | 测试集条数：{len(X_test)}")
    print(f"特征数量：{len(vectorizer.get_feature_names_out())}")
    print(f"准确率：{accuracy_score(y_test, y_pred):.2%}")
    print(f"精确率：{precision_score(y_test, y_pred, zero_division=0):.2%}")
    print(f"召回率：{recall_score(y_test, y_pred, zero_division=0):.2%}")

    print("\n===== 核心特征词 ======")
    feature_names = vectorizer.get_feature_names_out()
    class_prob = model.feature_log_prob_
    spam_idx = class_prob[1].argsort()[-15:][::-1]
    spam_features = [feature_names[i] for i in spam_idx]
    print(f"垃圾邮件核心特征：{spam_features}")
    ham_idx = class_prob[0].argsort()[-15:][::-1]
    ham_features = [feature_names[i] for i in ham_idx]
    print(f"正常邮件核心特征：{ham_features}")

    os.makedirs(os.path.dirname(MODEL_SAVE_PATH), exist_ok=True)
    joblib.dump(model, MODEL_SAVE_PATH)
    joblib.dump(vectorizer, VECTORIZER_SAVE_PATH)
    print(f"\n模型已保存至：{MODEL_SAVE_PATH}")
    print(f"特征提取器已保存至：{VECTORIZER_SAVE_PATH}")
    print("\n模型训练完成！")