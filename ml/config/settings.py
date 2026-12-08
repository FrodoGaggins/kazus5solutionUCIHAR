from pathlib import Path

SEED = 42
UCI_HAR_URL = (
    "https://archive.ics.uci.edu/static/public/240/"
    "human+activity+recognition+using+smartphones.zip"
)
DATA_DIRECTORY = Path("uci_har")
ARTIFACT_DIRECTORY = Path("artifacts")

CHANNELS = (
    "total_acc_x",
    "total_acc_y",
    "total_acc_z",
    "body_gyro_x",
    "body_gyro_y",
    "body_gyro_z",
)
ACTIVITY_IDS = (1, 2, 3)
ACTIVITY_NAMES = {
    1: "walking",
    2: "walking_upstairs",
    3: "walking_downstairs",
}
CLASS_IDS = tuple(range(1, 31))
SAMPLING_RATE_HZ = 50.0
WINDOW_SAMPLES = 128
WINDOW_SECONDS = WINDOW_SAMPLES / SAMPLING_RATE_HZ
N_CLASSES = 30
