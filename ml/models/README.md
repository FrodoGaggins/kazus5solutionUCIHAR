# Keras model module

- `architectures.py`: definitions for architectures A, B and C.
- `model.py`: public model factory `build_model("A" | "B" | "C", input_dim=56)`.

All models are compiled with Adam, `sparse_categorical_crossentropy`, and accuracy. Each model produces 30 softmax probabilities.
