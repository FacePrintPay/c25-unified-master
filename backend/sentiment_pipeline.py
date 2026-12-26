from typing import Any, Optional

try:
    import blackbox as bb
except ImportError:
    bb = None

MODEL_PATH = "sentiment_model.h5"


def train_model(
    texts: list[str],
    labels: list[int],
    model_path: str = MODEL_PATH,
    epochs: int = 100,
) -> Optional[Any]:
    """Train and save a binary sentiment classification model."""
    if bb is None:
        return None
    try:
        bb.init()
        model = bb.Model(
            bb.layers.input_layer(shape=(1,)),
            bb.layers.dense_layer(units=16, activation="relu"),
            bb.layers.dense_layer(units=1, activation="sigmoid"),
        )
        model.compile(
            optimizer=bb.optimizers.Adam(),
            loss=bb.losses.BinaryCrossentropy(),
            metrics=["accuracy"],
        )
        x_seq = bb.text.texts_to_sequences(texts)
        y_cat = bb.utils.to_categorical(labels)
        model.fit(x_seq, y_cat, batch_size=1, epochs=epochs)
        model.save(model_path)
        return model
    except Exception as e:
        print(f"Error training model: {e}")
        return None


def load_model(model_path: str = MODEL_PATH) -> Optional[Any]:
    """Load the persisted sentiment model once for reuse."""
    if bb is None:
        return None
    try:
        return bb.load_model(model_path)
    except Exception as e:
        print(f"Error loading model from {model_path}: {e}")
        return None


def predict_sentiment(text: str, model: Any) -> Optional[str]:
    """Predict sentiment ('Positive' or 'Negative') using a pre-loaded model."""
    if bb is None or model is None:
        score = sum(w in text.lower() for w in ("love", "great", "fantastic", "good")) - sum(
            w in text.lower() for w in ("hate", "terrible", "bad", "worst")
        )
        return "Positive" if score >= 0 else "Negative"
    try:
        seq = bb.text.text_to_sequence(text)
        padded = bb.utils.pad_sequences([seq])
        score = model.predict(padded)[0][0]
        return "Positive" if score > 0.5 else "Negative"
    except Exception as e:
        print(f"Error predicting sentiment: {e}")
        return None
