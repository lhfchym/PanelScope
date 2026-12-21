// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

pragma Singleton
import org.kde.ki18n

KLocalizedQmlContext {
    translationDomain: "panelscope"

    function issue(code) {
        switch (code) {
        case "helper-missing": return i18n("Install ksgrd_network_helper for process traffic")
        case "helper-permission": return i18n("Network helper permission denied")
        case "helper-check": return i18n("Check network helper permissions")
        case "helper-failed": return i18n("Network helper failed. Retrying…")
        case "gpu-selected": return i18n("Selected GPU missing. Check device settings.")
        case "nvml-binding": return i18n("Install nvidia-ml-py for system Python")
        case "nvml-driver": return i18n("NVIDIA driver or NVML unavailable")
        case "gpu-absent": return i18n("No GPU detected")
        case "gpu-unsupported": return i18n("No supported graphics driver detected.")
        case "gpu-permission": return i18n("GPU counter permission denied")
        case "gpu-details": return i18n("Could not read GPU process details")
        case "gpu-counters": return i18n("GPU usage counter unavailable")
        case "gpu-offline": return i18n("GPU offline. Waiting for new data…")
        default: return ""
        }
    }

    function engine(key) {
        return ({
            gfx: i18n("3D rendering"), compute: i18n("Compute"),
            enhance: i18n("Video enhance"), video: i18n("Video codec"), dec: i18n("Video decode"),
            enc: i18n("Video encode"), dma: i18n("Copy"), jpeg: i18n("JPEG decode")
        })[key] || key
    }
}
