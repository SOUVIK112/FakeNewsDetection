
import joblib
import os


# -----------------------------------
# MODEL FILE PATHS
# -----------------------------------

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

MODEL_DIR = os.path.join(BASE_DIR, "model")


# Article model
ARTICLE_MODEL_PATH = os.path.join(
    MODEL_DIR, "fake_news_model.pkl"
)

ARTICLE_VECTORIZER_PATH = os.path.join(
    MODEL_DIR, "tfidf_vectorizer.pkl"
)


# Headline model
HEADLINE_MODEL_PATH = os.path.join(
    MODEL_DIR, "headline_model.pkl"
)

HEADLINE_VECTORIZER_PATH = os.path.join(
    MODEL_DIR, "headline_vectorizer.pkl"
)


# -----------------------------------
# LOAD ALL FOUR MODEL FILES
# -----------------------------------

print("Loading Machine Learning Models...")

article_model = joblib.load(ARTICLE_MODEL_PATH)
article_vectorizer = joblib.load(ARTICLE_VECTORIZER_PATH)

headline_model = joblib.load(HEADLINE_MODEL_PATH)
headline_vectorizer = joblib.load(HEADLINE_VECTORIZER_PATH)

print("Article Model Loaded Successfully!")
print("Headline Model Loaded Successfully!")


# -----------------------------------
# COMMON PREDICTION FUNCTION
# -----------------------------------

def classify_news(text, model, vectorizer):

    vector = vectorizer.transform([text])

    prediction = model.predict(vector)[0]

    probabilities = model.predict_proba(vector)[0]

    classes = list(model.classes_)

    probability_details = {
        str(label): round(float(prob), 4)
        for label, prob in zip(classes, probabilities)
    }

    if prediction == 0:
        result = "Fake News"

    elif prediction == 1:
        result = "Real News"

    else:
        result = "Unknown"

    return {
        "prediction": result,
        "model_label": str(prediction),
        "probabilities": probability_details
    }


# -----------------------------------
# HEADLINE PREDICTION
# -----------------------------------

def predict_headline(headline):

    if not isinstance(headline, str) or not headline.strip():
        raise ValueError("Please enter a valid headline.")

    result = classify_news(
        headline,
        headline_model,
        headline_vectorizer
    )

    result["model_used"] = "Headline Detection Model"

    return result


# -----------------------------------
# FULL ARTICLE PREDICTION
# -----------------------------------

def predict_article(article):

    if not isinstance(article, str) or not article.strip():
        raise ValueError("Please enter article text.")

    result = classify_news(
        article,
        article_model,
        article_vectorizer
    )

    result["model_used"] = "Full Article Detection Model"

    return result


# -----------------------------------
# AUTOMATIC MODEL SELECTION
# -----------------------------------

def predict_news(news_text):

    if not isinstance(news_text, str) or not news_text.strip():
        raise ValueError("News text cannot be empty.")

    word_count = len(news_text.split())

    # Simple initial rule:
    # 20 words or fewer = headline
    # More than 20 words = article

    if word_count <= 20:

        result = predict_headline(news_text)

    else:

        result = predict_article(news_text)

    result["word_count"] = word_count

    return result


# -----------------------------------
# TEST BOTH MODELS
# -----------------------------------

if __name__ == "__main__":

    print("\nTesting Headline Model...")

    headline = "Government announces new development programme"

    print(predict_headline(headline))


    print("\nTesting Article Model...")

    article = """
    The government announced a new development programme
    today. The programme aims to improve public services
    and provide new opportunities for citizens across
    different regions.
    """

    print(predict_article(article))


    print("\nTesting Automatic Model Selection...")

    print(predict_news(headline))
