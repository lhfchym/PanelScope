// Reading IDs stay stable when the secondary picker filters out the primary.
function choices(cpu) {
    return cpu ? ["使用率", "温度", "平均频率"] : ["使用率", "已用容量", "可用容量"]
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
    return (metric === 2 ? "余" : "") + value.toFixed(value < 100 && index ? 1 : 0) + "BKMGT"[index]
}

// Reserve space by field type, never by the current number of digits.
function width(cpu, metric, large) {
    if (metric === 0) return large ? 50 : 42
    if (metric === 2) return cpu ? 70 : large ? 80 : 66
    return large ? 62 : 50
}

function layouts() {
    return ["仅图形", "单行大字", "名称＋大字", "上下双行"]
}

function alertColor(normal, value, enabled, warning, critical) {
    if (!enabled || !Number.isFinite(value) || value < warning) return normal
    return value >= critical ? "#bc3531" : "#be681b"
}

// IDs are saved in KConfig. Append new metrics without reordering these entries.
function gpuChoices() {
    return ["核心使用率", "显存使用率", "已用显存", "可用显存", "核心温度",
            "热点温度", "GPU 功耗", "核心频率", "风扇转速"]
}

function gpuLabel(metric, shared) {
    const memory = shared ? "共享" : "显存"
    return ["GPU", memory, memory, "可用", "温度", "热点", "功耗", "频率", "风扇"][metric]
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
        const gib = bytes/1073741824
        return gib.toFixed(gib < 100 ? 1 : 0)+"G"
    }
    switch (metric) {
    case 0: return number(data.usage, "%")
    case 1: return number(vramPercent(data), "%")
    case 2: return capacity(data.used)
    case 3: return vramPercent(data) === null ? "—" : "余"+capacity(Math.max(0, data.total-data.used))
    case 4: return number(data.temp, "°C")
    case 5: return Number.isFinite(data.hot) ? "热"+number(data.hot, "°C") : "—"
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
