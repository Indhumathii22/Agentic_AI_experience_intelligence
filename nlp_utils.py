import re
import nltk
import numpy as np
from typing import List, Dict, Tuple

# ── Download all required NLTK data robustly ──────────────────────────────────
for pkg in ['punkt', 'punkt_tab', 'stopwords', 'averaged_perceptron_tagger']:
    try:
        nltk.download(pkg, quiet=True)
    except Exception:
        pass

from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize

try:
    from textblob import TextBlob
    TEXTBLOB_AVAILABLE = True
except ImportError:
    TEXTBLOB_AVAILABLE = False

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans


class NLPProcessor:

    def __init__(self):
        try:
            self.stop_words = set(stopwords.words('english'))
        except Exception:
            nltk.download('stopwords', quiet=True)
            self.stop_words = set(stopwords.words('english'))

    def preprocess_text(self, text: str) -> str:
        if not text or not isinstance(text, str):
            return ""
        text = text.lower()
        text = re.sub(r'[^a-zA-Z0-9\s]', '', text)
        try:
            tokens = word_tokenize(text)
        except Exception:
            # fallback if punkt not available
            tokens = text.split()
        tokens = [t for t in tokens if t not in self.stop_words and len(t) > 2]
        return ' '.join(tokens)

    def analyze_sentiment(self, text: str) -> Dict[str, float]:
        """Analyze sentiment. Falls back to simple keyword scoring if TextBlob unavailable."""
        if not text or not isinstance(text, str):
            return {'polarity': 0.0, 'sentiment': 'neutral', 'score': 0.5}

        if TEXTBLOB_AVAILABLE:
            try:
                blob = TextBlob(text)
                polarity = blob.sentiment.polarity
            except Exception:
                polarity = self._keyword_sentiment(text)
        else:
            polarity = self._keyword_sentiment(text)

        return {
            'polarity': polarity,
            'sentiment': 'positive' if polarity > 0.1 else 'negative' if polarity < -0.1 else 'neutral',
            'score': (polarity + 1) / 2  # normalize to 0–1
        }

    def _keyword_sentiment(self, text: str) -> float:
        """Simple keyword-based fallback sentiment."""
        pos = ['good', 'great', 'excellent', 'amazing', 'love', 'best', 'wonderful',
               'fantastic', 'happy', 'nice', 'perfect', 'awesome', 'recommended']
        neg = ['bad', 'terrible', 'awful', 'horrible', 'worst', 'hate', 'disgusting',
               'poor', 'slow', 'broken', 'wrong', 'disappointing', 'rude', 'never']
        text_lower = text.lower()
        score = sum(1 for w in pos if w in text_lower) - sum(1 for w in neg if w in text_lower)
        return max(-1.0, min(1.0, score * 0.2))

    def extract_keywords(self, texts: List[str], top_n: int = 5) -> List[str]:
        if not texts:
            return []
        # Filter out empty strings
        texts = [t for t in texts if t and t.strip()]
        if not texts:
            return []
        try:
            vectorizer = TfidfVectorizer(max_features=top_n, stop_words='english')
            vectorizer.fit(texts)
            return vectorizer.get_feature_names_out().tolist()
        except Exception:
            return []

    def cluster_feedback(self, texts: List[str], n_clusters: int = 5) -> Tuple[List[int], List[str]]:
        """
        Cluster text responses. Safely handles small datasets.
        Returns (labels list, theme strings list).
        """
        if not texts:
            return [], []

        # Filter empty
        valid_texts = [t for t in texts if t and isinstance(t, str) and t.strip()]
        if not valid_texts:
            return [0] * len(texts), ['general_feedback']

        # ── CRITICAL FIX: n_clusters must be <= n_samples ──
        n_clusters = min(n_clusters, len(valid_texts))
        n_clusters = max(2, n_clusters)  # minimum 2 clusters

        processed = [self.preprocess_text(t) for t in valid_texts]
        # Remove empty processed texts
        non_empty_indices = [i for i, p in enumerate(processed) if p.strip()]

        if len(non_empty_indices) < 2:
            # Not enough data to cluster
            return [0] * len(texts), ['general_feedback']

        try:
            vectorizer = TfidfVectorizer(
                max_features=200,
                stop_words='english',
                min_df=1  # important: allow rare terms
            )
            X = vectorizer.fit_transform(processed)

            # Re-check after vectorization
            actual_clusters = min(n_clusters, X.shape[0])
            if actual_clusters < 2:
                return [0] * len(texts), ['general_feedback']

            kmeans = KMeans(
                n_clusters=actual_clusters,
                random_state=42,
                n_init=10,
                max_iter=300
            )
            labels = kmeans.fit_predict(X)

            # Build theme per cluster from top keywords
            cluster_themes = []
            for i in range(actual_clusters):
                cluster_indices = [j for j, lbl in enumerate(labels) if lbl == i]
                cluster_texts = [valid_texts[j] for j in cluster_indices]
                keywords = self.extract_keywords(cluster_texts, top_n=3)
                theme = ' '.join(keywords) if keywords else f'issue_cluster_{i}'
                cluster_themes.append(theme)

            return labels.tolist(), cluster_themes

        except Exception as e:
            print(f"[NLP] Clustering failed: {e}")
            return [0] * len(texts), ['general_feedback']

    def calculate_priority_score(
        self,
        frequency: int,
        sentiment_score: float,
        total_responses: int
    ) -> float:
        """
        Priority = weighted combo of frequency (how common) + negativity (how bad).
        Returns value between 0.0 and 1.0.
        """
        if total_responses == 0:
            return 0.0
        frequency_weight = frequency / max(total_responses, 1)
        negativity_weight = 1 - sentiment_score   # 1 = very negative, 0 = very positive
        score = (frequency_weight * 0.6) + (negativity_weight * 0.4)
        return round(min(score, 1.0), 4)


nlp_processor = NLPProcessor()
