"""Verify project imports and run a no-download MobileNetV3 smoke inference."""

import platform

import matplotlib
import numpy
import pandas
import PIL
import sklearn
import skimage
import torch
import torchvision
import tqdm
from skimage.feature import local_binary_pattern
from sklearn.linear_model import LogisticRegression
from torchvision.models import mobilenet_v3_small


def main() -> None:
    print(f"Python: {platform.python_version()} ({platform.platform()})")
    for name, version in (
        ("PyTorch", torch.__version__),
        ("torchvision", torchvision.__version__),
        ("NumPy", numpy.__version__),
        ("Pillow", PIL.__version__),
        ("scikit-image", skimage.__version__),
        ("scikit-learn", sklearn.__version__),
        ("pandas", pandas.__version__),
        ("matplotlib", matplotlib.__version__),
        ("tqdm", tqdm.__version__),
    ):
        print(f"{name}: {version}")

    cuda_available = torch.cuda.is_available()
    print(f"PyTorch CUDA/HIP device available: {cuda_available}")
    if cuda_available:
        print(f"PyTorch device: {torch.cuda.get_device_name(0)}")
        device = torch.device("cuda")
    else:
        device = torch.device("cpu")
        print("PyTorch device: CPU")

    model = mobilenet_v3_small(weights=None).to(device).eval()
    sample = torch.zeros((1, 3, 224, 224), device=device)
    with torch.inference_mode():
        output = model(sample)
    if output.shape != (1, 1000):
        raise RuntimeError(f"Unexpected MobileNetV3-Small output shape: {output.shape}")

    print(f"MobileNetV3-Small smoke inference: passed ({tuple(output.shape)})")
    print(
        "Baseline imports: "
        f"local_binary_pattern={local_binary_pattern.__name__}, "
        f"LogisticRegression={LogisticRegression.__name__}"
    )


if __name__ == "__main__":
    main()
