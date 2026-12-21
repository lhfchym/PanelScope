pragma Singleton
import org.kde.ki18n

KLocalizedQmlContext {
    translationDomain: "panelscope"

    function engine(key) {
        return ({
            gfx: i18n("3D rendering"), compute: i18n("Compute"),
            video: i18n("Video codec"), dec: i18n("Video decode"),
            enc: i18n("Video encode"), dma: i18n("Copy"), jpeg: i18n("JPEG decode")
        })[key] || key
    }
}
