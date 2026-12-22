// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

const vm = require("node:vm")
const fs = require("node:fs")
const assert = require("node:assert/strict")
const rank = vm.runInNewContext(fs.readFileSync("ui/Rank.js","utf8")+";group")
const rows = [["A",3,100,4],["B",1,20,10],["A",2,42,1],["C",4,6,3],["D",5,1,1],["E",8,7,6],["F",6,2,3]]
const down=rank(rows,false,[],"")
assert.equal(down.length,5)
assert.equal(down[0].name,"A")
assert.equal(down[0].a,142)
assert.equal(down[0].b,5)
assert.equal(rank(rows,true,[],"")[0].name,"B")
assert.equal(rank(rows,true,["A","B"],"")[0].name,"A")
assert.equal(rank(rows,false,["Missing"],"")[0].a,0)
assert.equal(rank(rows,false,[],"A")[2].pid,2)
const replay = [["Client 1",1,50,600],["Client 2",2,30,500],["Client 2",3,30,500]]
assert.equal(rank(replay,false,[],"",true)[0].a,60)
assert.equal(rank(replay,false,[],"",true,5,false)[0].a,50)
const gpu = [["A",1,73,20],["A",2,43,15],["B",3,27,180]]
assert.equal(rank(gpu,false,[],"",true)[0].a,100)
assert.equal(rank(gpu,true,[],"",true)[0].name,"B")
assert.equal(rank(gpu,true,[],"A",true)[1].b,35)
assert.equal(rank([["A",1,20,null],["A",2,10,120]],false,[],"",true)[0].b,null)
assert.equal(rank(rows,false,[],"",false,10).length,6)
const flat=rank(rows,false,[],"",false,15,false)
assert.equal(flat.length,7)
assert.equal(flat[0].processId,3)
assert.equal(flat[0].a,100)
assert.equal(rank(rows,true,[flat[0].key],"",false,5,false)[0].processId,3)
const rate = vm.runInNewContext(fs.readFileSync("ui/Rank.js","utf8")+";rate")
assert.equal(rate(64410,0,1),"62.9 KiB/s")
assert.equal(rate(125000,3,2),"1.00 Mbit/s")
assert.equal(rate(1048576,2,0),"1 MiB/s")
assert.equal(rate(1024,0,2,true),"1.00")
assert.equal(rate(1,2,2,true),"<0.01")
assert.equal(rate(undefined,1,0),"—")
const units = vm.runInNewContext(fs.readFileSync("ui/Rank.js","utf8")+";({compactCapacity,cpuPercent})")
assert.equal(units.compactCapacity(14*1024**3),"14G")
assert.equal(units.compactCapacity(3.5*1024**3),"3.5G")
assert.equal(units.compactCapacity(undefined),"—")
assert.equal(units.cpuPercent(12.5,16,false),"12.5%")
assert.equal(units.cpuPercent(12.5,16,true),"200.0%")

const zh = {Tr:{i18n: s => ({F:"余", H:"热"}[s] || s)}}
const readings = vm.runInNewContext(fs.readFileSync("ui/Readouts.js","utf8")+
    ";({choices, second, legacyLayout, text, width})",zh)
const metrics = {cpu:0,ram:54,temp:61,ghz:3.74,used:17.3*1024**3,available:14.7*1024**3}
assert.equal(readings.legacyLayout(2,true),0)
assert.equal(readings.legacyLayout(1,false),1)
assert.equal(readings.legacyLayout(1,true),3)
assert.equal(readings.text(true,0,metrics),"0%")
assert.equal(readings.text(true,1,metrics),"61°C")
assert.equal(readings.text(true,2,metrics),"3.74 GHz")
assert.equal(readings.text(false,0,metrics),"54%")
assert.equal(readings.text(false,1,metrics),"17.3G")
assert.equal(readings.text(false,2,metrics),"余14.7G")
for (const cpu of [false,true]) {
    for (let metric=0;metric<3;++metric) {
        assert.notEqual(readings.second(metric,metric),metric)
        assert.equal(readings.text(cpu,metric,{}),"—")
    }
}

const panel = vm.runInNewContext(fs.readFileSync("ui/Readouts.js","utf8")+
    ";({gpuChoices, gpuText, gpuNeedsSensors, vramPercent, alertColor})",zh)
const card = {usage:0,used:7.6*1024**3,total:16*1024**3,temp:62,hot:78,watts:143.6,coreMHz:2375,fan:0}
const expected = ["0%","48%","7.6G","余8.4G","62°C","热78°C","144 W","2375 MHz","0 RPM"]
assert.equal(panel.gpuChoices().length,expected.length)
for (const [id,value] of expected.entries()) {
    assert.equal(panel.gpuText(id,card),value)
    assert.equal(panel.gpuText(id,{}),"—")
    assert.equal(panel.gpuNeedsSensors(0,1,id,8),[5,7,8].includes(id))
}
assert.equal(panel.gpuNeedsSensors(1,3,0,7),true)
assert.equal(panel.gpuNeedsSensors(0,0,7,8),false)
assert.equal(panel.gpuNeedsSensors(2,3,7,8),false)
assert.equal(panel.vramPercent({used:20,total:16}),100)
assert.equal(panel.gpuText(3,{used:20,total:16}),"余0.0G")
assert.equal(panel.gpuText(2,{used:4000}),"3.9K")
assert.equal(panel.gpuText(2,{used:32*1024**2}),"32M")
assert.equal(panel.gpuText(2,{used:1023*1024**2}),"1023M")
assert.equal(panel.gpuText(2,{used:0}),"0.0G")
assert.equal(panel.gpuText(0,{estimated:true,usage:100}),"≈100%")
assert.equal(panel.gpuText(0,{estimated:true,usage:null}),"—")
for (const data of [{used:null,total:10},{used:2,total:0},{used:0},{used:-1,total:1}]) {
    assert.equal(panel.vramPercent(data),null)
    assert.equal(panel.gpuText(1,data),"—")
    assert.equal(panel.gpuText(3,data),"—")
    assert.equal(panel.alertColor("normal",panel.vramPercent(data),true,80,95),"normal")
}
assert.equal(panel.alertColor("normal",100,false,80,95),"normal")
assert.equal(panel.alertColor("normal",79.99,true,80,95),"normal")
assert.equal(panel.alertColor("normal",80,true,80,95),"#be681b")
assert.equal(panel.alertColor("normal",95,true,80,95),"#bc3531")
const incomplete = rank([["unknown",9,null,null],["idle",7,0,0]],false,[],"",true)
assert.equal(incomplete[0].name,"idle")
assert.equal(incomplete[1].a,null)
assert.equal(incomplete[1].b,null)
