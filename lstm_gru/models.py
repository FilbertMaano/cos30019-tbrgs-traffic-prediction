from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, GRU, Dense, Dropout, Input
from tensorflow.keras.optimizers import Adam


def build_lstm(
    lookback=12,
    n_features=1,
    units_first=64,
    units_second=32,
    dropout_rate=0.2,
    learning_rate=0.001,
):
    model = Sequential(name="LSTM")

    # input: (timestep, features) - 12 past traffic readings, 1 feature each
    model.add(Input(shape=(lookback, n_features)))

    # first LSTM layer: learns short-term patterns, passes full sequence to next layer
    model.add(LSTM(units_first, return_sequences=True))

    # second LSTM layer: learns higher-level patterns from the first layer's output
    model.add(LSTM(units_second))

    # dropout: randomly disables 20% of neurons to reduce overfitting
    model.add(Dropout(dropout_rate))

    # output: predicts the next single traffic value
    model.add(Dense(1))

    model.compile(
        optimizer=Adam(learning_rate),
        loss="mse",
        metrics=["mae"],
    )
    return model


def build_gru(
    lookback=12,
    n_features=1,
    units_first=64,
    units_second=32,
    dropout_rate=0.2,
    learning_rate=0.001,
):
    model = Sequential(name="GRU")

    # input: (timestep, features) - 12 past traffic readings, 1 feature each
    model.add(Input(shape=(lookback, n_features)))

    # first GRU layer: learns short-term patterns, passes full sequence to next layer
    model.add(GRU(units_first, return_sequences=True))

    # second GRU layer: learns higher-level patterns from the first layer's output
    model.add(GRU(units_second))

    # dropout: randomly disables 20% of neurons to reduce overfitting
    model.add(Dropout(dropout_rate))

    # output: predicts the next single traffic value
    model.add(Dense(1))

    model.compile(
        optimizer=Adam(learning_rate),
        loss="mse",
        metrics=["mae"],
    )
    return model
