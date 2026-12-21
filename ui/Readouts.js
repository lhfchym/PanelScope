// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

// Reading IDs stay stable when the secondary picker filters out the primary.
function choices(cpu) {
    return cpu ? [Tr.i18n("Usage"), Tr.i18n("Temp"), Tr.i18n("Average clock")] : [Tr.i18n("Usage"), Tr.i18n("Used memory"), Tr.i18n("Available memory")]
}

function second(primary, secondary) {
    return secondary === primary ? (primary === 0 ? 1 : 0) : secondary
}

function legacyLayout(style, temperature) {
    if (style === 2) return 0
    if (style === 1) return temperature ? 3 : 1
    return 2
}

function text(cpu, metric, data) {
    if (metric === 0) {
        const value = cpu ? data.cpu : data.ram
        return Number.isFinite(value) && value >= 0 ? Math.round(value)+"%" : "—"
    }
    if (cpu) {
        if (metric === 1) return Number.isFinite(data.temp) ? data.temp+"°C" : "—"
        return data.ghz > 0 ? data.ghz.toFixed(2)+" GHz" : "—"
    }
    let value = metric === 1 ? data.used : data.available
    if (!Number.isFinite(value)) return "—"
    let index = 0
    while (value >= 1024 && index < 4) {
        value /= 1024
        ++index
    }
    return (metric === 2 ? Tr.i18n("F") : "") + value.toFixed(value < 100 && index ? 1 : 0) + "BKMGT"[index]
}

// Reserve space by field type, never by the current number of digits.
function width(cpu, metric, large) {
    if (metric === 0) return large ? 50 : 42
    if (metric === 2) return cpu ? 70 : large ? 80 : 66
    return large ? 62 : 50
}

function layouts() {
    return [Tr.i18n("Graph only"), Tr.i18n("Large value"), Tr.i18n("Label and value"), Tr.i18n("Two readings")]
}

function alertColor(normal, value, enabled, warning, critical) {
    if (!enabled || !Number.isFinite(value) || value < warning) return normal
    return value >= critical ? "#bc3531" : "#be681b"
}

// IDs are saved in KConfig. Append new metrics without reordering these entries.
function gpuChoices() {
    return [Tr.i18n("Core usage"), Tr.i18n("VRAM usage"), Tr.i18n("Used VRAM"), Tr.i18n("Available VRAM"), Tr.i18n("Core temperature"),
            Tr.i18n("Hotspot temperature"), Tr.i18n("GPU power"), Tr.i18n("Core clock"), Tr.i18n("Fan speed")]
}

function gpuLabel(metric, shared) {
    const memory = shared ? Tr.i18n("Shared mem.") : Tr.i18n("VRAM")
    return ["GPU", memory, memory, Tr.i18n("Free"), Tr.i18n("Temp"), Tr.i18n("Hotspot"), Tr.i18n("Power"), Tr.i18n("Clock"), Tr.i18n("Fan")][metric]
}

function gpuNeedsSensors(style, layout, primary, secondary) {
    const needs = metric => metric === 5 || metric === 7 || metric === 8
    return style !== 2 && layout > 0 && (needs(primary) || (layout === 3 && needs(secondary)))
}

function vramPercent(data) {
    if (!Number.isFinite(data.used) || data.used < 0 || !Number.isFinite(data.total) || data.total <= 0)
        return null
    return Math.min(100, data.used*100/data.total)
}

function gpuText(metric, data) {
    function number(value, unit) {
        return Number.isFinite(value) ? Math.round(value)+unit : "—"
    }
    function capacity(bytes) {
        if (!Number.isFinite(bytes) || bytes < 0) return "—"
        if (bytes === 0) return "0.0G"
        let unit = 0
        while (bytes >= 1024 && unit < 3) {
            bytes /= 1024
            ++unit
        }
        const precision = unit === 3 ? bytes < 100 : unit > 0 && bytes < 10
        return bytes.toFixed(precision ? 1 : 0)+"BKMG"[unit]
    }
    switch (metric) {
    case 0: return (data.estimated && Number.isFinite(data.usage) ? "≈" : "")+number(data.usage, "%")
    case 1: return number(vramPercent(data), "%")
    case 2: return capacity(data.used)
    case 3: return vramPercent(data) === null ? "—" : Tr.i18n("F")+capacity(Math.max(0, data.total-data.used))
    case 4: return number(data.temp, "°C")
    case 5: return Number.isFinite(data.hot) ? Tr.i18n("H")+number(data.hot, "°C") : "—"
    case 6: return number(data.watts, " W")
    case 7: return number(data.coreMHz, " MHz")
    case 8: return number(data.fan, " RPM")
    default: return "—"
    }
}

function gpuWidth(metric, layout) {
    if (layout === 1) return [50, 50, 62, 80, 62, 80, 70, 96, 98][metric]
    if (layout === 3 && metric <= 2) return 40
    return [42, 42, 50, 66, 50, 64, 58, 78, 82][metric]
}
