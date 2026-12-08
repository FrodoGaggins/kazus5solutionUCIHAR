from __future__ import annotations

import keras
from keras import layers

from config.settings import N_CLASSES


def _compile(model, learning_rate: float):
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=learning_rate),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model


def build_model_a(input_dim: int, dropout: float = 0.30):
    """A: shallow/wide MLP."""
    model = keras.Sequential(
        [
            layers.Input(shape=(input_dim,), name="features"),
            layers.Dense(256, activation="relu", name="dense_256"),
            layers.Dropout(dropout, name="dropout"),
            layers.Dense(128, activation="relu", name="dense_128"),
            layers.Dense(N_CLASSES, activation="softmax", name="person_probabilities"),
        ],
        name="MLP_A_wide_shallow",
    )
    return _compile(model, 1e-3)


def build_model_b(input_dim: int, dropout: float = 0.30):
    """B: deeper MLP with batch normalization and dropout."""
    inputs = keras.Input(shape=(input_dim,), name="features")
    x = layers.Dense(256, use_bias=False, name="dense_256")(inputs)
    x = layers.BatchNormalization(name="bn_256")(x)
    x = layers.Activation("relu")(x)
    x = layers.Dropout(dropout, name="dropout_256")(x)
    x = layers.Dense(128, use_bias=False, name="dense_128")(x)
    x = layers.BatchNormalization(name="bn_128")(x)
    x = layers.Activation("relu")(x)
    x = layers.Dropout(dropout * 0.70, name="dropout_128")(x)
    x = layers.Dense(64, activation="relu", name="dense_64")(x)
    outputs = layers.Dense(
        N_CLASSES, activation="softmax", name="person_probabilities"
    )(x)
    return _compile(keras.Model(inputs, outputs, name="MLP_B_deep_regularized"), 8e-4)


def build_model_c(input_dim: int, dropout: float = 0.20):
    """C: residual MLP with two skip-connection blocks."""
    inputs = keras.Input(shape=(input_dim,), name="features")
    x = layers.Dense(128, name="projection")(inputs)
    x = layers.BatchNormalization(name="projection_bn")(x)
    x = layers.Activation("relu", name="projection_relu")(x)

    for block_number in range(2):
        residual = x
        hidden = layers.Dense(
            128, use_bias=False, name=f"res_{block_number}_dense_1"
        )(x)
        hidden = layers.BatchNormalization(
            name=f"res_{block_number}_bn_1"
        )(hidden)
        hidden = layers.Activation("relu")(hidden)
        hidden = layers.Dropout(dropout)(hidden)
        hidden = layers.Dense(
            128, use_bias=False, name=f"res_{block_number}_dense_2"
        )(hidden)
        hidden = layers.BatchNormalization(
            name=f"res_{block_number}_bn_2"
        )(hidden)
        x = layers.Add(name=f"res_{block_number}_add")([residual, hidden])
        x = layers.Activation("relu", name=f"res_{block_number}_out")(x)

    x = layers.Dense(64, activation="relu", name="dense_64")(x)
    outputs = layers.Dense(
        N_CLASSES, activation="softmax", name="person_probabilities"
    )(x)
    model = keras.Model(inputs, outputs, name="MLP_C_residual")
    return _compile(model, 8e-4)


MODEL_BUILDERS = {
    "A": build_model_a,
    "B": build_model_b,
    "C": build_model_c,
}
