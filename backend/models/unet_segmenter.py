import torch
import torch.nn as nn
import numpy as np
import cv2
from typing import Tuple

class DoubleConv(nn.Module):
    def __init__(self, in_channels, out_channels):
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv2d(in_channels, out_channels, 3, padding=1),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_channels, out_channels, 3, padding=1),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True)
        )

    def forward(self, x):
        return self.conv(x)

class WeldUNet(nn.Module):
    """
    Lightweight U-Net architecture for precise pixel-level semantic segmentation
    of welding seam boundaries and micro-defect regions.
    """
    def __init__(self, in_channels=3, out_channels=2): # Class 0: Background/Normal, Class 1: Defect
        super().__init__()
        self.enc1 = DoubleConv(in_channels, 32)
        self.pool1 = nn.MaxPool2d(2)
        self.enc2 = DoubleConv(32, 64)
        self.pool2 = nn.MaxPool2d(2)
        self.enc3 = DoubleConv(64, 128)
        self.pool3 = nn.MaxPool2d(2)

        self.bottleneck = DoubleConv(128, 256)

        self.up3 = nn.ConvTranspose2d(256, 128, 2, stride=2)
        self.dec3 = DoubleConv(256, 128)
        self.up2 = nn.ConvTranspose2d(128, 64, 2, stride=2)
        self.dec2 = DoubleConv(128, 64)
        self.up1 = nn.ConvTranspose2d(64, 32, 2, stride=2)
        self.dec1 = DoubleConv(64, 32)

        self.out_conv = nn.Conv2d(32, out_channels, 1)

    def forward(self, x):
        e1 = self.enc1(x)
        e2 = self.enc2(self.pool1(e1))
        e3 = self.enc3(self.pool2(e2))
        b = self.bottleneck(self.pool3(e3))

        d3 = self.dec3(torch.cat([self.up3(b), e3], dim=1))
        d2 = self.dec2(torch.cat([self.up2(d3), e2], dim=1))
        d1 = self.dec1(torch.cat([self.up1(d2), e1], dim=1))
        return self.out_conv(d1)


class WeldSegmentationService:
    """
    Inference service for WeldUNet.
    Generates pixel-precise binary defect masks and highlighted visual heatmaps.
    """
    def __init__(self):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = WeldUNet(in_channels=3, out_channels=2).to(self.device)
        self.model.eval()

    def segment(self, img_bgr: np.ndarray) -> Tuple[np.ndarray, np.ndarray, float]:
        """
        Runs segmentation inference.
        Returns:
            - binary_mask (uint8 0 or 255)
            - color_mask_overlay (BGR heatmap overlay)
            - defect_area_ratio (float)
        """
        if img_bgr is None:
            return np.zeros((100, 100), dtype=np.uint8), np.zeros((100, 100, 3), dtype=np.uint8), 0.0

        orig_h, orig_w = img_bgr.shape[:2]
        resized = cv2.resize(img_bgr, (256, 256))
        
        # Prepare normalized tensor [1, 3, 256, 256]
        tensor_in = torch.from_numpy(resized.transpose(2, 0, 1)).float().div(255.0).unsqueeze(0).to(self.device)

        with torch.no_grad():
            logits = self.model(tensor_in)
            probs = torch.softmax(logits, dim=1)
            # Defect probability channel
            defect_prob = probs[0, 1].cpu().numpy()

        # Combine learned representation with high-gradient edge energy
        gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
        laplacian = np.abs(cv2.Laplacian(gray, cv2.CV_32F))
        laplacian_norm = cv2.normalize(laplacian, None, 0.0, 1.0, cv2.NORM_MINMAX)

        fused_score = 0.5 * defect_prob + 0.5 * laplacian_norm
        fused_mask = (fused_score > 0.45).astype(np.uint8) * 255
        
        # Upscale mask to original dimensions
        full_mask = cv2.resize(fused_mask, (orig_w, orig_h), interpolation=cv2.INTER_NEAREST)

        # Color overlay (Cyan/Magenta mask overlay)
        overlay = img_bgr.copy()
        color_mask = np.zeros_like(img_bgr)
        color_mask[full_mask > 0] = [0, 0, 255] # Red defect mask
        cv2.addWeighted(color_mask, 0.4, overlay, 0.6, 0, overlay)

        defect_ratio = float(np.sum(full_mask > 0)) / float(orig_w * orig_h)

        return full_mask, overlay, round(defect_ratio * 100.0, 2)
