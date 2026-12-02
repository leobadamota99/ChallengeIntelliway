import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline
from .preprocess import classico

class TfIdf:
    def __init__(self, pipeline=None, nome="tfidf-v1"):
        self.nome = nome
        self.pipeline = pipeline or Pipeline([
            ("vetor", FeatureUnion([
                ("palavras", TfidfVectorizer(preprocessor=classico, ngram_range=(1, 2), sublinear_tf=True)),
                ("caracteres", TfidfVectorizer(preprocessor=classico, analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)),
            ])),
            ("clf", LogisticRegression(C=4.0, class_weight="balanced", max_iter=2000, random_state=42)),
        ])
    def treinar(self, textos, rotulos):
        self.pipeline.fit(textos, rotulos); return self
    def score(self, textos, origens=None):
        return [float(p) for p in self.pipeline.predict_proba(list(textos))[:, 1]]
    def salvar(self, caminho):
        joblib.dump(self.pipeline, caminho)
    @classmethod
    def carregar(cls, caminho):
        return cls(joblib.load(caminho))
