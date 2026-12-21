// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

function bytes(n, digits=1) {
    if (!Number.isFinite(n)) return "—"
    let u = 0
    while (n >= 1024 && u < 4) {
        ++u
        n /= 1024
    }
    return n.toFixed(u ? digits : 0) + " " + ["B","KiB","MiB","GiB","TiB"][u]
}

function compactCapacity(n) {
    if (!Number.isFinite(n)) return "—"
    let index = 0
    while (n >= 1024 && index < 4) {
        n /= 1024
        ++index
    }
    return n.toFixed(n < 10 && index ? 1 : 0) + "BKMGT"[index]
}

function cpuPercent(value, coreCount, perCore) {
    return (value * (perCore ? Math.max(1, coreCount) : 1)).toFixed(1) + "%"
}

function rateUnit(unit) {
    return ["", "KiB/s", "MiB/s", "Mbit/s"][unit] || "KiB/s"
}

function rate(n, unit, digits, table=false) {
    if (!Number.isFinite(n)) return "—"
    const precision = [0, 1, 2][digits] ?? 1
    if (!unit && !table) return bytes(n, precision) + "/s"
    const value = n / (unit === 3 ? 125000 : unit === 2 ? 1048576 : 1024)
    const step = Math.pow(10, -precision)
    const text = value > 0 && value < step/2 ? "<"+step.toFixed(precision) : value.toFixed(precision)
    return table ? (value === 0 ? "0" : text) : text + " " + rateUnit(unit)
}

function group(rows, up, locked, expanded, gpu=false, limit=5, merge=true) {
    const map = new Map()
    for (let r of rows) {
        const key = merge ? r[0] : r[0]+"  ["+r[1]+"]"
        let g = map.get(key)
        if (!g) {
            g = {key, name:r[0], processId:merge ? 0 : r[1], a:0,b:0,children:[]}
            map.set(key,g)
        }
        g.children.push({name:"PID "+r[1],pid:r[1],a:r[2],b:r[3]})
        if (gpu) {
            // Missing driver counters must not become a measured zero.
            g.a = g.a === null || !Number.isFinite(r[2]) ? null : Math.min(100, g.a+r[2])
            g.b = g.b === null || !Number.isFinite(r[3]) ? null : g.b+r[3]
        } else {
            g.a += r[2]
            g.b += r[3]
        }
    }
    const compare = (x,y) => up ? (y.b ?? -1)-(x.b ?? -1) || (y.a ?? -1)-(x.a ?? -1)
                                : (y.a ?? -1)-(x.a ?? -1) || (y.b ?? -1)-(x.b ?? -1)
    let groups = Array.from(map.values()).sort(compare).slice(0,limit)
    if (locked.length)
        groups = locked.slice(0,limit).map(key => map.get(key) || {key,name:key,a:0,b:0,children:[]})
    let list = []
    for (let g of groups) {
        list.push(g)
        if (merge && g.name===expanded)
            list.push(...g.children.sort(compare))
    }
    return list
}
