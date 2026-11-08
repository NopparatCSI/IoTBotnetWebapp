"""Pooled benign AE; deterministic fit and equal-device early-stop loss."""
from __future__ import annotations

import copy
import random

import numpy as np
import torch
from torch import nn


class Autoencoder(nn.Module):
    def __init__(self, architecture):
        super().__init__()
        if architecture[0] != 115 or architecture[-1] != 115:
            raise ValueError("AE input/output width must be 115")
        self.architecture = list(architecture)
        layers = []
        for i, (left, right) in enumerate(zip(architecture[:-1], architecture[1:])):
            layers.append(nn.Linear(left, right))
            if i < len(architecture) - 2:
                layers.append(nn.ReLU())
        self.network = nn.Sequential(*layers)

    def forward(self, x):
        return self.network(x)


def errors(model, z, batch_size=4096):
    model.eval()
    result = []
    with torch.inference_mode():
        for start in range(0, len(z), batch_size):
            batch = torch.from_numpy(np.ascontiguousarray(z[start:start + batch_size], dtype=np.float32))
            result.append(((batch - model(batch)) ** 2).mean(dim=1).numpy().astype(np.float64))
    values = np.concatenate(result) if result else np.empty(0)
    if not np.isfinite(values).all():
        raise ValueError("Nonfinite reconstruction error")
    return values


def train_ae(fit, stop, stop_devices, fit_labels, stop_labels, architecture=(115, 64, 16, 64, 115),
             seed=42, epochs=100, patience=10, batch_size=512, learning_rate=.001, progress_callback=None):
    if (len(fit) == 0 or len(stop) == 0 or not np.all(np.asarray(fit_labels) == 0)
            or not np.all(np.asarray(stop_labels) == 0)):
        raise ValueError("AE fit/early stopping must use nonempty benign-only data")
    if len(fit_labels) != len(fit) or len(stop_labels) != len(stop) or len(stop_devices) != len(stop):
        raise ValueError("AE provenance must align with features")
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True)
    model = Autoencoder(architecture)
    optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)
    generator = torch.Generator().manual_seed(seed)
    loader = torch.utils.data.DataLoader(torch.utils.data.TensorDataset(torch.from_numpy(fit)),
                                         batch_size=batch_size, shuffle=True, generator=generator, num_workers=0)
    best, best_loss, stale, history, best_epoch = None, float("inf"), 0, [], None
    for epoch in range(1, epochs + 1):
        model.train()
        total = 0.0
        for (batch,) in loader:
            optimizer.zero_grad()
            loss = nn.functional.mse_loss(model(batch), batch)
            if not torch.isfinite(loss):
                raise ValueError("Nonfinite AE loss")
            loss.backward()
            optimizer.step()
            total += float(loss.detach()) * len(batch)
        losses = errors(model, stop)
        stop_loss = float(np.mean([losses[np.asarray(stop_devices) == device].mean()
                                   for device in np.unique(stop_devices)]))
        history.append(dict(epoch=epoch, fit_loss=total / len(fit), equal_device_stop_loss=stop_loss))
        if stop_loss < best_loss:
            best_loss, best_epoch, stale = stop_loss, epoch, 0
            best = copy.deepcopy(model.state_dict())
        else:
            stale += 1
        if progress_callback is not None:
            progress_callback(dict(history[-1], best_epoch=best_epoch, best_loss=best_loss, stale_epochs=stale))
        if stale >= patience:
            break
    if best is None:
        raise ValueError("No valid AE epoch")
    model.load_state_dict(best)
    return model, dict(best_epoch=best_epoch, best_equal_device_stop_loss=best_loss, history=history)
