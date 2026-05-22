import os
import argparse
import numpy as np
import matplotlib.pyplot as plt
from tensorflow.keras.callbacks import (
    EarlyStopping,
    ModelCheckpoint,
    ReduceLROnPlateau,
    CSVLogger,
)

# import model builders and evaluation function
from models import build_lstm, build_gru
from evals import evaluate


# load dataset from .npz file
def load_data(data_file):
    data = np.load(data_file)

    # add channel dimension (required for Keras RNNs)
    X_train = data["X_train"][..., None]
    y_train = data["y_train"]

    X_val = data["X_val"][..., None]
    y_val = data["y_val"]

    X_test = data["X_test"][..., None]
    y_test = data["y_test"]

    return X_train, y_train, X_val, y_val, X_test, y_test


# train the model, save logs, plots, and best model
def train(model, X_train, y_train, X_val, y_val, data_version):

    # create folders to save outputs
    os.makedirs(f"models/{data_version}", exist_ok=True)
    os.makedirs(f"plots/{data_version}", exist_ok=True)
    os.makedirs(f"logs/{data_version}", exist_ok=True)

    # callbacks to improve training
    callbacks = [
        # stop if validation loss stops improving
        EarlyStopping(
            monitor="val_loss",
            patience=10,
            restore_best_weights=True,
            verbose=1,
        ),
        # save best model
        ModelCheckpoint(
            filepath=f"models/{data_version}/{model.name}_best.keras",
            monitor="val_loss",
            save_best_only=True,
            verbose=1,
        ),
        # reduce learning rate if stuck
        ReduceLROnPlateau(
            monitor="val_loss",
            factor=0.5,
            patience=5,
            min_lr=1e-6,
            verbose=1,
        ),
        # save training history to csv
        CSVLogger(f"logs/{data_version}/{model.name}_training_log.csv"),
    ]

    # train the model
    history = model.fit(
        X_train,
        y_train,
        validation_data=(X_val, y_val),
        epochs=100,
        batch_size=256,
        callbacks=callbacks,
        verbose=1,
    )

    # print best epoch and val_loss
    best_epoch = np.argmin(history.history["val_loss"]) + 1
    best_val_loss = min(history.history["val_loss"])
    print(f"\nBest epoch: {best_epoch} — val_loss: {best_val_loss:.6f}")

    # plot training history (loss and MAE)
    fig, ax = plt.subplots(1, 2, figsize=(12, 4))

    # loss plot
    ax[0].plot(history.history["loss"], label="train")
    ax[0].plot(history.history["val_loss"], label="val")
    ax[0].axvline(
        best_epoch - 1, color="red", linestyle="--", label=f"best epoch {best_epoch}"
    )
    ax[0].set_title("Loss")
    ax[0].legend()

    # MAE plot
    ax[1].plot(history.history["mae"], label="train")
    ax[1].plot(history.history["val_mae"], label="val")
    ax[1].axvline(
        best_epoch - 1, color="red", linestyle="--", label=f"best epoch {best_epoch}"
    )
    ax[1].set_title("MAE")
    ax[1].legend()

    plt.tight_layout()

    # save plot to file
    plt.savefig(f"plots/{data_version}/{model.name}_training.png")
    plt.close()

    return history


def main():
    # parse command-line arguments
    parser = argparse.ArgumentParser()

    # choose model type and dataset version
    parser.add_argument("--model", choices=["lstm", "gru"], required=True)
    parser.add_argument("--data", choices=["data1", "data2"], required=True)
    args = parser.parse_args()

    # load dataset file
    data_file = f"data/{args.data}.npz"

    # get train/val/test splits
    X_train, y_train, X_val, y_val, X_test, y_test = load_data(data_file)

    # select model type
    models = {"lstm": build_lstm, "gru": build_gru}
    model = models[args.model]()

    # train model
    train(model, X_train, y_train, X_val, y_val, args.data)

    # evaluate on test set
    evaluate(model, X_test, y_test, data_version=args.data)


if __name__ == "__main__":
    main()
