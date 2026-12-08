"""Public Keras model factory."""

from models.architectures import (
    build_model_a,
    build_model_b,
    build_model_c,
    MODEL_BUILDERS,
)


def build_model(architecture: str, input_dim: int = 56):
    """Build and compile one of the three assignment architectures."""
    try:
        builder = MODEL_BUILDERS[architecture.upper()]
    except KeyError as error:
        raise ValueError("architecture must be one of: A, B, C") from error
    return builder(input_dim=input_dim)


__all__ = [
    "build_model",
    "build_model_a",
    "build_model_b",
    "build_model_c",
]
