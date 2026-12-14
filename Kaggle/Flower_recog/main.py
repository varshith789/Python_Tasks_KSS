import os
import numpy as np
from PIL import Image
from sklearn.model_selection import train_test_split
from sklearn.decomposition import PCA
from sklearn.pipeline import make_pipeline
from sklearn.svm import SVC
from sklearn.metrics import accuracy_score, classification_report

# ---------- SETTINGS ----------
path = r"C:\Users\hp 745 g6\Documents\PythonTasks\Kaggle\Flower_recog"   # CHANGE THIS to your folder
MAX_PER_CLASS = 150                              # images per flower type
SIZE = (32, 32)                                  # smaller = faster
# ------------------------------

# Find the folder containing the 5 class folders
root = None
for dirpath, dirnames, _ in os.walk(path):
    if "daisy" in dirnames and "rose" in dirnames:
        root = dirpath
        break
if root is None:
    raise SystemExit("Could not find the flower folders. Check your path.")

classes = sorted(d for d in os.listdir(root) if os.path.isdir(os.path.join(root, d)))

# Load a limited number of images quickly
X, y = [], []
for label, cls in enumerate(classes):
    folder = os.path.join(root, cls)
    files = [f for f in os.listdir(folder)
             if f.lower().endswith((".jpg", ".jpeg", ".png"))][:MAX_PER_CLASS]
    for f in files:
        try:
            img = Image.open(os.path.join(folder, f))
            img.draft("RGB", (SIZE[0] * 2, SIZE[1] * 2))   # fast JPEG decoding
            img = img.convert("RGB").resize(SIZE)
        except Exception:
            continue
        X.append(np.asarray(img, dtype=np.float32).ravel() / 255.0)
        y.append(label)

X, y = np.array(X), np.array(y)
print("Images loaded:", X.shape, "| Classes:", classes)

# Split
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42)

# PCA (reduce features) + SVM
model = make_pipeline(PCA(n_components=50, random_state=42),
                      SVC(kernel="rbf", C=10, gamma="scale"))
model.fit(X_train, y_train)

# Accuracy
pred = model.predict(X_test)
print("Accuracy:", round(accuracy_score(y_test, pred), 4))
print(classification_report(y_test, pred, target_names=classes))
