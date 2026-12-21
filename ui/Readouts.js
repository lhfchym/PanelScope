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
