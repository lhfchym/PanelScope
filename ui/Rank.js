function bytes(n) {
    if (!Number.isFinite(n)) return "—"
    let u = 0
    while (n >= 1024 && u < 4) {
        ++u
        n /= 1024
    }
    return n.toFixed(u ? 1 : 0) + " " + ["B","KiB","MiB","GiB","TiB"][u]
}

function group(rows, up, locked, expanded, gpu=false) {
    const map = new Map()
    for (let r of rows) {
        let g = map.get(r[0])
        if (!g) {
            g = {name:r[0],a:0,b:0,children:[]}
            map.set(g.name,g)
        }
        g.children.push({name:"PID "+r[1],pid:r[1],a:r[2],b:r[3]})
        g.a=gpu ? Math.min(100,g.a+r[2]) : g.a+r[2]
        g.b+=r[3]
    }
    const compare = (x,y) => up ? y.b-x.b || y.a-x.a : y.a-x.a || y.b-x.b
    let groups = Array.from(map.values()).sort(compare).slice(0,5)
    if (locked.length)
        groups = locked.map(name => map.get(name) || {name:name,a:0,b:0,children:[]})
    let list = []
    for (let g of groups) {
        list.push(g)
        if (g.name===expanded)
            list.push(...g.children.sort(compare))
    }
    return list
}
