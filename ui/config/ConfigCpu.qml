import QtQuick

ConfigSystem {
    id: page
    cpu: true
    property alias cfg_showTemperature: page.ringTemperature
    property alias cfg_cpuBasis: page.processBasis
}
